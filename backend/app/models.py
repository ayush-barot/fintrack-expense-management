from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import (CheckConstraint, Date, DateTime, ForeignKey, ForeignKeyConstraint,
                        Index, Numeric, String, UniqueConstraint, func)
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class Category(Base):
    __tablename__ = "categories"
    __table_args__ = (
        UniqueConstraint("user_id", "name", "kind"),
        UniqueConstraint("id", "user_id", "kind"),
        CheckConstraint("kind IN ('income', 'expense')", name="ck_category_kind"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(7))

class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        ForeignKeyConstraint(["category_id", "user_id", "kind"], ["categories.id", "categories.user_id", "categories.kind"], ondelete="RESTRICT"),
        CheckConstraint("amount > 0", name="ck_transaction_amount"),
        CheckConstraint("kind IN ('income', 'expense')", name="ck_transaction_kind"),
        Index("ix_transaction_user_date", "user_id", "occurred_on"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    category_id: Mapped[int] = mapped_column()
    kind: Mapped[str] = mapped_column(String(7))
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    occurred_on: Mapped[date] = mapped_column(Date)
    description: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class Budget(Base):
    __tablename__ = "budgets"
    __table_args__ = (
        ForeignKeyConstraint(["category_id", "user_id", "kind"], ["categories.id", "categories.user_id", "categories.kind"], ondelete="RESTRICT"),
        UniqueConstraint("user_id", "category_id", "month"),
        CheckConstraint("amount > 0", name="ck_budget_amount"),
        CheckConstraint("kind = 'expense'", name="ck_budget_kind"),
        CheckConstraint("EXTRACT(DAY FROM month) = 1", name="ck_budget_month_start"),
        CheckConstraint("alert_percent BETWEEN 1 AND 100", name="ck_budget_alert_percent"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    category_id: Mapped[int] = mapped_column()
    kind: Mapped[str] = mapped_column(String(7), default="expense", server_default="expense")
    month: Mapped[date] = mapped_column(Date)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    alert_percent: Mapped[int] = mapped_column(default=80, server_default="80")
