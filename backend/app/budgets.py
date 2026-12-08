from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Budget, Category, Transaction, User

router = APIRouter(prefix="/api/budgets", tags=["Budgets"])

class BudgetInput(BaseModel):
    category_id: int = Field(gt=0)
    month: date
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2, allow_inf_nan=False)
    alert_percent: int = Field(default=80, ge=1, le=100)

    @field_validator("month")
    @classmethod
    def first_day(cls, value: date):
        if value.day != 1 or value.year >= 9999:
            raise ValueError("Month must be the first day of a supported month")
        return value

class BudgetResponse(BudgetInput):
    id: int
    category_name: str
    spent: Decimal
    remaining: Decimal
    spending_percent: Decimal
    status: Literal["on_track", "warning", "limit_reached", "exceeded"]

def next_month(month: date):
    return date(month.year + (month.month == 12), 1 if month.month == 12 else month.month + 1, 1)

def owned(db: Session, user_id: int, budget_id: int):
    item = db.scalar(select(Budget).where(Budget.id == budget_id, Budget.user_id == user_id))
    if item is None:
        raise HTTPException(404, "Budget not found")
    return item

def validate_category(db: Session, user_id: int, category_id: int):
    category = db.scalar(select(Category).where(Category.id == category_id, Category.user_id == user_id, Category.kind == "expense"))
    if category is None:
        raise HTTPException(422, "Choose an expense category belonging to your account")
    return category

def commit(db: Session):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A budget already exists for this category and month, or the category is unavailable")

def summarize(db: Session, item: Budget):
    spent = db.scalar(select(func.coalesce(func.sum(Transaction.amount), 0)).where(
        Transaction.user_id == item.user_id,
        Transaction.category_id == item.category_id,
        Transaction.kind == "expense",
        Transaction.occurred_on >= item.month,
        Transaction.occurred_on < next_month(item.month),
    ))
    spent = Decimal(str(spent)).quantize(Decimal("0.01"))
    raw_percent = spent * 100 / item.amount
    status = "exceeded" if spent > item.amount else "limit_reached" if spent == item.amount else "warning" if raw_percent >= item.alert_percent else "on_track"
    return BudgetResponse(id=item.id, category_id=item.category_id,
        category_name=db.get(Category, item.category_id).name,
        month=item.month, amount=item.amount, alert_percent=item.alert_percent,
        spent=spent, remaining=item.amount-spent,
        spending_percent=raw_percent.quantize(Decimal("0.01")), status=status)

@router.post("", response_model=BudgetResponse, status_code=201)
def create_budget(data: BudgetInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    validate_category(db, user.id, data.category_id)
    item = Budget(user_id=user.id, kind="expense", **data.model_dump())
    db.add(item)
    commit(db)
    db.refresh(item)
    return summarize(db, item)

@router.get("", response_model=list[BudgetResponse])
def list_budgets(month: date | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    month = month or date.today().replace(day=1)
    if month.day != 1 or month.year >= 9999:
        raise HTTPException(422, "Month must be the first day of a supported month")
    items = db.scalars(select(Budget).where(Budget.user_id == user.id, Budget.month == month).order_by(Budget.category_id)).all()
    return [summarize(db, item) for item in items]

@router.get("/alerts", response_model=list[BudgetResponse])
def budget_alerts(month: date | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [item for item in list_budgets(month, user, db) if item.status != "on_track"]

@router.get("/{budget_id}", response_model=BudgetResponse)
def get_budget(budget_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return summarize(db, owned(db, user.id, budget_id))

@router.put("/{budget_id}", response_model=BudgetResponse)
def update_budget(budget_id: int, data: BudgetInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = owned(db, user.id, budget_id)
    validate_category(db, user.id, data.category_id)
    for key, value in data.model_dump().items():
        setattr(item, key, value)
    commit(db)
    db.refresh(item)
    return summarize(db, item)

@router.delete("/{budget_id}", status_code=204)
def delete_budget(budget_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(owned(db, user.id, budget_id))
    commit(db)
    return Response(status_code=204)
