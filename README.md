# FinTrack — Personal Expense & Budget Management System

A full-stack personal finance application for recording income and expenses, managing monthly budgets and understanding spending patterns through financial analytics.

[Live application](https://fintrack-expense-management.vercel.app) · [Interactive API documentation](https://fintrack-expense-management-s9kr.onrender.com/docs) · [GitHub Actions](https://github.com/ayush-barot/fintrack-expense-management/actions)

## Application preview

![FinTrack dashboard showing sample income, expenses and savings](dashboard.png)

*Updated blue-and-white dashboard — sample financial data in light mode.*

## Features

- Secure registration and login using JWT and Argon2 password hashing.
- Income and expense transaction CRUD, date/type filters and pagination.
- Eleven default categories and custom category management.
- Category-based monthly budgets with configurable thresholds and overspending alerts.
- Pandas-powered summaries, monthly comparisons and category breakdowns.
- CSV transaction imports (up to 1,000 rows), transaction exports (up to 10,000 rows) and summary reports.
- Responsive blue-and-white React dashboard with horizontal navigation, light/dark themes, monthly trend and transaction balance charts, expense breakdown and recent transactions.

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

## How FinTrack works

### 1. Authentication and authorization

```mermaid
flowchart TD
    A[Register] --> B[Validate account details]
    B --> C[Hash password with Argon2]
    C --> D[(Store user in PostgreSQL)]
    E[Login] --> F[Verify credentials]
    D --> F
    F --> G{Credentials valid?}
    G -->|Yes| H[Issue JWT access token]
    G -->|No| I[Return authentication error]
    H --> J[Request protected API]
    J --> K[Validate token and user]
    K --> L[Access own financial records]
```

Registration validates input and stores only a password hash. Login returns a signed access token with a 30-minute lifetime. Each protected request resolves the authenticated user before accessing financial records.

### 2. Database relationships

```mermaid
erDiagram
    USERS ||--o{ CATEGORIES : owns
    USERS ||--o{ TRANSACTIONS : records
    USERS ||--o{ BUDGETS : creates
    CATEGORIES ||--o{ TRANSACTIONS : classifies
    CATEGORIES ||--o{ BUDGETS : tracks
    USERS {
        int id PK
        string email UK
        string full_name
        string password_hash
    }
    CATEGORIES {
        int id PK
        int user_id FK
        string name
        string kind
    }
    TRANSACTIONS {
        int id PK
        int user_id FK
        int category_id FK
        string kind
        decimal amount
        date occurred_on
        string description
    }
    BUDGETS {
        int id PK
        int user_id FK
        int category_id FK
        date month
        decimal amount
        int alert_percent
    }
```

Four relational models connect user-owned categories, transactions and budgets. Composite foreign keys enforce category ownership and transaction type. Monetary values use decimal precision. The diagram shows the principal fields rather than every column.

### 3. Category management

```mermaid
flowchart LR
    A[Authenticated user] --> B{Choose action}
    B --> C[Initialize default categories]
    B --> D[Create custom category]
    B --> E[Rename or delete category]
    C --> F[Check existing categories]
    D --> F
    E --> G[Check ownership and references]
    F --> H[(Save categories)]
    G -->|Allowed| H
    G -->|Referenced deletion| I[Reject request]
```

Users can initialize three income and eight expense categories, create their own, and rename or delete unused categories. Categories referenced by financial records cannot be deleted; category type cannot be changed.

![FinTrack category management](categories.png)

*Default income and expense categories in the redesigned interface.*

### 4. Transaction management

```mermaid
flowchart TD
    A[Add or edit income or expense] --> B[Pydantic input validation]
    B --> C[Check user and category ownership]
    C --> D{Valid request?}
    D -->|No| E[Return error]
    D -->|Yes| F[(Commit transaction)]
    F --> G[Transaction history]
    F --> H[Financial analytics on request]
    F --> I[Budget status on request]
```

Transactions support creation, retrieval, editing, deletion, filtering by date/type/category and pagination. Only the owner can read or modify a transaction. Financial summaries and budget calculations reflect saved changes on subsequent requests.

![FinTrack transaction history](transactions.png)

*Transaction history with date and type filters, signed amounts and edit/delete controls.*

### 5. Financial analytics

```mermaid
flowchart LR
    A[Select date range] --> B[Query user transactions]
    B --> C[Pandas DataFrame]
    C --> D[Income and expense totals]
    C --> E[Monthly grouping]
    C --> F[Expense category grouping]
    D --> G[Dashboard metrics]
    E --> H[Monthly comparison chart]
    F --> I[Spending breakdown]
```

Pandas groups transaction records using integer minor units to preserve precision. Net savings means income minus expenses for the selected period, not a bank balance.

**Illustrative verified sample:** eight transactions, INR 80,000 income, INR 30,000 expenses and INR 50,000 net savings.

![Green and red candlestick-style transaction balance chart](docs/transaction-balance.svg)

*Green candles increase cumulative balance (income); red candles decrease it (expenses). The sample amounts are unchanged, with an illustrative transaction order. This is a cash-flow visualization, not a stock-price or OHLC chart.*

![FinTrack dashboard with green and red transaction candles](candlestick.png)

*Actual application view showing the transaction balance chart, expense breakdown, budget alerts and latest transactions. Candles represent the cumulative balance of displayed transactions, starting at zero.*

### 6. Budget management and alerts

```mermaid
flowchart TD
    A[Set monthly category budget] --> B[Sum matching expense transactions]
    B --> C{Spent greater than limit?}
    C -->|Yes| D[Exceeded]
    C -->|No| E{Spent equals limit?}
    E -->|Yes| F[Limit reached]
    E -->|No| G{Alert threshold reached?}
    G -->|Yes| H[Warning]
    G -->|No| I[On track]
```

Budgets compare spending with the configured monthly limit and alert threshold (80% by default). Alerts are calculated on request and displayed in the application; email and push notifications are not implemented.

| Tested category | Spending | Budget | Usage | Status |
| --- | ---: | ---: | ---: | --- |
| Travel | INR 3,000 | INR 6,000 | 50% | On track |
| Food | INR 5,500 | INR 6,000 | 91.67% | Warning |
| Rent | INR 12,000 | INR 15,000 | 80% | Warning |
| Shopping | INR 4,500 | INR 4,000 | 112.50% | Exceeded |

![FinTrack monthly budget cards and overspending alerts](budgets.png)

*Monthly budget monitoring: green on track, yellow warning, red exceeded.*

### 7. CSV import and reporting

```mermaid
flowchart TD
    A[Upload transaction CSV] --> B[Validate header, rows and categories]
    B --> C{All rows valid?}
    C -->|No| D[Reject entire import]
    C -->|Yes| E[(Commit all transactions)]
    F[Select report date range] --> G[Query own records]
    G --> H[Transaction CSV]
    G --> I[Pandas financial summary]
    H --> J[Download CSV]
    I --> J
```

Import accepts up to 1,000 rows with existing categories and commits the file atomically. Re-importing the same file can create duplicates. Exports support date filtering and spreadsheet formula protection for user-controlled text. Transaction exports are capped at 10,000 rows.

![FinTrack CSV reports and import interface](reports.png)

*Date-range report export and CSV import interface.*

### 8. Testing and deployment workflow

```mermaid
flowchart TD
    A[GitHub main branch] --> B[GitHub Actions CI]
    B --> C[Pytest and PostgreSQL migrations]
    B --> D[TypeScript build and Playwright]
    A --> E[Vercel frontend deployment]
    A --> F[Render backend deployment]
    F --> G[Alembic migrations]
    G --> H[(Neon PostgreSQL)]
    E --> I[Live functionality checks]
    F --> I
```

CI and hosting are separate workflows; the current setup does not enforce CI success as an automatic production deployment gate. Backend deployment is managed through Render and frontend deployment through Vercel.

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

Both backend and browser jobs passed in [CI run #11](https://github.com/ayush-barot/fintrack-expense-management/actions/runs/48621995896) after the dashboard redesign. The workflow covers Pytest, PostgreSQL migrations, the TypeScript build and Playwright browser regression, including registration, transaction creation, budget alerts and CSV import/export.

Manual checks with eight sample transactions confirmed INR 80,000 income, INR 30,000 expenses and INR 50,000 net savings, along with the redesigned dashboard, candlestick-style balance visualization, four budgets and summary report download. Screenshots above show sample data, not real account balances.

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
