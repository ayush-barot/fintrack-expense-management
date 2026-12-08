import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.main import app
from app.database import get_db
from app.config import get_settings
from app.models import User

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    monkeypatch.setenv("JWT_SECRET", "test-only-secret-" + "x" * 40)
    get_settings.cache_clear()
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    User.__table__.create(engine)
    def override():
        with Session(engine) as session:
            yield session
    app.dependency_overrides[get_db] = override
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.pop(get_db, None)
    get_settings.cache_clear()
    engine.dispose()

def test_auth_flow(client):
    data = {"email": "demo@example.com", "full_name": "Demo User", "password": "StrongPassword123"}
    response = client.post("/api/auth/register", json=data)
    assert response.status_code == 201
    assert "password_hash" not in response.json()
    assert client.post("/api/auth/register", json=data).status_code == 409
    assert client.post("/api/auth/login", json={"email": data["email"], "password": "wrong"}).status_code == 401
    token = client.post("/api/auth/login", json={"email": data["email"], "password": data["password"]}).json()["access_token"]
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).json()["email"] == data["email"]
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalid"}).status_code == 401

def test_invalid_registration(client):
    assert client.post("/api/auth/register", json={"email": "invalid", "full_name": " ", "password": "short"}).status_code == 422
