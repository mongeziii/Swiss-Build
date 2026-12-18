# Claude Projects

**Native Claude Projects** are created in claude.ai (Team or Enterprise plans suit shared work). Each has its own instructions, uploaded knowledge and chats. **This app's Projects page is different:** it is the app's own department model (`services/projects.py`) used to keep departments' information separate inside the app.

## Suggested native set-up (one Project per department)
Executive Office, Finance and Administration, Procurement and Suppliers, Warehouse Operations, Human Resources, Sales and Customer Management.

For each: paste the instructions from the app's Projects page, upload only that department's documents, and share the Project only with that department's staff.

## Why separation matters
Instructions plus knowledge are scoped to the Project, so HR policy questions do not draw on supplier contracts. The app mirrors this: `GET /api/projects/{key}/knowledge` returns only that department's documents, filtered again by the user's clearance. A procurement manager cannot open the HR project (tested).
