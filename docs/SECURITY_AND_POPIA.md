# Security and POPIA considerations

*Not legal advice. Have the company's Information Officer and a legal adviser review before real use.*

## Controls implemented
- Role-based access (director, manager, staff, auditor); least privilege; denials are audited.
- PBKDF2-SHA256 password hashing; signed, expiring tokens; secrets only from environment.
- Document classification (public/internal/confidential) enforced in the API, projects and MCP.
- Audit log of logins, reads, exports, approvals, automation runs and MCP calls.
- Approval workflow for external actions. Input validation on all endpoints (Pydantic).
- Retention setting with an audited purge. Governance gate before data goes to Claude.

## POPIA mapping (summary)
| Condition | How the design helps |
|---|---|
| Accountability | Named roles, audit log, approvals |
| Processing limitation / minimality | Only needed data is sent to Claude; HR project instructions avoid personal details |
| Purpose specification, further processing | Department-scoped projects and instructions |
| Information quality | Claude is told to use only supplied data; offline mode never guesses |
| Openness | This document, labelled data sources |
| Security safeguards | Controls above |
| Cross-border transfer (s72) | Sending data to an overseas AI provider may be a transfer: confirm lawful basis and the provider's terms before enabling live mode |
| Data subject participation | Retention/purge supports deletion requests |

## Not yet done
HTTPS termination, account lockout, token revocation, multi-factor authentication, database encryption at rest, a data-processing agreement with the AI provider, and a penetration test.
