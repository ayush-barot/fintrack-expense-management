# FinTrack

Personal expense and budget management system.

**Status:** Initial frontend/backend scaffold, PostgreSQL schema, Alembic migrations and authentication API implemented. Finance APIs and full frontend are pending. Runtime tests have not yet been verified.

## Local setup
Copy `.env.example` to `.env`. Set a URL-safe database password and a random JWT secret (generate with `python -c "import secrets; print(secrets.token_hex(32))"`). Run `docker compose up --build`. Migrations run automatically.

- Frontend: http://localhost:5173
- API docs: http://localhost:8000/docs
- Liveness: http://localhost:8000/health
- Readiness: http://localhost:8000/ready

## Authentication
| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/auth/register | Create account |
| POST | /api/auth/login | Get 30-minute bearer token |
| GET | /api/auth/me | Authenticated user profile |

Passwords use Argon2 hashing. JWTs are signed and validated for issuer, audience and expiration. Send access tokens as `Authorization: Bearer <token>`.

## Data model
Users own income/expense categories, transactions and monthly budgets. Exact decimal amounts and composite foreign keys protect financial data integrity. Default budget alert threshold is 80%.

## Tests
From the backend directory with dependencies installed, run `python -m pytest`. Authentication tests use an isolated SQLite user table; PostgreSQL integration testing is still required.

Never commit real credentials.
