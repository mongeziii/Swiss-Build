# Configuration (environment variables in `.env`)

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Signs login tokens. Must be long and random in any real use |
| `DATABASE_URL` | `sqlite:///...` or a PostgreSQL URL |
| `ANTHROPIC_API_KEY` | Enables live Claude. Leave empty for offline templates |
| `ANTHROPIC_MODEL` | Model name. Check Anthropic's current model list before changing |
| `AI_EXTERNAL_PROCESSING_APPROVED` | Must be `true` before any business data is sent to Claude. Set it only after data governance sign-off |
| `MS_TENANT_ID`, `MS_CLIENT_ID`, `MS_CLIENT_SECRET` | Microsoft Entra ID app registration; blank = mock |
| `DATA_RETENTION_DAYS` | Age after which audit logs and reports can be purged |

Never commit `.env`. It is in `.gitignore`.
