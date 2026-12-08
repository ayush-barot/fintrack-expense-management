# Category API

All routes require bearer authentication.

| Method | Path | Purpose |
|---|---|---|
| GET | /api/categories | List categories; optional kind filter |
| POST | /api/categories | Create custom category |
| POST | /api/categories/defaults | Add missing default categories |
| GET | /api/categories/{id} | Retrieve owned category |
| PUT | /api/categories/{id} | Rename category |
| DELETE | /api/categories/{id} | Delete unused category |

After registration, call the defaults endpoint explicitly to initialize 3 income and 8 expense categories. Repeated calls do not duplicate existing exact names. Category type is immutable. Categories referenced by transactions or budgets cannot be deleted. Duplicate names are rejected within the same user and type (case-sensitive). Runtime tests are pending.
