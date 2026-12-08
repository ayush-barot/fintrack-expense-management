from datetime import date
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.main import app
from app.database import get_db
from app.auth import get_current_user
from app.models import User, Category, Transaction

@pytest.fixture
def context():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    for model in (User, Category, Transaction):
        model.__table__.create(engine)
    with Session(engine) as db:
        db.add_all([User(id=i,email=f"user{i}@example.com",full_name="Test User",password_hash="unused") for i in (1,2)])
        db.flush()
        db.add_all([Category(id=1,user_id=1,name="Food",kind="expense"),
                    Category(id=2,user_id=1,name="Salary",kind="income"),
                    Category(id=3,user_id=2,name="Food",kind="expense"),
                    Category(id=4,user_id=1,name="Travel",kind="expense")])
        db.flush()
        for uid,cid,kind,amount,day in [(1,1,"expense","0.10",1),(1,1,"expense","0.20",2),
            (1,2,"income","100.00",1),(2,3,"expense","999.00",1),(1,4,"expense","0.70",3)]:
            db.add(Transaction(user_id=uid,category_id=cid,kind=kind,amount=Decimal(amount),occurred_on=date(2026,10,day)))
        db.commit()
    identity = {"id":1}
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
        app.dependency_overrides.pop(get_db,None)
        app.dependency_overrides.pop(get_current_user,None)
        engine.dispose()

def test_summary_and_categories(context):
    client, identity = context
    params = "?start_date=2026-10-01&end_date=2026-10-31"
    result = client.get("/api/analytics/summary"+params)
    assert result.status_code == 200, result.text
    data = result.json()
    assert (data["income"], data["expenses"], data["balance"], data["transaction_count"]) == ("100.00","1.00","99.00",4)
    categories = client.get("/api/analytics/categories"+params).json()
    assert [(c["category"],c["amount"],c["percentage"]) for c in categories] == [("Travel","0.70","70.00"),("Food","0.30","30.00")]
    identity["id"] = 2
    assert client.get("/api/analytics/summary"+params).json()["expenses"] == "999.00"

def test_monthly_and_empty_ranges(context):
    client, _ = context
    rows = client.get("/api/analytics/monthly?start_date=2026-09-01&end_date=2026-11-30").json()
    assert [r["month"] for r in rows] == ["2026-09","2026-10","2026-11"]
    assert [r["expenses"] for r in rows] == ["0.00","1.00","0.00"]
    params = "?start_date=2026-11-01&end_date=2026-11-30"
    assert client.get("/api/analytics/categories"+params).json() == []
    assert client.get("/api/analytics/summary"+params).json()["balance"] == "0.00"
    assert client.get("/api/analytics/monthly"+params).json()[0]["income"] == "0.00"
    assert client.get("/api/analytics/summary?start_date=2026-12-01&end_date=2026-11-01").status_code == 422
