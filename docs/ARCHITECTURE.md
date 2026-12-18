# Architecture

```
React + TypeScript + Tailwind (frontend/)
        | HTTPS /api (bearer token)
FastAPI (backend/app)
  api/routes.py        validated endpoints, RBAC via require(permission)
  services/ai_service  ONLY place that talks to Claude: roles, context, governance gate, token log
  services/workflows   builds data, calls ai_service, stores reports, offline fallback
  services/analytics   read-only SQL analytics
  services/approvals   human approval before any external action
  integrations/m365    MockProvider | GraphProvider (same interface)
  automations/runner   five jobs, retry, history, APScheduler
  documents/exporter   Markdown -> PDF / DOCX
  security.py          PBKDF2 passwords, signed expiring tokens, RBAC, audit
SQLAlchemy -> SQLite (dev) / PostgreSQL (set DATABASE_URL)

mcp_server/ (official MCP SDK, stdio) -> core.py -> same services + same RBAC + same audit log
skills/     five SKILL.md folders
```

## Key design decisions
- **One AI gateway.** Every Claude call goes through `ai_service.run`. It refuses to send data unless a key exists **and** `AI_EXTERNAL_PROCESSING_APPROVED=true`.
- **Honest fallback.** With no key, workflows return deterministic templates stamped "OFFLINE TEMPLATE". Reports store `mode` (live/offline).
- **Approval before action.** Sending email or creating events creates an `approval_requests` row. Only the Director can approve; execution happens only after approval.
- **Same rules for every door.** The web app and the MCP server share permissions and the audit log. MCP defaults to the least-privileged role.
- **Provider interface** for Microsoft 365 so mock and live are swappable without touching business code.

## Known limits
- Conversation context is held in memory per process (use a database or cache in production).
- Tokens are signed with HMAC and expire after 8 hours; there is no refresh or revocation list.
- SQLite is for development; PostgreSQL is supported by SQLAlchemy but not exercised in the tests.
