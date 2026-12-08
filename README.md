# FinTrack

Personal expense and budget management system.

**Status:** Initial frontend and backend scaffold, PostgreSQL schema and Alembic migrations implemented. Authentication and finance APIs are pending.

## Local setup
Copy `.env.example` to `.env`, replace the database password (use URL-safe characters), then run `docker compose up --build`. The backend applies migrations automatically.

- Frontend: http://localhost:5173
- API docs: http://localhost:8000/docs
- Liveness: http://localhost:8000/health
- Database readiness: http://localhost:8000/ready

## Data model
Users own income/expense categories, transactions and monthly expense budgets. Amounts use exact decimal storage. Composite foreign keys prevent transactions or budgets from referencing another user's category. Each expense category has at most one budget per month. Default alert threshold is 80%.

No real credentials should be committed.
