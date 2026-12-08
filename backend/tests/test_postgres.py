import os
from datetime import date
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.main import app
from app.database import get_engine
from app.models import User, Transaction, Budget, Category

@pytest.mark.skipif(os.getenv("RUN_POSTGRES_TESTS") != "1", reason="Requires migrated PostgreSQL")
def test_real_database_flow():
    email = f"ci-{uuid4().hex}@example.com"
    password = "test-password-12345"
    user_id = None
    with TestClient(app) as client:
        try:
            assert client.get("/ready").status_code == 200
            response = client.post("/api/auth/register", json={"email": email, "full_name": "CI User", "password": password})
            assert response.status_code == 201, response.text
            user_id = response.json()["id"]
            login = client.post("/api/auth/login", json={"email": email, "password": password})
            assert login.status_code == 200, login.text
            headers = {"Authorization": "Bearer " + login.json()["access_token"]}
            response = client.post("/api/categories/defaults", headers=headers)
            assert response.status_code == 200, response.text
            food = next(c for c in response.json() if c["name"] == "Food")
            month = date.today().replace(day=1).isoformat()
            response = client.post("/api/budgets", headers=headers, json={"category_id":food["id"],"month":month,"amount":"100.00"})
            assert response.status_code == 201, response.text
            response = client.post("/api/transactions", headers=headers, json={"category_id":food["id"],"kind":"expense","amount":"80.00","occurred_on":month})
            assert response.status_code == 201, response.text
            alerts = client.get("/api/budgets/alerts", headers=headers, params={"month":month})
            assert alerts.status_code == 200, alerts.text
            assert alerts.json()[0]["status"] == "warning"
            summary = client.get("/api/analytics/summary", headers=headers, params={"start_date":month,"end_date":month})
            assert summary.json()["expenses"] == "80.00"
        finally:
            if user_id is not None:
                from sqlalchemy import delete
                with Session(get_engine()) as db:
                    for model in (Budget, Transaction, Category):
                        db.execute(delete(model).where(model.user_id == user_id))
                    db.execute(delete(User).where(User.id == user_id))
                    db.commit()
