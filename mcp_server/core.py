"""MCP tool implementations as plain functions (unit-testable without an MCP client).
Every call: permission check -> validated input -> audit log -> safe execution -> structured result/error.
Read-only tools never modify records. The single write-type tool only creates an approval request."""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from datetime import datetime
from app.database import SessionLocal, Base, engine
from app import models  # noqa
from app.models import BusinessDocument, Supplier
from app.security import ROLE_PERMISSIONS, audit, can_view_classification
from app.services import analytics as an, workflows as wf, approvals as ap
from app.integrations.m365 import get_provider
from app.seed import seed

READ_ONLY = {"search_business_documents", "read_business_document", "get_supplier_information", "get_inventory_summary",
             "get_sales_summary", "get_calendar_events"}
WRITES = {"create_management_report": "reports", "create_meeting_event": "m365"}  # tool -> permission
READ_PERMS = {"search_business_documents": "documents", "read_business_document": "documents", "get_supplier_information": "business_data",
              "get_inventory_summary": "business_data", "get_sales_summary": "business_data", "get_calendar_events": "m365"}


class ToolError(Exception):
    pass


def _role() -> str:
    return os.environ.get("MCP_ROLE", "staff")  # least privilege by default


def guarded(tool: str):
    """Decorator: permission check, audit logging, error normalisation."""
    def deco(fn):
        def wrapper(*a, **kw):
            Base.metadata.create_all(engine)
            role, actor = _role(), f"mcp:{_role()}"
            perm = READ_PERMS.get(tool) or WRITES.get(tool)
            with SessionLocal() as db:
                seed(db)
                if perm not in ROLE_PERMISSIONS.get(role, set()):
                    audit(db, actor, f"mcp_{tool}", outcome="denied", detail=f"role {role} lacks {perm}")
                    raise ToolError(f"Permission denied: role '{role}' cannot use {tool}")
                try:
                    result = fn(db, role, actor, *a, **kw)
                    audit(db, actor, f"mcp_{tool}", detail=str(kw)[:300])
                    return result
                except ToolError:
                    raise
                except Exception as e:
                    audit(db, actor, f"mcp_{tool}", outcome="error", detail=f"{type(e).__name__}: {e}")
                    raise ToolError(f"{tool} failed: {type(e).__name__}") from e
        wrapper.__name__, wrapper.__doc__ = fn.__name__, fn.__doc__
        return wrapper
    return deco


@guarded("search_business_documents")
def search_business_documents(db, role, actor, query: str, limit: int = 5):
    if not 2 <= len(query) <= 200: raise ToolError("query must be 2-200 characters")
    q = f"%{query}%"
    rows = db.query(BusinessDocument).filter((BusinessDocument.title.ilike(q)) | (BusinessDocument.content.ilike(q))).limit(max(1, min(limit, 20))).all()
    return {"results": [{"id": d.id, "title": d.title, "department": d.department, "classification": d.classification}
                        for d in rows if can_view_classification(role, d.classification)]}


@guarded("read_business_document")
def read_business_document(db, role, actor, document_id: int):
    d = db.get(BusinessDocument, document_id)
    if not d: raise ToolError("Document not found")
    if not can_view_classification(role, d.classification): raise ToolError("Insufficient clearance for this document")
    return {"id": d.id, "title": d.title, "classification": d.classification, "content": d.content, "label": d.note}


@guarded("get_supplier_information")
def get_supplier_information(db, role, actor, supplier_name: str = ""):
    sid = None
    if supplier_name:
        s = db.query(Supplier).filter(Supplier.name.ilike(f"%{supplier_name}%")).first()
        if not s: raise ToolError("Supplier not found")
        sid = s.id
    return {"suppliers": an.supplier_performance(db, sid)}


@guarded("get_inventory_summary")
def get_inventory_summary(db, role, actor, low_stock_only: bool = False):
    inv = an.inventory_summary(db)
    return {"stock_value_zar": inv["stock_value_zar"], "items": inv["low_stock"] if low_stock_only else inv["items"], "data_label": inv["data_label"]}


@guarded("get_sales_summary")
def get_sales_summary(db, role, actor, period_days: int = 30):
    if not 1 <= period_days <= 365: raise ToolError("period_days must be 1-365")
    return an.sales_summary(db, period_days)


@guarded("get_calendar_events")
def get_calendar_events(db, role, actor, days: int = 7):
    if not 1 <= days <= 31: raise ToolError("days must be 1-31")
    p = get_provider(); return {"source": p.label, "events": p.list_events("director", days)}


@guarded("create_management_report")
def create_management_report(db, role, actor, period_days: int = 30):
    """Writes a generated report record (internal only; nothing leaves the company)."""
    if not 1 <= period_days <= 365: raise ToolError("period_days must be 1-365")
    r = wf.management_report(db, actor, period_days)
    return {"report_id": r["id"], "title": r["title"], "mode": r["mode"], "preview": r["body_markdown"][:600]}


@guarded("create_meeting_event")
def create_meeting_event(db, role, actor, subject: str, start_iso: str, end_iso: str):
    """Does NOT create the event. Queues an approval request; a human must approve it in the app."""
    if not 3 <= len(subject) <= 200: raise ToolError("subject must be 3-200 characters")
    try: s, e = datetime.fromisoformat(start_iso), datetime.fromisoformat(end_iso)
    except ValueError: raise ToolError("start_iso/end_iso must be ISO 8601")
    if e <= s: raise ToolError("end must be after start")
    a = ap.request_approval(db, "create_event", f"Create meeting: {subject}", {"user": "director", "subject": subject, "start": start_iso, "end": end_iso}, actor)
    return {"approval_request_id": a.id, "status": "pending", "message": "Awaiting human approval in the Swiss Build app. No event has been created."}
