import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.main import app
from app.database import get_db
from app.auth import get_current_user
from app.models import User, Category, Transaction

@pytest.fixture
def context():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    @event.listens_for(engine, "connect")
    def enable_fk(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
    for model in (User, Category, Transaction):
        model.__table__.create(engine)
    with Session(engine) as db:
        db.add_all([User(id=1, email="one@example.com", full_name="One", password_hash="unused"),
                    User(id=2, email="two@example.com", full_name="Two", password_hash="unused")])
        db.flush()
        db.add_all([Category(id=1, user_id=1, name="Food", kind="expense"),
                    Category(id=2, user_id=2, name="Food", kind="expense"),
                    Category(id=3, user_id=1, name="Salary", kind="income")])
        db.commit()
    identity = {"id": 1}
    def override_db():
        with Session(engine) as db:
            yield db
    def override_user():
        return User(id=identity["id"])
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user
    try:
        with TestClient(app) as client:
            yield client, identity
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_current_user, None)
        engine.dispose()

def payload(**changes):
    return {"category_id": 1, "kind": "expense", "amount": "125.50", "occurred_on": "2026-12-01", **changes}

def test_crud_and_filters(context):
    client, _ = context
    response = client.post("/api/transactions", json=payload())
    assert response.status_code == 201
    item_id = response.json()["id"]
    path = f"/api/transactions/{item_id}"
    assert client.get(path).json()["amount"] == "125.50"
    assert len(client.get("/api/transactions?kind=expense").json()) == 1
    assert client.get("/api/transactions?start_date=2026-12-02").json() == []
    assert client.put(path, json=payload(amount="200.00")).json()["amount"] == "200.00"
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404

def test_ownership_and_validation(context):
    client, identity = context
    assert client.post("/api/transactions", json=payload(category_id=2)).status_code == 422
    assert client.post("/api/transactions", json=payload(category_id=3)).status_code == 422
    assert client.post("/api/transactions", json=payload(amount="-5")).status_code == 422
    assert client.post("/api/transactions", json=payload(amount="1.234")).status_code == 422
    assert client.get("/api/transactions?start_date=2026-12-02&end_date=2026-12-01").status_code == 422
    item_id = client.post("/api/transactions", json=payload()).json()["id"]
    identity["id"] = 2
    path = f"/api/transactions/{item_id}"
    assert client.get("/api/transactions").json() == []
    assert client.get(path).status_code == 404
    assert client.put(path, json=payload(category_id=2)).status_code == 404
    assert client.delete(path).status_code == 404
