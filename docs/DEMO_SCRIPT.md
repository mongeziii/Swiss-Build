# 10 minute demonstration

Before: `npm run build`, start the backend, sign in as the Director. Say upfront: *all data is synthetic; I will point out what is live, simulated or awaiting credentials.*

1. **Dashboard (1 min).** KPIs, revenue by region, calendar badge reads "Mock data" (awaiting credentials).
2. **Executive briefing (1 min).** Quick action > Executive briefing. Note the badge: Written by Claude if a key is set, otherwise Offline template.
3. **Supplier analysis (1.5 min).** Supplier performance. Point out high-risk suppliers and the PO numbers.
4. **Supplier evaluation report (1 min).** Reports page > export PDF and Word.
5. **Supplier email (1 min).** Draft supplier letter; then Microsoft 365 > Request approval to reply; show it waiting in the Approval queue, approve it, explain it is simulated.
6. **MCP tool call (1.5 min).** MCP page shows the tools and Claude Desktop config. Then, in Claude Desktop (if connected), ask for the low-stock items so it calls `get_inventory_summary`. Show `create_meeting_event` only queues approval.
7. **Automation (1 min).** Automation Centre > Run now "Inventory alerts"; show history; or `python scripts/run_automation.py supplier_monitor`.
8. **Audit log (0.5 min).** Show the approval, MCP and access-denied entries. Sign in as `staff@` to show denied access.
9. **Microsoft 365 explanation (0.5 min).** MICROSOFT_365_GUIDE.md: app registration, least-privilege permissions, mailbox restriction.
10. **Documentation (0.5 min).** docs/ folder and HANDOVER_DOCUMENT.md.

Be ready for: "Is this really Claude?" (answer with the badge and `ai_usage` counts), "Is the Graph code tested?" (no, mock only), "Are Projects native?" (no, documented separately).
