# MCP integration

`mcp_server/server.py` uses the official MCP Python SDK (stdio transport). Eight tools:

| Tool | Type | Permission |
|---|---|---|
| search_business_documents, read_business_document | read-only | documents |
| get_supplier_information, get_inventory_summary, get_sales_summary | read-only | business_data |
| get_calendar_events | read-only (mock until M365) | m365 |
| create_management_report | writes an internal report record | reports |
| create_meeting_event | **approval required**: only queues a request | m365 |

Every call is permission-checked, input-validated, audited (including denials) and errors are returned as clean tool errors. Read-only tools carry `readOnlyHint`.

## Role
The connection's role comes from `MCP_ROLE` (default `staff`, the least privileged). Use `manager` for a procurement-style demo or `director` for full access.

## Claude Desktop
Add to `claude_desktop_config.json` (the Integrations page shows this with your real path), then restart Claude Desktop:
```json
{"mcpServers": {"swiss-build": {"command": "/path/to/.venv/bin/python",
  "args": ["/path/to/swiss-build-ai/mcp_server/server.py"],
  "env": {"MCP_ROLE": "manager", "DATABASE_URL": "sqlite:////path/to/swiss-build-ai/data/swissbuild.db"}}}}
```
Note: Claude Desktop launches the server with its own working directory, so use absolute paths. Data returned by tools is sent to Claude, so the same governance rules apply.

## Verified
A real MCP client session over stdio (list tools, call a tool, rejected invalid input, queue an approval) was run during development. Connection from Claude Desktop itself has not been tested in this repository.
