import json
from ..clock import utcnow
from datetime import datetime, timedelta
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import func
from sqlalchemy.orm import Session
from ..config import get_settings, ROOT
from ..database import get_db
from ..models import *
from ..schemas import *
from ..security import (require, current_user, audit, verify_password, create_token, can_view_classification, ROLE_PERMISSIONS)
from ..services import analytics as an, ai_service, workflows as wf, approvals as ap
from ..services.projects import PROJECTS
from ..integrations.m365 import get_provider
from ..automations.runner import run_job
from ..documents import exporter

router = APIRouter(prefix="/api")


@router.get("/health")
def health():
    return {"status": "ok", "time": utcnow().isoformat()}


@router.post("/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.query(Employee).filter(Employee.email == body.email.lower()).one_or_none()
    if not u or not u.active or not verify_password(body.password, u.password_hash):
        audit(db, body.email[:120], "login_failed", outcome="denied")
        raise HTTPException(401, "Incorrect email or password")
    audit(db, u.email, "login")
    return {"token": create_token(u.id, u.role), "user": {"name": u.name, "email": u.email, "role": u.role, "title": u.title},
            "permissions": sorted(ROLE_PERMISSIONS[u.role])}


@router.get("/me")
def me(u: Employee = Depends(current_user)):
    return {"name": u.name, "email": u.email, "role": u.role, "permissions": sorted(ROLE_PERMISSIONS[u.role])}


# ---------- dashboard ----------
@router.get("/dashboard")
def dashboard(u=Depends(require("dashboard")), db: Session = Depends(get_db)):
    logs = db.query(AutomationLog).all()
    ok = sum(1 for l in logs if l.status == "success"); fail = sum(1 for l in logs if l.status == "failed")
    saved = sum(l.minutes_saved for l in logs)
    out = {"user": u.name, "ai": ai_service.governance_status(),
           "automation": {"success": ok, "failed": fail, "success_rate_pct": round(ok / (ok + fail) * 100, 1) if ok + fail else None,
                          "minutes_saved": round(saved), "disclaimer": "Estimated: fixed minutes per successful run (see docs), not measured."},
           "reports_generated": db.query(GeneratedReport).count(), "documents_processed": db.query(BusinessDocument).filter(BusinessDocument.summary != "").count(),
           "tasks": {"completed": db.query(ApprovalRequest).filter(ApprovalRequest.status.in_(["executed", "rejected"])).count(),
                     "pending": db.query(ApprovalRequest).filter_by(status="pending").count()},
           "data_label": SYNTHETIC}
    if "business_data" in ROLE_PERMISSIONS[u.role]:
        out["operations"] = an.operations_overview(db)
        prov = get_provider()
        out["calendar"] = {"source": prov.label, "mode": prov.mode, "events": prov.list_events("director", 7)}
    out["recent_activity"] = [{"at": a.at.isoformat(timespec="minutes"), "actor": a.actor, "action": a.action, "resource": a.resource}
                              for a in db.query(AuditLog).order_by(AuditLog.id.desc()).limit(8)] if "audit" in ROLE_PERMISSIONS[u.role] or u.role == "director" else []
    return out


QUICK = {"management_report": lambda db, u: wf.management_report(db, u.email), "supplier_analysis": lambda db, u: wf.supplier_analysis(db, u.email),
         "summarise_documents": lambda db, u: wf.summarise_documents(db, u.email, u.role), "operational_review": lambda db, u: wf.operational_review(db, u.email),
         "sales_analysis": lambda db, u: wf.sales_analysis(db, u.email), "executive_briefing": lambda db, u: wf.executive_briefing(db, u.email),
         "meeting_brief": lambda db, u: wf.meeting_brief(db, u.email, "Executive management meeting")}


@router.post("/actions/{name}")
def quick_action(name: str, u=Depends(require("reports")), db: Session = Depends(get_db)):
    if name not in QUICK:
        raise HTTPException(404, "Unknown action")
    audit(db, u.email, "quick_action", name)
    return QUICK[name](db, u)


@router.post("/actions/business_letter/draft")
def letter(body: LetterIn, u=Depends(require("reports")), db: Session = Depends(get_db)):
    audit(db, u.email, "draft_letter", body.audience)
    return wf.business_letter(db, u.email, body.audience, body.purpose, body.details)


@router.post("/actions/meeting_brief/custom")
def custom_brief(body: MeetingBriefIn, u=Depends(require("reports")), db: Session = Depends(get_db)):
    return wf.meeting_brief(db, u.email, body.topic, body.attendees)


# ---------- AI assistant ----------
@router.post("/ai/chat")
def chat(body: ChatIn, u=Depends(require("ai")), db: Session = Depends(get_db)):
    data = an.operations_overview(db) if body.role != "document_assistant" else None
    audit(db, u.email, "ai_chat", body.role)
    off = "[OFFLINE MODE] Claude is not enabled, so I cannot answer free-form questions. Quick actions still work using templates. Operations snapshot: " + (json.dumps(data["sales"]["current"]) if data else "n/a")
    res = ai_service.run(db, body.role, body.message, data, session_id=f"{u.id}-{body.session_id}", offline_fallback=off)
    return {"reply": res.text, "mode": res.mode, "role": res.role, "note": res.note, "tokens": {"input": res.input_tokens, "output": res.output_tokens}}


@router.get("/ai/status")
def ai_status(u=Depends(require("ai")), db: Session = Depends(get_db)):
    t = db.query(func.coalesce(func.sum(AIUsage.input_tokens), 0), func.coalesce(func.sum(AIUsage.output_tokens), 0), func.count(AIUsage.id)).one()
    return {**ai_service.governance_status(), "roles": list(ai_service.ROLES), "usage": {"input_tokens": t[0], "output_tokens": t[1], "calls": t[2]}}


# ---------- projects, skills, mcp, m365 ----------
@router.get("/projects")
def projects(u=Depends(require("projects"))):
    return {"note": "Application-managed project definitions. These are not native Claude Projects; see CLAUDE_PROJECTS_GUIDE.md.",
            "projects": [p for p in PROJECTS if u.role in p["roles"]]}


@router.get("/projects/{key}/knowledge")
def project_knowledge(key: str, u=Depends(require("projects")), db: Session = Depends(get_db)):
    p = next((x for x in PROJECTS if x["key"] == key), None)
    if not p or u.role not in p["roles"]:
        audit(db, u.email, "project_denied", key, "denied"); raise HTTPException(403, "No access to this project")
    docs = db.query(BusinessDocument).filter(BusinessDocument.department == p["department"]).all()
    return {"project": p["name"], "isolation": f"Only '{p['department']}' documents are included.",
            "documents": [{"id": d.id, "title": d.title, "classification": d.classification} for d in docs if can_view_classification(u.role, d.classification)]}


@router.get("/skills")
def skills(u=Depends(require("projects"))):
    out = []
    for d in sorted((ROOT / "skills").iterdir()):
        f = d / "SKILL.md"
        if f.exists():
            head = f.read_text().split("---")[1]
            desc = next((l.split(":", 1)[1].strip() for l in head.splitlines() if l.startswith("description:")), "")
            out.append({"name": d.name, "description": desc, "path": f"skills/{d.name}/SKILL.md"})
    return {"native_skills": out, "note": "Real SKILL.md folders. This app loads their text as prompts (application use). Upload the folders to Claude to use them as native Skills."}


@router.get("/mcp")
def mcp_info(u=Depends(require("mcp"))):
    from importlib import import_module
    try:
        tools = import_module("mcp_server.tools_meta").TOOL_META
    except Exception:
        tools = []
    return {"server": "mcp_server/server.py (official MCP SDK, stdio)", "tools": tools,
            "claude_desktop_config": {"mcpServers": {"swiss-build": {"command": "python", "args": [str(ROOT / "mcp_server" / "server.py")],
                                                                        "env": {"MCP_ROLE": "manager", "DATABASE_URL": "sqlite:///data/swissbuild.db"}}}}}


@router.get("/m365/status")
def m365_status(u=Depends(require("m365"))):
    p = get_provider()
    return {"mode": p.mode, "label": p.label, "configured": get_settings().m365_configured,
            "services": ["Outlook", "Calendar", "OneDrive", "SharePoint"],
            "enable": "Set MS_TENANT_ID, MS_CLIENT_ID, MS_CLIENT_SECRET in .env (see docs/MICROSOFT_365_GUIDE.md)"}


@router.get("/m365/emails")
def emails(u=Depends(require("m365")), db: Session = Depends(get_db)):
    audit(db, u.email, "m365_read_mail"); p = get_provider(); return {"label": p.label, "emails": p.list_emails("director")}


@router.get("/m365/calendar")
def calendar(u=Depends(require("m365")), db: Session = Depends(get_db)):
    audit(db, u.email, "m365_read_calendar"); p = get_provider(); return {"label": p.label, "events": p.list_events("director")}


@router.get("/m365/files")
def files(u=Depends(require("m365"))):
    p = get_provider(); return {"label": p.label, "onedrive": p.list_files("director"), "sharepoint": p.search_sharepoint("procurement")}


# ---------- approvals ----------
@router.post("/approvals")
def create_approval(body: ApprovalIn, u=Depends(require("m365")), db: Session = Depends(get_db)):
    a = ap.request_approval(db, body.action_type, body.summary, body.payload, u.email)
    return {"id": a.id, "status": a.status}


@router.get("/approvals")
def list_approvals(u=Depends(require("approvals")), db: Session = Depends(get_db)):
    return [{"id": a.id, "action_type": a.action_type, "summary": a.summary, "status": a.status, "requested_by": a.requested_by,
             "decided_by": a.decided_by, "created_at": a.created_at.isoformat(timespec="minutes")} for a in db.query(ApprovalRequest).order_by(ApprovalRequest.id.desc()).limit(50)]


@router.post("/approvals/{aid}/decision")
def decide(aid: int, body: DecisionIn, u=Depends(require("approvals")), db: Session = Depends(get_db)):
    try:
        a = ap.decide(db, aid, body.approve, u.email)
    except LookupError as e: raise HTTPException(404, str(e))
    except ValueError as e: raise HTTPException(409, str(e))
    return {"id": a.id, "status": a.status}


# ---------- automations ----------
@router.get("/automations")
def automations(u=Depends(require("automation")), db: Session = Depends(get_db)):
    jobs = [{"key": j.key, "name": j.name, "schedule_cron": j.schedule_cron, "enabled": j.enabled, "last_run_at": j.last_run_at.isoformat(timespec="minutes") if j.last_run_at else None,
             "last_status": j.last_status} for j in db.query(AutomationJob).all()]
    hist = [{"id": l.id, "job": l.job_key, "started": l.started_at.isoformat(timespec="seconds"), "status": l.status, "attempts": l.attempts, "mode": l.mode, "message": l.message}
            for l in db.query(AutomationLog).order_by(AutomationLog.id.desc()).limit(30)]
    return {"jobs": jobs, "history": hist}


@router.post("/automations/{key}/run")
def run_automation(key: str, u=Depends(require("automation")), db: Session = Depends(get_db)):
    try: e = run_job(db, key, u.email)
    except LookupError as ex: raise HTTPException(404, str(ex))
    return {"status": e.status, "attempts": e.attempts, "mode": e.mode, "message": e.message}


@router.patch("/automations/{key}")
def update_automation(key: str, body: JobUpdateIn, u=Depends(require("automation")), db: Session = Depends(get_db)):
    j = db.query(AutomationJob).filter_by(key=key).one_or_none()
    if not j: raise HTTPException(404, "Unknown automation")
    if body.schedule_cron is not None: j.schedule_cron = body.schedule_cron
    if body.enabled is not None: j.enabled = body.enabled
    db.commit(); audit(db, u.email, "automation_updated", key, detail=body.model_dump_json())
    return {"key": j.key, "schedule_cron": j.schedule_cron, "enabled": j.enabled, "note": "Schedule changes apply after the scheduler restarts."}


# ---------- documents & reports ----------
@router.get("/documents")
def documents(u=Depends(require("documents")), db: Session = Depends(get_db)):
    rows = [d for d in db.query(BusinessDocument).order_by(BusinessDocument.id.desc()).all() if can_view_classification(u.role, d.classification)]
    audit(db, u.email, "documents_list")
    return [{"id": d.id, "title": d.title, "type": d.doc_type, "department": d.department, "classification": d.classification, "summarised": bool(d.summary)} for d in rows]


@router.get("/documents/{did}")
def document(did: int, u=Depends(require("documents")), db: Session = Depends(get_db)):
    d = db.get(BusinessDocument, did)
    if not d: raise HTTPException(404, "Not found")
    if not can_view_classification(u.role, d.classification):
        audit(db, u.email, "document_denied", f"doc:{did}", "denied"); raise HTTPException(403, "Insufficient clearance for this document")
    audit(db, u.email, "document_read", f"doc:{did}")
    return {"id": d.id, "title": d.title, "classification": d.classification, "content": d.content, "summary": d.summary}


@router.post("/documents")
def add_document(body: DocUploadIn, u=Depends(require("documents")), db: Session = Depends(get_db)):
    d = BusinessDocument(title=body.title, department=body.department, classification=body.classification, content=body.content, doc_type="unclassified", note="USER UPLOADED")
    db.add(d); db.commit(); audit(db, u.email, "document_added", f"doc:{d.id}"); return {"id": d.id}


@router.post("/documents/{did}/analyse")
def analyse(did: int, u=Depends(require("reports")), db: Session = Depends(get_db)):
    d = db.get(BusinessDocument, did)
    if not d or not can_view_classification(u.role, d.classification): raise HTTPException(403, "Not available")
    audit(db, u.email, "document_analyse", f"doc:{did}")
    return wf.analyse_document(db, u.email, d)


@router.get("/reports")
def reports(u=Depends(require("reports")), db: Session = Depends(get_db)):
    return [{"id": r.id, "title": r.title, "type": r.report_type, "mode": r.mode, "created_at": r.created_at.isoformat(timespec="minutes"), "created_by": r.created_by}
            for r in db.query(GeneratedReport).order_by(GeneratedReport.id.desc()).limit(50)]


@router.get("/reports/{rid}")
def report(rid: int, u=Depends(require("reports")), db: Session = Depends(get_db)):
    r = db.get(GeneratedReport, rid)
    if not r: raise HTTPException(404, "Not found")
    return {"id": r.id, "title": r.title, "mode": r.mode, "body_markdown": r.body_markdown}


@router.get("/reports/{rid}/export/{fmt}")
def export(rid: int, fmt: str, u=Depends(require("reports")), db: Session = Depends(get_db)):
    r = db.get(GeneratedReport, rid)
    if not r: raise HTTPException(404, "Not found")
    if fmt not in ("pdf", "docx"): raise HTTPException(400, "Format must be pdf or docx")
    path = (exporter.to_pdf if fmt == "pdf" else exporter.to_docx)(r.title, r.body_markdown, r.mode)
    audit(db, u.email, "report_export", f"report:{rid}", detail=fmt)
    return FileResponse(path, filename=Path(path).name)


# ---------- audit & settings ----------
@router.get("/audit")
def audit_log(limit: int = 100, u=Depends(require("audit")), db: Session = Depends(get_db)):
    limit = max(1, min(limit, 500))
    return [{"id": a.id, "at": a.at.isoformat(timespec="seconds"), "actor": a.actor, "action": a.action, "resource": a.resource, "outcome": a.outcome, "detail": a.detail}
            for a in db.query(AuditLog).order_by(AuditLog.id.desc()).limit(limit)]


@router.get("/settings")
def settings(u=Depends(require("settings"))):
    s = get_settings()
    return {"environment": s.app_env, "ai": ai_service.governance_status(), "m365_configured": s.m365_configured,
            "data_retention_days": s.data_retention_days, "secrets": "Loaded from environment; never returned by the API."}


@router.post("/settings/retention/purge")
def purge(u=Depends(require("settings")), db: Session = Depends(get_db)):
    cutoff = utcnow() - timedelta(days=get_settings().data_retention_days)
    n1 = db.query(AuditLog).filter(AuditLog.at < cutoff).delete(); n2 = db.query(GeneratedReport).filter(GeneratedReport.created_at < cutoff).delete()
    db.commit(); audit(db, u.email, "retention_purge", detail=f"audit={n1} reports={n2}")
    return {"deleted_audit_logs": n1, "deleted_reports": n2, "cutoff": cutoff.isoformat()}
