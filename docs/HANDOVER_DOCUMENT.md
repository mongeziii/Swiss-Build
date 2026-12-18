# Handover

## What this is, in plain language
A working demonstration that shows how an AI assistant can prepare briefings and reports, review suppliers and stock, read documents and run routine jobs, while a person stays in control of anything that leaves the company.

## What works today
Everything marked Live in the README, with 35 automated tests passing (API, access control, approvals, automation retries, exports, MCP, Claude service with a stubbed API).

## What is not finished or not verified
- Live Claude output has not been run by the author here (no API key was available); the live path is tested with a stubbed client only.
- Microsoft Graph code is untested against a real tenant.
- The React interface compiles and its API calls were smoke-tested, but it has not been reviewed visually in a browser by the author in this environment, and has no automated UI tests.
- Security items under "Not yet done" in SECURITY_AND_POPIA.md.
- Notifications by email/Teams, token revocation, PostgreSQL testing.

## Before real company data is used
1. Information Officer and legal review (POPIA, cross-border transfer). 2. Written AI-provider approval, then set the governance flag. 3. Replace demo passwords and secret key. 4. Connect Microsoft 365 with restricted scope. 5. Add HTTPS, backups and monitoring.

## Where things are
Code: `backend/app`, `mcp_server`, `frontend/src`, `skills`, `scripts`. Guides: `docs/`. Settings: `.env`.
