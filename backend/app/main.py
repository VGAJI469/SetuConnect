import asyncio
from contextlib import asynccontextmanager, suppress
from threading import RLock
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from .database import Session, initialize
from .models import Application, DepartmentWork, AuditEvent, MockReceipt, now
from .workflow import audit, preview, advance, retry_pending

lock = RLock()


def process_pending():
    with lock, Session() as db:
        retry_pending(db)


async def worker():
    while True:
        await asyncio.sleep(10)
        await asyncio.to_thread(process_pending)


@asynccontextmanager
async def lifespan(app):
    initialize()
    task = asyncio.create_task(worker())
    yield
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task


app = FastAPI(title="SetuConnect demo", lifespan=lifespan)


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    owner_name: str = Field(default="", max_length=120)
    business_name: str = Field(default="", max_length=160)
    address: str = Field(default="", max_length=300)
    food_category: str = Field(default="", max_length=100)


class Draft(BaseModel):
    business_ref: str = Field(min_length=1, max_length=100)
    form: Form


class Consent(BaseModel):
    approved: bool
    recipients: dict[str, dict[str, str]]


class MockSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    application_id: str


def get_app(db, application_id):
    record = db.get(Application, application_id)
    if not record:
        raise HTTPException(404, "Application not found")
    return record


def complete_form(record):
    missing = [key for key, value in record.form.items() if not value.strip()]
    if missing:
        raise HTTPException(422, {"missing_fields": missing})


def view(db, record):
    work = db.scalars(select(DepartmentWork).where(DepartmentWork.application_id == record.id)).all()
    invoices = {r.department: r.invoice for r in db.scalars(select(MockReceipt).where(MockReceipt.application_id == record.id))}
    return {"id": record.id, "business_ref": record.business_ref, "form": record.form,
            "status": record.status, "consent_recorded": bool(record.consent),
            "departments": {w.department: {"status": w.status, "attempts": w.attempts, "receipt": w.receipt,
                                           "demo_invoice": invoices.get(w.department)} for w in work}}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/applications", status_code=201)
def create_application(draft: Draft):
    ref = draft.business_ref.strip().upper()
    if not ref:
        raise HTTPException(422, "Business reference is required")
    with lock, Session() as db:
        record = Application(business_ref=ref, form=draft.form.model_dump())
        db.add(record)
        try:
            db.flush()
            audit(db, record, "DRAFT_CREATED")
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, "Business reference already exists")
        return view(db, record)


@app.put("/applications/{application_id}")
def update_application(application_id: str, form: Form):
    with lock, Session() as db:
        record = get_app(db, application_id)
        if record.status not in ("DRAFT", "AWAITING_CONSENT"):
            raise HTTPException(409, "Submitted applications cannot be edited")
        record.form = form.model_dump()
        record.consent = None
        record.status = "DRAFT"
        audit(db, record, "DRAFT_UPDATED")
        db.commit()
        return view(db, record)


@app.get("/applications/{application_id}/consent-preview")
def consent_preview(application_id: str):
    with lock, Session() as db:
        record = get_app(db, application_id)
        complete_form(record)
        if record.status == "DRAFT":
            record.status = "AWAITING_CONSENT"
            audit(db, record, "CONSENT_PREVIEWED")
            db.commit()
        return {"recipients": preview(record.form)}


@app.post("/applications/{application_id}/consent")
def record_consent(application_id: str, consent: Consent):
    with lock, Session() as db:
        record = get_app(db, application_id)
        if record.status != "AWAITING_CONSENT":
            raise HTTPException(409, "Review the consent preview first")
        complete_form(record)
        expected = preview(record.form)
        if not consent.approved or consent.recipients != expected:
            raise HTTPException(422, "Approval must match the displayed recipients and fields")
        record.consent = {"recipients": expected, "recorded_at": now().isoformat()}
        audit(db, record, "CONSENT_RECORDED", recipients=list(expected))
        db.commit()
        return {"consent_recorded": True}


@app.post("/applications/{application_id}/submit")
def submit(application_id: str):
    with lock, Session() as db:
        record = get_app(db, application_id)
        if record.status in ("SUBMITTED", "IN_PROGRESS", "COMPLETED"):
            return view(db, record)
        complete_form(record)
        if not record.consent or record.status != "AWAITING_CONSENT":
            raise HTTPException(409, "Consent is required before submission")
        record.status = "SUBMITTED"
        for dept in ("shop", "food", "trade"):
            db.add(DepartmentWork(application_id=record.id, department=dept, status="WAITING"))
        audit(db, record, "APPLICATION_SUBMITTED")
        db.commit()
        advance(db, record)
        return view(db, record)


@app.get("/applications/{application_id}")
def get_application(application_id: str):
    with Session() as db:
        record = get_app(db, application_id)
        audit(db, record, "APPLICATION_VIEWED", actor="demo_citizen")
        db.commit()
        return view(db, record)


@app.get("/applications/{application_id}/audit")
def get_audit(application_id: str):
    with Session() as db:
        get_app(db, application_id)
        events = db.scalars(select(AuditEvent).where(AuditEvent.application_id == application_id).order_by(AuditEvent.created_at, AuditEvent.id))
        return [{"event": e.event, "details": e.details, "created_at": e.created_at.isoformat()} for e in events]


@app.post("/mock/{department}/applications")
def mock_submission(department: str, request: MockSubmission):
    if department not in ("shop", "food", "trade"):
        raise HTTPException(404, "Unknown mock department")
    with lock, Session() as db:
        record = get_app(db, request.application_id)
        if record.status not in ("SUBMITTED", "IN_PROGRESS", "COMPLETED") or not record.consent:
            raise HTTPException(409, "A submitted application with consent is required")
        advance(db, record)
        receipt = db.scalar(select(MockReceipt).where(MockReceipt.application_id == record.id, MockReceipt.department == department))
        if not receipt:
            raise HTTPException(503, "Department is waiting or unavailable")
        return {"receipt": receipt.id, "decision": receipt.decision, "demo_invoice": receipt.invoice}
