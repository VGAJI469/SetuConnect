import os
from sqlalchemy import select
from .models import Application, DepartmentWork, AuditEvent, MockReceipt, now

FIELDS = {
    "shop": ("owner_name", "business_name", "address"),
    "food": ("business_name", "address", "food_category"),
    "trade": ("business_name", "address"),
}
DEMO_FEES_INR = {"shop": 100, "food": 200, "trade": 150}


def audit(db, app, event, **details):
    db.add(AuditEvent(application_id=app.id, event=event, details=details))


def preview(form):
    return {dept: {field: form[field] for field in fields} for dept, fields in FIELDS.items()}


def adapt(department, approved):
    # Each mock department has its own document shape.
    if department == "shop":
        return {"proprietor": approved["owner_name"], "shopName": approved["business_name"], "location": approved["address"]}
    if department == "food":
        return {"premises": approved["business_name"], "location": approved["address"], "category": approved["food_category"]}
    return {"tradeName": approved["business_name"], "location": approved["address"]}


def mock_receive(db, app, department, payload):
    offline = {x.strip() for x in os.getenv("MOCK_OFFLINE_DEPARTMENTS", "").split(",")}
    if department in offline:
        return None
    existing = db.scalar(select(MockReceipt).where(MockReceipt.application_id == app.id, MockReceipt.department == department))
    if existing:
        return existing
    receipt = MockReceipt(application_id=app.id, department=department, payload=payload, decision="APPROVED",
                          invoice={"amount": DEMO_FEES_INR[department], "currency": "INR", "status": "DEMO_ONLY"})
    db.add(receipt)
    db.flush()
    return receipt


def advance(db, app):
    if not app.consent or app.status not in ("SUBMITTED", "IN_PROGRESS"):
        return
    app.status = "IN_PROGRESS"
    work = {w.department: w for w in db.scalars(select(DepartmentWork).where(DepartmentWork.application_id == app.id))}
    for dept in ("shop", "food", "trade"):
        item = work[dept]
        if item.status == "APPROVED":
            continue
        if dept == "trade" and work["shop"].status != "APPROVED":
            continue
        item.attempts += 1
        approved = app.consent["recipients"][dept]
        receipt = mock_receive(db, app, dept, adapt(dept, approved))
        if receipt is None:
            item.status = "RETRY_PENDING"
            audit(db, app, "DEPARTMENT_WAITING", department=dept)
        else:
            item.status = "APPROVED"
            item.receipt = receipt.id
            audit(db, app, "DEPARTMENT_APPROVED", department=dept, receipt=receipt.id)
            audit(db, app, "DEMO_INVOICE_CREATED", department=dept, amount=receipt.invoice["amount"], currency="INR")
    if all(w.status == "APPROVED" for w in work.values()):
        app.status = "COMPLETED"
        audit(db, app, "APPLICATION_COMPLETED")
    db.commit()


def retry_pending(db):
    apps = list(db.scalars(select(Application).where(Application.status.in_(["SUBMITTED", "IN_PROGRESS"]))))
    for app in apps:
        advance(db, app)
