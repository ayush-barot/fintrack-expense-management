import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.main import app
from app.database import get_db, Base
from app.auth import get_current_user
from app.models import User, Category, Budget

@pytest.fixture
def context():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    @event.listens_for(engine, "connect")
    def enable_fk(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
    # The month constraint uses PostgreSQL syntax. SQLite tests enforce it via API validation.
    tables = [table for table in Base.metadata.sorted_tables if table is not Budget.__table__]
    for table in tables:
        table.create(engine)
    with engine.begin() as conn:
        conn.exec_driver_sql("""CREATE TABLE budgets (
            id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
            category_id INTEGER NOT NULL, kind VARCHAR(7) NOT NULL DEFAULT 'expense',
            month DATE NOT NULL, amount NUMERIC(14,2) NOT NULL CHECK(amount > 0),
            alert_percent INTEGER NOT NULL DEFAULT 80 CHECK(alert_percent BETWEEN 1 AND 100),
            UNIQUE(user_id, category_id, month),
            FOREIGN KEY(category_id,user_id,kind) REFERENCES categories(id,user_id,kind)
        )""")
    with Session(engine) as db:
        db.add_all([User(id=1,email="one@example.com",full_name="One",password_hash="unused"),
                    User(id=2,email="two@example.com",full_name="Two",password_hash="unused")])
        db.flush()
        db.add_all([Category(id=1,user_id=1,name="Food",kind="expense"),
                    Category(id=2,user_id=2,name="Food",kind="expense"),
                    Category(id=3,user_id=1,name="Salary",kind="income")])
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
    return {"category_id": 1, "month": "2026-12-01", "amount": "1000.00", "alert_percent": 80, **changes}

def test_budget_alerts_and_crud(context):
    client, _ = context
    response = client.post("/api/budgets", json=payload())
    assert response.status_code == 201, response.text
    item = response.json()
    path = f"/api/budgets/{item['id']}"
    assert item["status"] == "on_track"
    assert client.post("/api/budgets", json=payload()).status_code == 409
    for amount, day, expected in [("900.00","2026-11-30","on_track"),("800.00","2026-12-01","warning"),("200.00","2026-12-31","limit_reached"),("1.00","2026-12-31","exceeded")]:
        response = client.post("/api/transactions", json={"category_id":1,"kind":"expense","amount":amount,"occurred_on":day})
        assert response.status_code == 201, response.text
        assert client.get(path).json()["status"] == expected
    assert len(client.get("/api/budgets/alerts?month=2026-12-01").json()) == 1
    assert client.get(path).json()["remaining"] == "-1.00"
    assert client.put(path, json=payload(amount="2000.00")).json()["status"] == "on_track"
    assert client.delete(path).status_code == 204

def test_budget_ownership_and_validation(context):
    client, identity = context
    for invalid in [payload(category_id=2),payload(category_id=3),payload(amount="0"),payload(month="2026-12-02"),payload(alert_percent=101)]:
        assert client.post("/api/budgets", json=invalid).status_code == 422
    item = client.post("/api/budgets", json=payload()).json()
    identity["id"] = 2
    path = f"/api/budgets/{item['id']}"
    assert client.get("/api/budgets?month=2026-12-01").json() == []
    assert client.get(path).status_code == 404
    assert client.put(path, json=payload(category_id=2)).status_code == 404
    assert client.delete(path).status_code == 404
