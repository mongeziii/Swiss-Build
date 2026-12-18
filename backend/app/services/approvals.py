"""Human-in-the-loop approvals. No email is sent and no event is created without an approved request."""
import json
from ..clock import utcnow
from datetime import datetime
from sqlalchemy.orm import Session
from ..models import ApprovalRequest
from ..integrations.m365 import get_provider
from ..security import audit

ACTIONS = {"send_email", "create_event", "update_record"}


def request_approval(db: Session, action_type: str, summary: str, payload: dict, requested_by: str) -> ApprovalRequest:
    if action_type not in ACTIONS:
        raise ValueError(f"Unsupported action type: {action_type}")
    a = ApprovalRequest(action_type=action_type, summary=summary[:300], payload=json.dumps(payload), requested_by=requested_by)
    db.add(a); db.commit()
    audit(db, requested_by, "approval_requested", f"approval:{a.id}", detail=summary)
    return a


def decide(db: Session, approval_id: int, approve: bool, decided_by: str) -> ApprovalRequest:
    a = db.get(ApprovalRequest, approval_id)
    if not a:
        raise LookupError("Approval request not found")
    if a.status != "pending":
        raise ValueError(f"Request already {a.status}")
    a.decided_by, a.decided_at = decided_by, utcnow()
    a.status = "approved" if approve else "rejected"
    db.commit()
    audit(db, decided_by, f"approval_{a.status}", f"approval:{a.id}", detail=a.summary)
    if approve:
        execute(db, a, decided_by)
    return a


def execute(db: Session, a: ApprovalRequest, actor: str) -> dict:
    if a.status != "approved":
        raise PermissionError("Only approved requests can be executed")
    p, prov = json.loads(a.payload), get_provider()
    if a.action_type == "send_email":
        result = prov.send_email(p.get("user", "director"), p["to"], p["subject"], p["body"])
    elif a.action_type == "create_event":
        result = prov.create_event(p.get("user", "director"), p["subject"], p["start"], p["end"])
    else:
        result = {"simulated": True, "note": "update_record is recorded only in this demo"}
    a.status = "executed"; db.commit()
    audit(db, actor, "approval_executed", f"approval:{a.id}", detail=json.dumps(result)[:500])
    return result
