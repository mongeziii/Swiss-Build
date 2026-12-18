"""Microsoft 365 integration layer (Outlook, Calendar, OneDrive, SharePoint).

* MockProvider  - clearly labelled synthetic data. Used when Entra ID credentials are absent.
* GraphProvider - real Microsoft Graph client (OAuth 2.0 client-credentials via Entra ID, httpx).
                  Implemented against the public Graph REST API but NOT verified against a live tenant
                  in this repository: it needs an app registration (see docs/MICROSOFT_365_GUIDE.md).
Credentials are only ever read from environment variables.
"""
from ..clock import utcnow
from datetime import datetime, timedelta
import httpx
from ..config import get_settings

LABEL_MOCK = "MOCK DATA - Microsoft 365 not connected"


class MockProvider:
    mode = "mock"
    label = LABEL_MOCK

    def list_emails(self, user: str, top: int = 10) -> list[dict]:
        return [
            {"id": "mock-1", "from": "orders@steel.demo.example", "subject": "Delay notice: PO DEMO-PO-0009", "received": _ago(2),
             "preview": "We regret that the rebar shipment will be delayed by 6 days due to a mill outage.", "important": True},
            {"id": "mock-2", "from": "finance@demo.swissbuild.example", "subject": "Credit control: letters of demand", "received": _ago(5),
             "preview": "Three accounts over 90 days need your sign-off before 20 January.", "important": True},
            {"id": "mock-3", "from": "newsletter@trade.demo.example", "subject": "Hardware trade weekly", "received": _ago(20),
             "preview": "Cement price outlook for 2027.", "important": False},
        ][:top]

    def list_events(self, user: str, days: int = 7) -> list[dict]:
        base = datetime.now().replace(minute=0, second=0, microsecond=0)
        return [
            {"id": "mock-e1", "subject": "Procurement review: steel supply", "start": (base + timedelta(hours=2)).isoformat(), "end": (base + timedelta(hours=3)).isoformat(), "location": "Boardroom"},
            {"id": "mock-e2", "subject": "Warehouse safety follow-up", "start": (base + timedelta(days=1, hours=1)).isoformat(), "end": (base + timedelta(days=1, hours=2)).isoformat(), "location": "Warehouse office"},
            {"id": "mock-e3", "subject": "Monthly management meeting", "start": (base + timedelta(days=3, hours=1)).isoformat(), "end": (base + timedelta(days=3, hours=3)).isoformat(), "location": "Boardroom"},
        ]

    def create_event(self, user: str, subject: str, start: str, end: str) -> dict:
        return {"simulated": True, "id": "mock-created", "subject": subject, "start": start, "end": end, "note": LABEL_MOCK}

    def send_email(self, user: str, to: str, subject: str, body: str) -> dict:
        return {"simulated": True, "to": to, "subject": subject, "note": LABEL_MOCK + " - no email was sent"}

    def list_files(self, user: str) -> list[dict]:
        return [{"name": "Demo Board Pack Dec.docx", "size": 48213, "modified": _ago(3)}, {"name": "Demo Stock Count.xlsx", "size": 22110, "modified": _ago(6)}]

    def search_sharepoint(self, query: str) -> list[dict]:
        return [{"site": "Procurement", "name": f"Demo document matching '{query}'.docx", "url": "https://demo.sharepoint.example/mock"}]


class GraphProvider:
    mode = "live"
    label = "Microsoft Graph (live)"
    BASE = "https://graph.microsoft.com/v1.0"

    def __init__(self):
        s = get_settings()
        self._tenant, self._id, self._secret = s.ms_tenant_id, s.ms_client_id, s.ms_client_secret
        self._token, self._exp = None, datetime.min

    def _auth(self) -> dict:
        if not self._token or utcnow() >= self._exp:
            r = httpx.post(f"https://login.microsoftonline.com/{self._tenant}/oauth2/v2.0/token", data={
                "client_id": self._id, "client_secret": self._secret, "grant_type": "client_credentials",
                "scope": "https://graph.microsoft.com/.default"}, timeout=20)
            r.raise_for_status()
            j = r.json()
            self._token, self._exp = j["access_token"], utcnow() + timedelta(seconds=j["expires_in"] - 60)
        return {"Authorization": f"Bearer {self._token}"}

    def _get(self, path: str, **params) -> dict:
        r = httpx.get(self.BASE + path, headers=self._auth(), params=params, timeout=30)
        r.raise_for_status()
        return r.json()

    def list_emails(self, user: str, top: int = 10) -> list[dict]:
        j = self._get(f"/users/{user}/messages", **{"$top": top, "$select": "id,subject,from,receivedDateTime,bodyPreview,importance",
                                                    "$orderby": "receivedDateTime desc"})
        return [{"id": m["id"], "from": m["from"]["emailAddress"]["address"], "subject": m["subject"], "received": m["receivedDateTime"],
                 "preview": m["bodyPreview"], "important": m.get("importance") == "high"} for m in j["value"]]

    def list_events(self, user: str, days: int = 7) -> list[dict]:
        now = utcnow()
        j = self._get(f"/users/{user}/calendarView", startDateTime=now.isoformat() + "Z", endDateTime=(now + timedelta(days=days)).isoformat() + "Z")
        return [{"id": e["id"], "subject": e["subject"], "start": e["start"]["dateTime"], "end": e["end"]["dateTime"],
                 "location": e.get("location", {}).get("displayName", "")} for e in j["value"]]

    def create_event(self, user: str, subject: str, start: str, end: str) -> dict:
        r = httpx.post(f"{self.BASE}/users/{user}/events", headers=self._auth(), timeout=30, json={
            "subject": subject, "start": {"dateTime": start, "timeZone": "South Africa Standard Time"},
            "end": {"dateTime": end, "timeZone": "South Africa Standard Time"}})
        r.raise_for_status()
        return {"simulated": False, "id": r.json()["id"], "subject": subject}

    def send_email(self, user: str, to: str, subject: str, body: str) -> dict:
        r = httpx.post(f"{self.BASE}/users/{user}/sendMail", headers=self._auth(), timeout=30, json={"message": {
            "subject": subject, "body": {"contentType": "Text", "content": body}, "toRecipients": [{"emailAddress": {"address": to}}]}})
        r.raise_for_status()
        return {"simulated": False, "to": to, "subject": subject}

    def list_files(self, user: str) -> list[dict]:
        j = self._get(f"/users/{user}/drive/root/children", **{"$top": 25})
        return [{"name": f["name"], "size": f.get("size", 0), "modified": f["lastModifiedDateTime"]} for f in j["value"]]

    def search_sharepoint(self, query: str) -> list[dict]:
        j = self._get("/sites", search=query)
        return [{"site": s.get("displayName", ""), "name": s.get("name", ""), "url": s.get("webUrl", "")} for s in j["value"]]


def _ago(days: int) -> str:
    return (datetime.now() - timedelta(days=days)).isoformat(timespec="minutes")


def get_provider():
    return GraphProvider() if get_settings().m365_configured else MockProvider()
