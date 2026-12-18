# Swiss Build AI Business Assistant

> A demonstration business-automation platform showing how Anthropic Claude could help the management of a South African hardware wholesaler with briefings, reports, supplier and stock analysis, and routine admin, using synthetic data only.

## Overview

Managers of a mid-sized wholesaler spend a lot of time gathering numbers, reading documents and writing routine reports and letters. This project explores how an AI assistant, working inside clear access, approval and data-governance rules, could take on that preparation work while a person stays in control of anything that leaves the company.

The current version runs locally with synthetic data for a fictional Swiss Build (Pty) Ltd. **Without an API key it runs in offline mode**, where every generated report is a clearly labelled template and not AI output. See [Project status](#project-status) for exactly what is and is not verified.

This project was built with AI assistance (Claude). I set the requirements and scope, and ran and tested the result locally.

## Features

Implemented and covered by automated tests:

- Executive dashboard with KPIs, a revenue chart, calendar, activity feed and seven quick actions
- Role-based access (director, manager, staff, auditor), audit log and retention purge
- Approval queue: emails and calendar events are only simulated, and only after the Director approves
- Five scheduled automations (daily briefing, weekly report, supplier monitoring, document processing, inventory alerts) with retries and execution history
- Management and supplier reports exported to PDF and Word
- MCP server with 8 tools (6 read-only, 1 that writes an internal record, 1 that only queues an approval)
- Five Claude Skill folders (`skills/*/SKILL.md`)

Written but not verified against the real service:

- Live Claude calls (tested with a stubbed client only)
- Microsoft Graph client for Outlook, Calendar, OneDrive and SharePoint (the app uses labelled mock data)

Planned: email/Teams notifications, token revocation, multi-factor authentication, UI tests.

## Screenshots / Demo

*Screenshots to be added after I review the interface in my browser.*

```text
docs/
  screenshots/
    dashboard.png
    reports.png
```

## Technology stack

- **Language:** Python, TypeScript
- **Framework:** FastAPI, React, Tailwind CSS
- **Database:** SQLite (SQLAlchemy; PostgreSQL-compatible)
- **Tools / APIs:** Anthropic API, Model Context Protocol SDK, Microsoft Graph (mock by default), APScheduler, ReportLab, python-docx, Recharts, pytest

## Architecture

The React front end calls a FastAPI backend with a signed bearer token. Every route checks the user's role. Business workflows read data through a read-only analytics layer, then ask one AI service for the text. That service only sends data to Claude when a key is set **and** `AI_EXTERNAL_PROCESSING_APPROVED=true`; otherwise it returns a labelled template. Outbound actions go through an approval queue. The MCP server reuses the same services, permissions and audit log.

```text
backend/app/      routes, models, services, integrations, automations, security
backend/tests/    pytest suite
mcp_server/       MCP server and tools
skills/           Claude Skill folders
frontend/src/     React + TypeScript dashboard
scripts/          command-line automation runner
docs/             guides, demo script, handover
```

## Getting started

### Prerequisites

- Python 3.11 or newer
- Node.js 20 or newer
- Git

### Installation

```powershell
git clone https://github.com/mongeziii/REPOSITORY-NAME.git
cd REPOSITORY-NAME

python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
Copy-Item .env.example .env

cd frontend
npm install
npm run build
cd ..
```

On macOS or Linux: `source .venv/bin/activate` and `cp .env.example .env`.

## Configuration

Copy `.env.example` to `.env` and keep real values out of Git. The app runs with every key blank.

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Signs login tokens; use a long random value |
| `DATABASE_URL` | SQLite by default; a PostgreSQL URL also works |
| `ANTHROPIC_API_KEY` | Enables live Claude; blank = offline templates |
| `AI_EXTERNAL_PROCESSING_APPROVED` | Must be `true` before any data is sent to Claude |
| `MS_TENANT_ID`, `MS_CLIENT_ID`, `MS_CLIENT_SECRET` | Microsoft Entra ID app; blank = mock data |

Never commit passwords, tokens, private keys or a real `.env` file.

## Usage

```powershell
cd backend
New-Item -ItemType Directory -Force data
uvicorn app.main:app --port 8000
```

Open http://localhost:8000 and sign in as `director@demo.swissbuild.example`. The demo password is defined in `backend/app/seed.py` and is for synthetic demo data only; change it before any other use. Other demo roles: `procurement@`, `finance@`, `warehouse@`, `staff@`, `auditor@` (same domain).

Run an automation from the command line: `python scripts/run_automation.py inventory_alerts`

Run the tests: `cd backend; python -m pytest -q`

## Project status

| Area | Status |
|---|---|
| API, database, access control, audit, approvals, automations, exports | Complete, covered by 35 automated tests |
| MCP server | Tested with an MCP client over stdio; not tested with Claude Desktop |
| Live Claude calls | Not run against the real API |
| Microsoft Graph client | Written, not tested against a real tenant |
| React interface | Type-checks and builds; not yet reviewed visually by me; no UI tests |
| Projects page | The app's own department model, not native Claude Projects |
| Skills | Real `SKILL.md` folders; the app loads them as prompts, which is not the native Skills runtime |

Security items still open: HTTPS, account lockout, token revocation, multi-factor authentication, encryption at rest. See `docs/SECURITY_AND_POPIA.md` (not legal advice).

## What I learned

*Write this section in your own words before publishing. Prompts you could answer: what you learned about MCP and tool permissions; why the approval step and the offline fallback exist; what the tests caught (for example, the retry-count bug); what you would verify before using real data.*

## Future improvements

- Run and record a live Claude session, then update the status table
- Test the Graph client against a Microsoft 365 developer tenant
- Add UI tests and real screenshots
- Add email/Teams notifications and token revocation
- Test on PostgreSQL

## Author

**Elihle Mongezi Shezi**  
[GitHub](https://github.com/mongeziii)

## Licence

No licence has been selected yet. Add one (for example MIT) before others reuse the code.
