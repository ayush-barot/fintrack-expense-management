# Financial analytics

All endpoints require bearer authentication and accept inclusive ISO start_date and end_date filters. Defaults: first day of current server month through today. Supply both dates for historical reports. Ranges are limited to 3661 days.

| Method | Path | Purpose |
|---|---|---|
| GET | /api/analytics/summary | Income, expenses, net balance and transaction count |
| GET | /api/analytics/monthly | Monthly income, expenses and balance, including empty months |
| GET | /api/analytics/categories | Expense breakdown by category, percentage and count |

Pandas groups user-scoped records, with integer minor units for aggregation and decimal strings in responses. Balance means income minus expenses within the selected period, not a bank account balance. Category percentages are rounded independently. Monthly results respect the selected boundaries even for partial months. No external bank integration. Tests cover empty ranges, user isolation, decimal precision and monthly gaps; execution is pending.
