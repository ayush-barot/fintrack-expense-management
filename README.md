# FinTrack — Personal Expense & Budget Management System

A full-stack personal finance application for recording income and expenses, managing monthly budgets and understanding spending patterns through financial analytics.

[Live application](https://fintrack-expense-management.vercel.app) · [Interactive API documentation](https://fintrack-expense-management-s9kr.onrender.com/docs) · [GitHub Actions](https://github.com/ayush-barot/fintrack-expense-management/actions)

## Features

- Secure registration and login using JWT and Argon2 password hashing.
- Income and expense transaction CRUD, date/type filters and pagination.
- Eleven default categories and custom category management.
- Category-based monthly budgets with configurable thresholds and overspending alerts.
- Pandas-powered summaries, monthly comparisons and category breakdowns.
- CSV transaction imports (up to 1,000 rows), transaction exports (up to 10,000 rows) and summary reports.
- Responsive React dashboard with light and dark themes.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React, TypeScript, Vite, CSS |
| Backend | Python, FastAPI, Pydantic, Pandas |
| Database | PostgreSQL, SQLAlchemy, Alembic |
| Security | JWT, Argon2, authenticated user-scoped queries |
| Testing | Pytest, Playwright, GitHub Actions |
| Deployment | Docker, Vercel, Render, Neon |

## Architecture

```mermaid
flowchart LR
  U[Browser] --> V[Vercel React frontend]
  V -->|Same-origin API proxy| R[Render FastAPI]
  R --> N[(Neon PostgreSQL)]
  G[GitHub] --> C[GitHub Actions CI]
  G --> V
```

The API uses four relational domain models (users, categories, transactions and budgets) with decimal financial amounts and ownership constraints. There are 28 application routes including two health checks.

## API reference

| Route prefix | Methods / features |
| --- | --- |
| /api/auth | Register, login, current profile |
| /api/transactions | Create, list, read, replace, delete |
| /api/categories | List, create, initialize defaults, read, rename, delete |
| /api/budgets | Create, list, alerts, read, replace, delete |
| /api/analytics | Summary, monthly trends, category breakdown |
| /api/reports | CSV import, transaction export, summary export |
| /health, /ready | Liveness and database readiness |

Protected routes require a bearer token. See [live Swagger documentation](https://fintrack-expense-management-s9kr.onrender.com/docs) for request schemas and response formats.

## Run locally

Prerequisites: Docker and Docker Compose.

1. Clone this repository.
2. Copy .env.example to .env. Set a URL-safe database password and generate a random JWT secret with at least 32 characters (for example using Python secrets.token_hex(32)).
3. Run `docker compose up --build`.
4. Open the frontend on local port 5173 and Swagger UI on local port 8000 at /docs.

Register a new account and initialize default categories from the Categories page before recording transactions. Never commit real credentials.

## Testing

Backend Pytest and PostgreSQL integration jobs passed in CI run 48149542588. The initial Playwright job failed at browser installation because its pinned version did not support the runner OS; the workflow now pins Ubuntu 24.04 and awaits fresh results.

Live manual checks confirmed dashboard totals, transaction creation, default categories, budget warnings and overspending, and report download using sample data. CSV import and full browser regression remain to be verified.

## Documentation

- [Transactions](docs/transactions.md)
- [Categories](docs/categories.md)
- [Budgets](docs/budgets.md)
- [Analytics](docs/analytics.md)
- [Frontend](docs/frontend.md)
- [CSV reports](docs/reports.md)
- [Testing](docs/testing.md)
- [Deployment](docs/deployment.md)

## Deployment notes

The frontend is hosted on Vercel, the Dockerized API on Render, and PostgreSQL on Neon. Render's free instance can sleep when inactive; the first request may take longer. Financial amounts are displayed in INR; this application does not connect to bank accounts or perform currency conversion.

## License

MIT — see [LICENSE](LICENSE).
