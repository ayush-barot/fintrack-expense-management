# Transaction API

All routes require a valid bearer token. Amounts are positive decimal values with at most two fractional digits and 14 total digits. The category must belong to the authenticated user and match the transaction kind.

| Method | Path | Purpose |
|---|---|---|
| POST | /api/transactions | Create |
| GET | /api/transactions | List and filter |
| GET | /api/transactions/{id} | Retrieve |
| PUT | /api/transactions/{id} | Replace |
| DELETE | /api/transactions/{id} | Delete |

List filters: start_date, end_date (inclusive ISO dates), kind, category_id, offset, limit (1–100). Results are newest transaction date first.

Example request: `{"category_id":1,"kind":"expense","amount":"125.50","occurred_on":"2026-12-01","description":"Lunch"}`.

Category management API is the next stage; this stage requires an existing category. Tests seed categories directly. Runtime test execution is pending.
