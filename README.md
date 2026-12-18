# Swiss Build AI Business Assistant

*Intelligent Automation. Better Decisions. Smarter Business.*

A portfolio demonstration of how Anthropic Claude can support a South African hardware wholesaler: executive briefings, reports, supplier analysis, document processing, MCP tools, Microsoft 365 architecture and scheduled automations.

**All business data is synthetic demo data.** Nothing here is real Swiss Build information.

## What is live, simulated or waiting for credentials

| Capability | Status |
|---|---|
| Dashboard, database, RBAC, audit log, approvals, automations, PDF/DOCX export, MCP server | **Live** (runs locally, covered by tests) |
| Claude-written reports and chat | **Live when `ANTHROPIC_API_KEY` is set and `AI_EXTERNAL_PROCESSING_APPROVED=true`**; otherwise clearly labelled **offline templates** |
| Microsoft 365 (Outlook, Calendar, OneDrive, SharePoint) | **Mock data** until Entra ID credentials are added. The Graph client is written but has not been tested against a real tenant |
| Claude Projects | Documented in `docs/CLAUDE_PROJECTS_GUIDE.md`. The app's Projects page is the app's own department model, not native Claude Projects |
| Claude Skills | Five real `SKILL.md` folders in `skills/`. The app loads their text as prompts; native Skills run inside Claude |

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env            # add keys here, never in code
cd frontend && npm install && npm run build && cd ..
cd backend && uvicorn app.main:app --port 8000
```
Open http://localhost:8000. Demo logins: `director@`, `procurement@`, `staff@`, `auditor@` + `demo.swissbuild.example`, password set in `backend/app/seed.py` (change it).

Run tests: `cd backend && python -m pytest -q`

See `docs/` for the full guides and `docs/DEMO_SCRIPT.md` for the 10 minute walkthrough.
