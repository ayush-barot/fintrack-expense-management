from datetime import date
from decimal import Decimal
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.auth import get_current_user
from app.database import get_db
from app.models import User, Category, Transaction

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])

def money(cents):
    return format(Decimal(int(cents)) / Decimal(100), ".2f")

def bounds(start_date, end_date):
    today = date.today()
    start = start_date or today.replace(day=1)
    end = end_date or today
    if start > end:
        raise HTTPException(422, "Start date must not be after end date")
    if (end - start).days > 3660:
        raise HTTPException(422, "Select a date range of at most 3661 days")
    return start, end

def frame(db, user_id, start, end):
    stmt = select(Transaction.occurred_on, Transaction.kind, Transaction.amount,
                  Category.id, Category.name).join(Category, Category.id == Transaction.category_id).where(
        Transaction.user_id == user_id, Category.user_id == user_id,
        Transaction.occurred_on >= start, Transaction.occurred_on <= end)
    records = [(day.isoformat(), kind, int(amount * 100), category_id, name)
               for day, kind, amount, category_id, name in db.execute(stmt)]
    df = pd.DataFrame(records, columns=["day", "kind", "cents", "category_id", "category"])
    # Python integers avoid binary floating point and fixed-width overflow in totals.
    df["cents"] = pd.Series([row[2] for row in records], dtype=object)
    return df

def totals(df):
    income = sum(df.loc[df["kind"] == "income", "cents"], 0)
    expense = sum(df.loc[df["kind"] == "expense", "cents"], 0)
    return {"income": money(income), "expenses": money(expense),
            "balance": money(income - expense), "transaction_count": len(df)}

@router.get("/summary")
def summary(start_date: date | None = None, end_date: date | None = None,
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    start, end = bounds(start_date, end_date)
    return {"start_date": start, "end_date": end, **totals(frame(db, user.id, start, end))}

@router.get("/monthly")
def monthly(start_date: date | None = None, end_date: date | None = None,
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    start, end = bounds(start_date, end_date)
    df = frame(db, user.id, start, end)
    df["month"] = df["day"].str[:7]
    groups = dict(tuple(df.groupby("month")))
    rows = []
    cursor = start.replace(day=1)
    while cursor <= end:
        key = cursor.isoformat()[:7]
        rows.append({"month": key, **totals(groups.get(key, df.iloc[:0]))})
        if cursor.year == 9999 and cursor.month == 12:
            break
        cursor = date(cursor.year + (cursor.month == 12), 1 if cursor.month == 12 else cursor.month + 1, 1)
    return rows

@router.get("/categories")
def categories(start_date: date | None = None, end_date: date | None = None,
               user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    start, end = bounds(start_date, end_date)
    df = frame(db, user.id, start, end)
    expenses = df[df["kind"] == "expense"]
    total = sum(expenses["cents"], 0)
    rows = []
    for (category_id, name), group in expenses.groupby(["category_id", "category"]):
        amount = sum(group["cents"], 0)
        rows.append({"category_id": int(category_id), "category": name, "amount": money(amount),
                     "percentage": format(Decimal(amount) * 100 / Decimal(total), ".2f") if total else "0.00",
                     "transaction_count": len(group)})
    return sorted(rows, key=lambda row: (-Decimal(row["amount"]), row["category_id"]))
