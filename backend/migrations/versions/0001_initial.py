"""Initial financial schema."""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("categories",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("kind", sa.String(7), nullable=False),
        sa.UniqueConstraint("user_id", "name", "kind"),
        sa.UniqueConstraint("id", "user_id", "kind"),
        sa.CheckConstraint("kind IN ('income', 'expense')", name="ck_category_kind"))
    op.create_table("transactions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category_id", sa.Integer, nullable=False),
        sa.Column("kind", sa.String(7), nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("occurred_on", sa.Date, nullable=False),
        sa.Column("description", sa.String(500)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["category_id", "user_id", "kind"], ["categories.id", "categories.user_id", "categories.kind"], ondelete="RESTRICT"),
        sa.CheckConstraint("amount > 0", name="ck_transaction_amount"),
        sa.CheckConstraint("kind IN ('income', 'expense')", name="ck_transaction_kind"))
    op.create_index("ix_transaction_user_date", "transactions", ["user_id", "occurred_on"])
    op.create_table("budgets",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category_id", sa.Integer, nullable=False),
        sa.Column("kind", sa.String(7), server_default="expense", nullable=False),
        sa.Column("month", sa.Date, nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("alert_percent", sa.Integer, server_default="80", nullable=False),
        sa.ForeignKeyConstraint(["category_id", "user_id", "kind"], ["categories.id", "categories.user_id", "categories.kind"], ondelete="RESTRICT"),
        sa.UniqueConstraint("user_id", "category_id", "month"),
        sa.CheckConstraint("amount > 0", name="ck_budget_amount"),
        sa.CheckConstraint("kind = 'expense'", name="ck_budget_kind"),
        sa.CheckConstraint("EXTRACT(DAY FROM month) = 1", name="ck_budget_month_start"),
        sa.CheckConstraint("alert_percent BETWEEN 1 AND 100", name="ck_budget_alert_percent"))

def downgrade():
    op.drop_table("budgets")
    op.drop_index("ix_transaction_user_date", table_name="transactions")
    op.drop_table("transactions")
    op.drop_table("categories")
    op.drop_table("users")
