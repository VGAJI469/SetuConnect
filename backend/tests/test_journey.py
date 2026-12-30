import os
import tempfile

_test_dir = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(_test_dir.name, "test.db").replace("\\", "/")
from fastapi.testclient import TestClient
from app.main import app, process_pending
from app.database import Session, engine
from app.models import MockReceipt
from sqlalchemy import select
import pytest


@pytest.fixture(scope="session", autouse=True)
def close_test_database():
    yield
    engine.dispose()
    _test_dir.cleanup()


FORM = {"owner_name": "Riya Example", "business_name": "Demo Tea", "address": "12 Demo Street", "food_category": "Snacks"}


def create(client, ref, form=None):
    response = client.post("/applications", json={"business_ref": ref, "form": FORM if form is None else form})
    assert response.status_code == 201
    return response.json()["id"]


def approve(client, id):
    preview = client.get(f"/applications/{id}/consent-preview")
    assert preview.status_code == 200
    recipients = preview.json()["recipients"]
    response = client.post(f"/applications/{id}/consent", json={"approved": True, "recipients": recipients})
    assert response.status_code == 200


def test_success_and_duplicate():
    with TestClient(app) as client:
        id = create(client, "SUCCESS")
        assert client.post(f"/applications/{id}/submit").status_code == 409
        assert client.post("/mock/shop/applications", json={"application_id": id}).status_code == 409
        approve(client, id)
        result = client.post(f"/applications/{id}/submit").json()
        assert result["status"] == "COMPLETED"
        assert client.post("/mock/shop/applications", json={"application_id": id}).json()["demo_invoice"]["status"] == "DEMO_ONLY"
        assert all(d["status"] == "APPROVED" for d in result["departments"].values())
        assert client.post(f"/applications/{id}/submit").json()["id"] == id
        assert client.post("/applications", json={"business_ref": "success", "form": FORM}).status_code == 409
        events = client.get(f"/applications/{id}/audit").json()
        assert sum(e["event"] == "APPLICATION_SUBMITTED" for e in events) == 1
        with Session() as db:
            receipts = list(db.scalars(select(MockReceipt).where(MockReceipt.application_id == id)))
            assert len(receipts) == 3
            assert set(next(r.payload for r in receipts if r.department == "trade")) == {"tradeName", "location"}


def test_missing_fields_and_changed_consent():
    with TestClient(app) as client:
        id = create(client, "MISSING", {"business_name": "Incomplete"})
        assert client.get(f"/applications/{id}/consent-preview").status_code == 422
        assert client.post(f"/applications/{id}/submit").status_code == 422
        client.put(f"/applications/{id}", json=FORM)
        recipients = client.get(f"/applications/{id}/consent-preview").json()["recipients"]
        recipients["trade"]["owner_name"] = "Extra"
        assert client.post(f"/applications/{id}/consent", json={"approved": True, "recipients": recipients}).status_code == 422
        approve(client, id)
        client.put(f"/applications/{id}", json={**FORM, "address": "15 Demo Street"})
        assert client.post(f"/applications/{id}/submit").status_code == 409


def test_outage_and_dependency(monkeypatch):
    monkeypatch.setenv("MOCK_OFFLINE_DEPARTMENTS", "shop")
    with TestClient(app) as client:
        id = create(client, "OUTAGE")
        approve(client, id)
        result = client.post(f"/applications/{id}/submit").json()
        assert result["status"] == "IN_PROGRESS"
        assert result["departments"]["shop"]["status"] == "RETRY_PENDING"
        assert result["departments"]["food"]["status"] == "APPROVED"
        assert result["departments"]["trade"]["status"] == "WAITING"
        monkeypatch.delenv("MOCK_OFFLINE_DEPARTMENTS")
        process_pending()
        assert client.get(f"/applications/{id}").json()["status"] == "COMPLETED"
