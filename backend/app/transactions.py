from datetime import date
from decimal import Decimal
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.auth import get_current_user
from app.database import get_db
from app.models import User, Category, Transaction

router = APIRouter(prefix="/api/transactions", tags=["Transactions"])
Kind = Literal["income", "expense"]

class TransactionInput(BaseModel):
    category_id: int = Field(gt=0)
    kind: Kind
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2, allow_inf_nan=False)
    occurred_on: date
    description: str | None = Field(default=None, max_length=500)

class TransactionResponse(TransactionInput):
    model_config = ConfigDict(from_attributes=True)
    id: int

def owned_transaction(db: Session, user_id: int, transaction_id: int):
    item = db.scalar(select(Transaction).where(Transaction.id == transaction_id, Transaction.user_id == user_id))
    if item is None:
        raise HTTPException(404, "Transaction not found")
    return item

def validate_category(db: Session, user_id: int, data: TransactionInput):
    category = db.scalar(select(Category).where(Category.id == data.category_id, Category.user_id == user_id, Category.kind == data.kind))
    if category is None:
        raise HTTPException(422, "Category must belong to you and match the transaction type")

def save(db: Session, item: Transaction):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Transaction conflicts with existing data")
    db.refresh(item)
    return item

@router.post("", response_model=TransactionResponse, status_code=201)
def create_transaction(data: TransactionInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    validate_category(db, user.id, data)
    item = Transaction(user_id=user.id, **data.model_dump())
    db.add(item)
    return save(db, item)

@router.get("", response_model=list[TransactionResponse])
def list_transactions(start_date: date | None = None, end_date: date | None = None,
                      kind: Kind | None = None, category_id: int | None = Query(default=None, gt=0),
                      offset: int = Query(default=0, ge=0), limit: int = Query(default=50, ge=1, le=100),
                      user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(422, "Start date must not be after end date")
    stmt = select(Transaction).where(Transaction.user_id == user.id)
    if start_date is not None:
        stmt = stmt.where(Transaction.occurred_on >= start_date)
    if end_date is not None:
        stmt = stmt.where(Transaction.occurred_on <= end_date)
    if kind is not None:
        stmt = stmt.where(Transaction.kind == kind)
    if category_id is not None:
        stmt = stmt.where(Transaction.category_id == category_id)
    return list(db.scalars(stmt.order_by(Transaction.occurred_on.desc(), Transaction.id.desc()).offset(offset).limit(limit)))

@router.get("/{transaction_id}", response_model=TransactionResponse)
def get_transaction(transaction_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return owned_transaction(db, user.id, transaction_id)

@router.put("/{transaction_id}", response_model=TransactionResponse)
def update_transaction(transaction_id: int, data: TransactionInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = owned_transaction(db, user.id, transaction_id)
    validate_category(db, user.id, data)
    for key, value in data.model_dump().items():
        setattr(item, key, value)
    return save(db, item)

@router.delete("/{transaction_id}", status_code=204)
def delete_transaction(transaction_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = owned_transaction(db, user.id, transaction_id)
    db.delete(item)
    db.commit()
    return Response(status_code=204)
