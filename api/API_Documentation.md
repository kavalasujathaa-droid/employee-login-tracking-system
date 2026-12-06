# ELTS — Internal REST API Reference

Base URL: `http://127.0.0.1:5000`. These newly developed endpoints are implemented in `../source_code/app.py`. No third-party API, paid key, or external service is required.

## Authentication

Use a cookie-aware HTTP client. First call `GET /api/csrf` and save the returned token. Include the session cookie and `X-CSRF-Token` on every POST. After login, the session and token rotate; use the new token from the login response. JSON requests need `Content-Type: application/json`.

| Method | Endpoint | Permission | Purpose |
|---|---|---|---|
| GET | `/api/csrf` | Public | Issue CSRF token |
| POST | `/api/login` | Public | Verify credentials, record login or failure |
| POST | `/api/logout` | Authenticated | End session and save duration |
| GET | `/api/dashboard` | Authenticated | Role-specific KPIs and recent activity |
| GET | `/api/logs?status=active` | Authenticated | Filter scoped audit records; max 200 |
| GET | `/api/analytics` | Authenticated | Role-scoped 14-day login counts |
| GET | `/api/health` | Public | Database readiness check |
| GET | `/api/users` | Admin | List accounts (no hashes) |
| GET | `/api/departments` | Admin | List departments |
| POST | `/api/users` | Admin | Create account |
| POST | `/api/users/{id}/unlock` | Admin | Clear lock and failed attempts |
| POST | `/api/users/{id}/active` | Admin | Activate/deactivate account |
| GET | `/api/reports?period=daily&date=2026-12-06` | Admin, manager | Attendance records in JSON |
| GET | `/api/reports?period=monthly&date=2026-12-06&format=csv` | Admin, manager | Download attendance CSV |

Managers see records from their own department. Employees see only their own logs; they cannot use the reporting or account-management APIs. Successful login records have `active`, `logged_out` or `timed_out` status; failed records may have `failed`, `locked` or `inactive`. JSON timestamps are Unix seconds in UTC; CSV timestamps are ISO 8601 with IST offset. Dates in report filters are IST. Weekly reports start on Monday; monthly reports start on the first day. Reports group records by login time, not overlapping session time.

## Example requests and responses

### POST /api/login

```json
{"identifier":"employee","password":"DemoOnly123!"}
```

Example response (200; illustrative token):

```json
{"message":"Login successful","role":"employee","is_late":false,"csrf_token":"<new-token>"}
```

### POST /api/users

```json
{"username":"demo2","email":"demo2@example.test","full_name":"Demo Employee 2","password":"DemoOnly123!","role":"employee","dept_id":1,"shift_start":"09:00"}
```

Returns `201` with `{"id":4}` (ID varies). Roles: admin, manager, employee. Managers require a department ID.

### POST /api/users/{id}/active

```json
{"active":false}
```

Returns 200 on success; deactivation closes the account's active sessions. An administrator cannot deactivate their own account.

### GET /api/dashboard

Returns `user`, `weekly_hours`, `online_users`, `late_today`, `punctuality`, `recent_logs`. Values depend on role and current activity. Weekly hours are totals of sessions started in the current week; overlapping sessions may be counted separately.

### GET /api/reports

Parameters: `period` = daily, weekly, monthly; `date` = YYYY-MM-DD; `format=csv` for CSV (otherwise JSON). Returns period, start, end_exclusive and records. CSV columns: user_id, full_name, login_time, logout_time, duration, status, is_late.

## HTTP status codes

200 success; 201 created; 400 malformed input or CSRF failure; 401 invalid credentials or unauthenticated; 403 forbidden role; 404 unknown account or endpoint; 409 conflict; 423 account locked.

For production, use HTTPS, a persistent secret, request throttling, proper privacy controls and security review. The included implementation is a local educational prototype.

## Additional endpoints and filters

`GET /api/analytics` returns `{ "days": [{ "date": "2026-12-06", "successful": 3, "failed": 1, "late": 1 }] }` (illustrative entry; actual response contains 14 chronological IST dates). Counts represent events, not unique people.

`GET /api/logs` supports optional `q` (literal name/identifier substring), `date` (YYYY-MM-DD, IST), and `status` (one of the listed statuses). Filters combine with AND.

`GET /api/health` returns `{"status":"ok"}` when the database responds.

[OpenAPI 3.1 specification](openapi.json) is included for API exploration.
