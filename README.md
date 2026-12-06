<div align="center">
  <img src="docs/assets/banner.svg" alt="ELTS — Employee Login Tracking System" width="100%" />

  <p><strong>Secure portal authentication · Attendance analytics · Role-based access</strong></p>

  ![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
  ![Flask](https://img.shields.io/badge/Flask-3.1-000000?logo=flask)
  ![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite)
  ![Tests](https://img.shields.io/badge/Testing-pytest-0A9EDC?logo=pytest)
  ![Project](https://img.shields.io/badge/Project-Software%20Engineering%20PBL-6366F1)

  **[Documentation](docs/01_Project_Documentation.pdf) · [Presentation](docs/02_Project_Presentation.pptx) · [API Reference](api/API_Documentation.md) · [Quick Start](#quick-start) · [Team](#team)**

  VVITU • CSE (Artificial Intelligence & Machine Learning) • 2026–27
</div>

---

## Table of Contents

- [Overview](#overview)
- [Team](#team)
- [Highlights](#highlights)
- [Frontend V3](#frontend-v3--clean-and-responsive)
- [Interface preview](#interface-preview)
- [Key features](#key-features)
- [Architecture](#architecture)
- [Project structure](#project-structure)
- [Quick start](#quick-start)
- [API reference](#api-reference)
- [Testing and continuous integration](#testing-and-continuous-integration)
- [Academic submission](#academic-submission)
- [Scope and limitations](#scope-and-limitations)
- [Project credits](#project-credits)
- [Contributing and security](#contributing-and-security)

---

## Overview

Employee Login Tracking System (ELTS) is a web-based academic prototype that replaces manual portal attendance records with timestamped login events, session-duration calculation, shift punctuality checks and role-scoped attendance reporting.

## Team

Developed by the following team members as part of the Software Engineering PBL at VVITU, CSE (AIML), 2026–27.

| S. No. | Name |
| :---: | --- |
| 1 | KOLUSU POORNA SAI RAHUL |
| 2 | KOMIRISETTY OM SRI PAVAN |
| 3 | KOMMALAPATI VARUN |
| 4 | KOMMANABOYINA ARCHANA YADAV |
| 5 | KOMMAREDDY NAGI REDDY |

## Highlights

- 🔐 **Secure authentication** — salted PBKDF2-SHA256 hashing, CSRF validation, signed session cookies
- ⏱️ **Session tracking** — login/logout audit trail, duration calculation, 30-minute inactivity timeout
- 🛡️ **Account protection** — lockout after five failed attempts, administrator unlock
- 📊 **Attendance analytics** — shift punctuality, weekly hours, 14-day activity chart
- 👥 **Role-based access** — Administrator, Department Manager and Employee views
- 📤 **Reporting** — daily, weekly and monthly records with CSV export
- 🌐 **REST API** — 12 JSON routes plus OpenAPI specification

## Frontend V3 — clean and responsive

Open [`frontend/preview/index.html`](frontend/preview/index.html) after extracting the ZIP to explore the interface without installing Python. Choose Administrator, Manager or Employee using the preview navigation. This is a synthetic offline UI demo, not real authentication. For working login, database and APIs, follow [Quick Start](#quick-start).

The actual Flask frontend is organized separately in [`frontend/`](frontend/).

## Interface preview

Screenshots below show the actual HTML/CSS/JavaScript interface rendered with **synthetic offline API data** for illustration; they are not screenshots of a running Flask server.

| Sign-in | Mobile dashboard |
| --- | --- |
| ![Sign-in preview](docs/assets/login-preview.png) | <img src="docs/assets/mobile-preview.png" alt="Mobile dashboard preview" width="220"> |

![Dashboard preview](docs/assets/dashboard-preview.png)

## Key features

| Module | Capabilities |
| --- | --- |
| Authentication | Username/email sign-in, salted PBKDF2-SHA256 password hashing, CSRF validation |
| Session management | Login/logout audit trail, duration tracking, 30-minute inactivity timeout |
| Account security | Lockout after five failed attempts for one hour; administrator unlock |
| Attendance | First-login punctuality against configured shift; weekly session hours, 14-day activity chart |
| Administration | Account creation, activation/deactivation, user list, scoped audit API and name/date/status filters |
| Reporting | Daily, weekly and monthly attendance records; CSV export |

## Architecture

```mermaid
flowchart TD
    U[Administrator / Manager / Employee] --> UI[HTML + CSS + JavaScript]
    UI --> API[Flask application / REST API]
    API --> A[Authentication and CSRF]
    API --> R[Role-scoped dashboards and reports]
    A --> DB[(SQLite)]
    R --> DB
    DB --- T[Users / Departments / Login logs]
```

| Role | Access |
| --- | --- |
| Administrator | All accounts and attendance records; account management |
| Department manager | Own department attendance and reports |
| Employee | Own dashboard and login history |

## Project structure

```text
employee-login-tracking-system/
├── .github/                  # CI, issues and pull request templates
├── api/                      # REST API reference and HTTP examples
├── docs/
│   ├── 01_Project_Documentation.pdf
│   ├── 02_Project_Presentation.pptx
│   └── assets/               # Repository artwork
├── frontend/                 # Actual Flask UI + offline role previews
│   ├── templates/
│   ├── static/
│   └── preview/
├── source_code/
│   ├── app.py                # Flask application and API endpoints
│   ├── schema.sql            # Relational database schema
│   ├── seed.py               # Synthetic demo data
│   ├── requirements.txt
│   └── tests/                # Integration tests
├── .gitignore
├── CONTRIBUTING.md
├── SECURITY.md
└── README.md
```

## Quick start

**Prerequisites:** Python 3.11+ and a web browser. No external API key is required.

**Windows PowerShell**, from the repository root:

```powershell
cd source_code
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe seed.py
.\.venv\Scripts\python.exe app.py
```

**macOS / Linux:**

```bash
cd source_code
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python seed.py
.venv/bin/python app.py
```

Open **http://127.0.0.1:5000**. Seeded demo accounts use the synthetic password `DemoOnly123!`.

| Username | Role |
| --- | --- |
| `admin` | Administrator |
| `manager` | Department manager |
| `employee` | Employee |

> ⚠️ Local demonstration only. Never expose demo accounts or real employee data to the public internet.

## API reference

The internal REST API uses JSON, signed session cookies and CSRF tokens. No third-party service is required.

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/csrf` | Obtain CSRF token |
| POST | `/api/login` | Authenticate and log event |
| POST | `/api/logout` | Close active session |
| GET | `/api/dashboard` | Role-scoped dashboard |
| GET | `/api/logs` | Searchable, scoped audit history |
| GET | `/api/analytics` | 14-day role-scoped login counts |
| GET | `/api/health` | Health check |
| GET / POST | `/api/users` | Admin account list / creation |
| GET | `/api/departments` | Admin department list |
| POST | `/api/users/{id}/unlock` | Admin account unlock |
| POST | `/api/users/{id}/active` | Admin account activation |
| GET | `/api/reports` | Attendance records or CSV |

See the [complete API reference](api/API_Documentation.md), [OpenAPI specification](api/openapi.json), and [sample requests](api/requests.http).

## Testing and continuous integration

Thirteen pytest integration tests cover authentication, CSRF, roles, department isolation, lockout/unlock, timeout, reports, account creation, analytics, audit filters, security headers and HTML routes. These runtime tests are included but were not executed in the packaging environment. Run from `source_code/` using your virtual environment:

```bash
python -m pytest -q
```

The included [GitHub Actions workflow](.github/workflows/ci.yml) installs dependencies and runs tests on pushes and pull requests. The workflow has not yet run on GitHub. Packaging checks are recorded in [verification notes](docs/VERIFICATION.md).

See [CHANGELOG.md](CHANGELOG.md) for release notes.

## Academic submission

| Deliverable | File |
| --- | --- |
| Project documentation | [PDF](docs/01_Project_Documentation.pdf) |
| Project presentation | [PPTX](docs/02_Project_Presentation.pptx) |
| Source code | [Runnable Flask prototype](source_code/) |
| Developed APIs | [API documentation](api/API_Documentation.md) |
| Team | [Team members](#team) |

The supplied PDF is a project summary/viva guide with cover and certificate. Both supplied documents are preserved unchanged. The source code and APIs are newly generated to demonstrate the described requirements, not recovered original code. The supplied materials describe an earlier 18-test result; that is not a test result for this implementation.

## Scope and limitations

This prototype tracks web-portal sessions, not operating-system logins or physical attendance. It uses SQLite, Flask signed sessions, custom CSRF checks and custom responsive CSS and SVG charts; Flask-Login, Flask-WTF, MySQL, Bootstrap and Chart.js from the original design are not implemented. The timeout is checked on server requests, not by a background scheduler. Audit history is capped at 200 rows; full profile editing and password reset are not included. UTC timestamps are displayed/reported in IST. Production hardening and deployment are outside this submission.

## Project credits

Developed as a Software Engineering PBL academic submission by the [team above](#team), VVITU, CSE (AIML), 2026–27. Supervisor details appear in the supplied academic documents. Source code and API reference were prepared with AI assistance.

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). No open-source license is assigned without the project owners' approval.
