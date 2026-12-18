"""Scheduled automations A-E with logging, retry with backoff, execution history and status reporting."""
import logging, time
from ..clock import utcnow
from datetime import datetime
from pathlib import Path
from sqlalchemy.orm import Session
from ..config import get_settings
from ..models import AutomationJob, AutomationLog, BusinessDocument, PurchaseOrder
from ..security import audit
from ..services import workflows as wf, analytics as an

log = logging.getLogger("swissbuild.automation")
SYSTEM = "automation@system"
MINUTES_SAVED = {"daily_briefing": 25, "weekly_report": 90, "supplier_monitor": 30, "document_processing": 10, "inventory_alerts": 20}


def daily_briefing(db: Session) -> str:
    r = wf.executive_briefing(db, SYSTEM); return f"Briefing saved as report #{r['id']} ({r['mode']})"


def weekly_report(db: Session) -> str:
    r = wf.management_report(db, SYSTEM, 7); return f"Weekly report saved as report #{r['id']} ({r['mode']})"


def supplier_monitor(db: Session) -> str:
    sup = an.supplier_performance(db)
    flagged = [s for s in sup if s["risk"] != "low"]
    incomplete = db.query(PurchaseOrder).filter(PurchaseOrder.status == "partial").count()
    r = wf.supplier_analysis(db, SYSTEM)
    return f"{len(flagged)} suppliers flagged, {incomplete} incomplete orders, report #{r['id']}"


def inventory_alerts(db: Session) -> str:
    inv = an.inventory_summary(db)
    lines = [f"{i['sku']}: {i['on_hand']} on hand (reorder {i['reorder_level']}), order {i['suggested_order_qty']} from {i['supplier']}" for i in inv["low_stock"]]
    out = Path(get_settings().reports_dir) / f"inventory_alerts_{datetime.now():%Y%m%d_%H%M}.txt"
    out.write_text("INVENTORY ALERTS (synthetic demo data)\n" + "\n".join(lines))
    return f"{len(lines)} low-stock items; recommendations written to {out.name}"


def document_processing(db: Session) -> str:
    inbox, done = Path(get_settings().inbox_dir), 0
    known = {d.source_path for d in db.query(BusinessDocument).all()}
    for f in sorted(inbox.glob("*.txt")) + sorted(inbox.glob("*.md")):
        if str(f) in known:
            continue
        text = f.read_text(errors="ignore")[:20000]
        low = text.lower()
        dtype = "contract" if "agreement" in low else "invoice" if "invoice" in low else "report" if "report" in low else "other"
        d = BusinessDocument(title=f.stem, doc_type=dtype, department="Executive Office", classification="internal", content=text, source_path=str(f))
        db.add(d); db.commit()
        wf.analyse_document(db, SYSTEM, d); done += 1
    return f"{done} new document(s) processed from {inbox.name}/"


JOBS = {"daily_briefing": daily_briefing, "weekly_report": weekly_report, "supplier_monitor": supplier_monitor,
        "document_processing": document_processing, "inventory_alerts": inventory_alerts}


def run_job(db: Session, key: str, actor: str = SYSTEM, backoff: float = 0.5) -> AutomationLog:
    job = db.query(AutomationJob).filter_by(key=key).one_or_none()
    if not job or key not in JOBS:
        raise LookupError(f"Unknown automation '{key}'")
    entry = AutomationLog(job_key=key, status="running"); db.add(entry); db.commit()
    last_err, attempt = "", 0
    for attempt in range(1, job.max_retries + 2):
        try:
            msg = JOBS[key](db)
            entry.status, entry.message = "success", msg
            from ..services.ai_service import governance_status
            entry.mode = "live" if governance_status()["live_enabled"] else "offline"
            entry.minutes_saved = MINUTES_SAVED.get(key, 0)
            break
        except Exception as e:
            db.rollback(); last_err = f"{type(e).__name__}: {e}"
            log.warning("job %s attempt %s failed: %s", key, attempt, last_err)
            if attempt <= job.max_retries:
                time.sleep(backoff * attempt)
    else:
        entry.status, entry.message = "failed", last_err
    entry.attempts = attempt  # set after the loop: a rollback inside it would discard uncommitted changes
    entry.finished_at = utcnow()
    job.last_run_at, job.last_status = entry.finished_at, entry.status
    db.commit()
    audit(db, actor, "automation_run", key, "ok" if entry.status == "success" else "error", entry.message)
    return entry


def start_scheduler():
    """Start APScheduler using each job's cron expression (editable in the Automation Centre)."""
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger
    from ..database import SessionLocal
    sch = BackgroundScheduler(timezone="Africa/Johannesburg")
    with SessionLocal() as db:
        for j in db.query(AutomationJob).filter_by(enabled=True).all():
            def _go(k=j.key):
                with SessionLocal() as s: run_job(s, k)
            sch.add_job(_go, CronTrigger.from_crontab(j.schedule_cron, timezone="Africa/Johannesburg"), id=j.key, replace_existing=True)
    sch.start(); return sch
