import csv
import io
from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.auth import get_current_user
from app.database import get_db
from app.models import Category, Transaction, User
from app.transactions import TransactionInput
from app.analytics import bounds, frame, totals

router = APIRouter(prefix="/api/reports", tags=["Reports"])
COLUMNS = ["occurred_on", "kind", "category", "amount", "description"]

class ImportRequest(BaseModel):
    csv_text: str = Field(min_length=1, max_length=1_000_000)

def safe_cell(value):
    # Prevent spreadsheet formula execution in user-controlled text.
    value = str(value or "")
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value

def csv_response(filename, columns, rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(columns)
    writer.writerows(rows)
    return Response(content=stream.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})

@router.post("/transactions/import")
def import_transactions(data: ImportRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    categories = {(c.kind, c.name): c.id for c in db.scalars(select(Category).where(Category.user_id == user.id))}
    pending = []
    try:
        reader = csv.DictReader(io.StringIO(data.csv_text.removeprefix("\ufeff"), newline=""), strict=True)
        if reader.fieldnames != COLUMNS:
            raise HTTPException(422, "CSV header must be: " + ",".join(COLUMNS))
        for index, row in enumerate(reader, start=2):
            if index > 1001:
                raise HTTPException(422, "Import is limited to 1000 transactions")
            if None in row or any(value is None for value in row.values()):
                raise HTTPException(422, f"Row {index}: incorrect number of columns")
            category_id = categories.get((row["kind"], row["category"]))
            if category_id is None:
                raise HTTPException(422, f"Row {index}: category not found or type mismatch")
            try:
                item = TransactionInput(category_id=category_id, kind=row["kind"], amount=row["amount"],
                                        occurred_on=row["occurred_on"], description=row["description"] or None)
            except ValidationError:
                raise HTTPException(422, f"Row {index}: invalid transaction values")
            pending.append(Transaction(user_id=user.id, **item.model_dump()))
    except csv.Error:
        raise HTTPException(422, "Malformed CSV")
    if not pending:
        raise HTTPException(422, "CSV contains no transactions")
    db.add_all(pending)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Import conflicts with existing records")
    return {"imported": len(pending)}

@router.get("/transactions/export")
def export_transactions(start_date: date | None = None, end_date: date | None = None,
                        user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(Transaction, Category.name).join(Category, Category.id == Transaction.category_id).where(
        Transaction.user_id == user.id, Category.user_id == user.id)
    if start_date and end_date and start_date > end_date:
        raise HTTPException(422, "Start date must not be after end date")
    if start_date:
        stmt = stmt.where(Transaction.occurred_on >= start_date)
    if end_date:
        stmt = stmt.where(Transaction.occurred_on <= end_date)
    records = db.execute(stmt.order_by(Transaction.occurred_on, Transaction.id).limit(10001)).all()
    if len(records) > 10000:
        raise HTTPException(422, "Select a narrower date range (maximum 10000 rows)")
    return csv_response("fintrack-transactions.csv", COLUMNS,
        [(t.occurred_on.isoformat(), t.kind, safe_cell(name), format(t.amount, ".2f"), safe_cell(t.description))
         for t, name in records])

@router.get("/summary/export")
def export_summary(start_date: date | None = None, end_date: date | None = None,
                   user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    start, end = bounds(start_date, end_date)
    summary = totals(frame(db, user.id, start, end))
    return csv_response("fintrack-summary.csv",
        ["start_date", "end_date", "income", "expenses", "net_balance", "transaction_count"],
        [(start.isoformat(), end.isoformat(), summary["income"], summary["expenses"],
          summary["balance"], summary["transaction_count"])])
