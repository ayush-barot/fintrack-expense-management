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

def test_defaults(context):
    client, identity = context
    assert len(client.post("/api/categories/defaults").json()) == 11
    assert len(client.post("/api/categories/defaults").json()) == 11
    assert len(client.get("/api/categories?kind=income").json()) == 3
    identity["id"] = 2
    assert client.get("/api/categories").json() == []

def test_crud_and_ownership(context):
    client, identity = context
    data = {"name": "  Books  ", "kind": "expense"}
    response = client.post("/api/categories", json=data)
    assert response.status_code == 201
    assert response.json()["name"] == "Books"
    path = f"/api/categories/{response.json()['id']}"
    assert client.post("/api/categories", json=data).status_code == 409
    assert client.get(path).status_code == 200
    assert client.put(path, json={"name": "Education", "kind": "expense"}).json()["name"] == "Education"
    assert client.put(path, json={"name": "Education", "kind": "income"}).status_code == 422
    identity["id"] = 2
    assert client.get(path).status_code == 404
    assert client.put(path, json=data).status_code == 404
    assert client.delete(path).status_code == 404
    identity["id"] = 1
    assert client.delete(path).status_code == 204

def test_referenced_category(context):
    client, _ = context
    item = client.post("/api/categories", json={"name": "Food", "kind": "expense"}).json()
    response = client.post("/api/transactions", json={"category_id": item["id"], "kind": "expense", "amount": "10.00", "occurred_on": "2026-12-01"})
    assert response.status_code == 201
    assert client.delete(f"/api/categories/{item['id']}").status_code == 409
