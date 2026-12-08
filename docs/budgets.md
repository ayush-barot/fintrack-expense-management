# Budget API

All six routes require a bearer token. A budget is unique per user, expense category and month. Use the first day of the month (YYYY-MM-01). The default warning threshold is 80%.

| Method | Path | Purpose |
|---|---|---|
| POST | /api/budgets | Create monthly budget |
| GET | /api/budgets | List budgets for month |
| GET | /api/budgets/alerts | List budgets at or above threshold |
| GET | /api/budgets/{id} | Get current spending and budget |
| PUT | /api/budgets/{id} | Replace budget |
| DELETE | /api/budgets/{id} | Delete budget |

List and alerts accept an optional month query parameter; default is the server's current calendar month. Spending is calculated on demand from expense transactions in the relevant category and calendar month, so edits and deletions are reflected on the next API request. Decimal amounts and percentages are serialized as strings. Negative remaining amounts indicate overspending.

Statuses: on_track, warning (at or above configured threshold but below limit), limit_reached, exceeded. Alerts are computed in-app API responses, not email or push notifications. Frontend presentation is pending.

SQLite API tests use an adapted budget table because the production migration uses PostgreSQL EXTRACT syntax. PostgreSQL integration and runtime verification remain pending.
