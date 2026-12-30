from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import DateTime, ForeignKey, JSON, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def now():
    return datetime.now(timezone.utc)


def identifier():
    return str(uuid4())


class Base(DeclarativeBase):
    pass


class Application(Base):
    __tablename__ = "applications"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=identifier)
    business_ref: Mapped[str] = mapped_column(String, unique=True)
    form: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String, default="DRAFT")
    consent: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class DepartmentWork(Base):
    __tablename__ = "department_work"
    __table_args__ = (UniqueConstraint("application_id", "department"),)
    id: Mapped[str] = mapped_column(String, primary_key=True, default=identifier)
    application_id: Mapped[str] = mapped_column(ForeignKey("applications.id"))
    department: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="WAITING")
    attempts: Mapped[int] = mapped_column(default=0)
    receipt: Mapped[str | None] = mapped_column(String, nullable=True)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=identifier)
    application_id: Mapped[str] = mapped_column(ForeignKey("applications.id"))
    event: Mapped[str] = mapped_column(String)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class MockReceipt(Base):
    __tablename__ = "mock_receipts"
    __table_args__ = (UniqueConstraint("application_id", "department"),)
    id: Mapped[str] = mapped_column(String, primary_key=True, default=identifier)
    application_id: Mapped[str] = mapped_column(ForeignKey("applications.id"))
    department: Mapped[str] = mapped_column(String)
    payload: Mapped[dict] = mapped_column(JSON)
    decision: Mapped[str] = mapped_column(String, default="APPROVED")
    invoice: Mapped[dict] = mapped_column(JSON, default=dict)
