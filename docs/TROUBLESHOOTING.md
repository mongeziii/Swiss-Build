# Troubleshooting

| Problem | Fix |
|---|---|
| Page loads but shows "Something went wrong" | The backend is not running or the token expired: start `uvicorn`, sign in again |
| Reports say "OFFLINE TEMPLATE" | No API key or governance approval. Set both in `.env`, restart |
| Live call fails | Check key, network and model name; see the note under the reply and `ai_usage` status `error` |
| Microsoft 365 shows MOCK | Credentials not set; see MICROSOFT_365_GUIDE.md |
| 403 Forbidden | Your role lacks that permission; the attempt is in the audit log |
| Schedule change not applied | Restart the backend |
| Frontend 404 at `/` | Run `npm run build` in `frontend/` |
| MCP server does not appear in Claude Desktop | Use absolute paths, restart Claude Desktop, check its MCP log |
| Reset demo data | Stop the server, delete `data/swissbuild.db`, start again |
