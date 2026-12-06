# V3 — Clear frontend

- Light-theme, responsive role dashboards and login form.
- Dedicated frontend folder, connected directly to Flask.
- Offline previews for sign-in and three roles, using synthetic data.
- Existing API and academic files retained.

# Changelog

## 2.0.0 — Showcase edition

- Redesigned sign-in and role dashboards with responsive navigation, KPI cards, SVG activity chart and searchable audit history.
- Added scoped analytics and health endpoints, audit date/status/name filters, and browser security headers.
- Expanded integration test suite from 7 to 13 tests; added mock-data UI screenshots and OpenAPI reference.
- Preserved both supplied academic documents byte-for-byte.

Runtime integration tests remain pending because Flask and Werkzeug could not be installed in the packaging environment.
