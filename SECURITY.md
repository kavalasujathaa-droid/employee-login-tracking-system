# Security policy

ELTS is a local educational prototype, not a production-ready attendance platform. Only use synthetic employee records. Report security issues privately to the project maintainers; do not post credentials, session cookies, audit records or exploit details in public issues.

Before any real deployment, remove demo accounts, set a strong persistent `SECRET_KEY`, set `ELTS_HTTPS=1` behind HTTPS, use a production WSGI server, add request rate limits and complete security/privacy review. Back up the database and restrict access to logs. The application reads `ELTS_DATABASE` for a custom database location. Environment variables must be set in the process environment; no `.env` loader is included.
