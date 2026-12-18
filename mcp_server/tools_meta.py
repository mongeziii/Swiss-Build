TOOL_META = [
    {"name": "search_business_documents", "type": "read-only", "permission": "documents", "description": "Search document titles and text the caller is cleared to see."},
    {"name": "read_business_document", "type": "read-only", "permission": "documents", "description": "Read one document by id (classification enforced)."},
    {"name": "get_supplier_information", "type": "read-only", "permission": "business_data", "description": "Supplier delivery, fill-rate and risk scorecards."},
    {"name": "get_inventory_summary", "type": "read-only", "permission": "business_data", "description": "Stock levels, cover days and low-stock items."},
    {"name": "get_sales_summary", "type": "read-only", "permission": "business_data", "description": "Sales for a period versus the previous period."},
    {"name": "get_calendar_events", "type": "read-only", "permission": "m365", "description": "Upcoming calendar events (mock until Microsoft 365 is connected)."},
    {"name": "create_management_report", "type": "writes internal record", "permission": "reports", "description": "Generate and store a management report."},
    {"name": "create_meeting_event", "type": "approval required", "permission": "m365", "description": "Queue a meeting for human approval; never creates it directly."},
]
