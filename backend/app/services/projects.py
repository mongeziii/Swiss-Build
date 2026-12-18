"""APPLICATION-managed project definitions that mirror how a Claude Projects set-up would be organised.
These are NOT native Claude Projects (those live in claude.ai and are configured per docs/CLAUDE_PROJECTS_GUIDE.md).
The app uses them to scope knowledge by department so unrelated information is never mixed into a prompt."""
PROJECTS = [
    {"key": "executive", "name": "Executive Office", "department": "Executive Office", "roles": ["director"],
     "objective": "Support the Director with briefings, correspondence and decisions.",
     "instructions": "You support the Director of Swiss Build. Prioritise decisions, risks and deadlines. Keep answers to one page.",
     "prompts": ["Prepare my executive briefing", "Draft a reply to the supplier delay notice"]},
    {"key": "finance", "name": "Finance and Administration", "department": "Finance and Administration", "roles": ["director", "manager"],
     "objective": "Credit control, cash flow and administration.",
     "instructions": "You assist Finance. Never speculate about customer solvency. Quote figures exactly. Amounts in ZAR.",
     "prompts": ["Summarise the credit control position", "Draft a letter of demand template"]},
    {"key": "procurement", "name": "Procurement and Suppliers", "department": "Procurement and Suppliers", "roles": ["director", "manager"],
     "objective": "Supplier performance, purchase orders and replenishment.",
     "instructions": "You assist Procurement. Judge suppliers only on delivery, fill rate, price and quality data supplied.",
     "prompts": ["Review supplier performance", "Which orders are overdue?"]},
    {"key": "warehouse", "name": "Warehouse Operations", "department": "Warehouse Operations", "roles": ["director", "manager"],
     "objective": "Stock levels, safety and warehouse efficiency.",
     "instructions": "You assist Warehouse Operations. Safety items outrank efficiency items.",
     "prompts": ["Which products are low on stock?", "Summarise the safety inspection"]},
    {"key": "hr", "name": "Human Resources", "department": "Human Resources", "roles": ["director"],
     "objective": "Policies, leave and staff administration.",
     "instructions": "You assist HR. Handle personal information minimally (POPIA). Never include employee personal details unless asked.",
     "prompts": ["Explain the leave policy", "Draft a staff notice for year-end shutdown"]},
    {"key": "sales", "name": "Sales and Customer Management", "department": "Sales and Customer Management", "roles": ["director", "manager"],
     "objective": "Sales performance and customer relationships.",
     "instructions": "You assist Sales. Compare periods like for like. Separate trend from one-off spikes.",
     "prompts": ["Analyse sales performance", "Which region is growing?"]},
]
