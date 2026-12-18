# Microsoft 365

**Current state: mock data.** Every Microsoft 365 panel shows "MOCK DATA - Microsoft 365 not connected". `GraphProvider` (integrations/m365.py) is implemented with OAuth 2.0 client credentials against Microsoft Entra ID and the Graph REST API, but **has not been tested against a real tenant**.

## Enabling the real connection (IT administrator)
1. Entra admin centre > App registrations > New registration (single tenant).
2. Create a client secret; copy tenant ID, client ID and secret into `.env` (`MS_TENANT_ID`, `MS_CLIENT_ID`, `MS_CLIENT_SECRET`).
3. API permissions (Microsoft Graph, **Application**): start with `Mail.Read`, `Calendars.Read`, `Files.Read.All`, `Sites.Read.All`. Add `Mail.Send` and `Calendars.ReadWrite` only when the approval workflow is signed off. Grant admin consent.
4. **Restrict scope.** Application permissions reach every mailbox by default; use an Exchange Application Access Policy (or RSC) to limit the app to the Director's mailbox.
5. Restart the backend; the Connection panel should show "Connected to Microsoft Graph".

For per-user sign-in (delegated permissions, authorization-code flow) the provider interface stays the same; only token acquisition changes.

## Safety
Sending mail and creating events only happen through the approval queue; the Director must approve. Mailbox reads are audited.
