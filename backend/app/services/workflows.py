"""Business workflows. Each builds data from the database, then asks Claude (live) or falls back
to a deterministic, clearly labelled template (offline). Results are stored as generated reports."""
from datetime import date, datetime
from sqlalchemy.orm import Session
from ..models import GeneratedReport, BusinessDocument, PurchaseOrder
from . import analytics as an, ai_service
from ..integrations.m365 import get_provider

OFFLINE_BANNER = "> **OFFLINE TEMPLATE** - generated without Claude (API key not configured or governance approval not given). Figures come from synthetic demo data.\n\n"
zar = lambda v: "R " + f"{v:,.2f}".replace(",", " ").replace(".", ",")


def _store(db: Session, rtype: str, title: str, res: ai_service.AIResult, user: str) -> dict:
    body = res.text if res.mode == "live" else (OFFLINE_BANNER + res.text if not res.text.startswith(">") else res.text)
    r = GeneratedReport(report_type=rtype, title=title, body_markdown=body, mode=res.mode, created_by=user)
    db.add(r); db.commit()
    return {"id": r.id, "title": title, "report_type": rtype, "body_markdown": body, "mode": res.mode, "note": res.note,
            "tokens": {"input": res.input_tokens, "output": res.output_tokens}}


def _tbl(rows, cols):
    head = "| " + " | ".join(h for h, _ in cols) + " |\n|" + "---|" * len(cols) + "\n"
    return head + "\n".join("| " + " | ".join(str(f(r)) for _, f in cols) + " |" for r in rows) + "\n"


def management_report(db: Session, user: str, period_days: int = 30) -> dict:
    s = an.sales_summary(db, period_days); inv = an.inventory_summary(db); sup = an.supplier_performance(db)
    data = {"sales": s, "low_stock": inv["low_stock"], "suppliers": sup}
    c, p = s["current"], s["previous"]
    off = (f"# Management Report - last {period_days} days\n\n## Executive summary\nRevenue was {zar(c['revenue_zar'])} "
           f"({s['revenue_change_pct']}% vs previous period) at a gross margin of {c['margin_pct']}%. "
           f"{len(inv['low_stock'])} products are at or below reorder level and {sum(1 for x in sup if x['risk']=='high')} suppliers are rated high risk.\n\n"
           "## Performance indicators\n" + _tbl([("Revenue", zar(c['revenue_zar']), zar(p['revenue_zar'])), ("Gross profit", zar(c['gross_profit_zar']), zar(p['gross_profit_zar'])),
            ("Transactions", c['transactions'], p['transactions'])], [("Indicator", lambda r: r[0]), ("Current", lambda r: r[1]), ("Previous", lambda r: r[2])]) +
           "\n## Key findings\n" + "\n".join(f"{i+1}. {x['product']} generated {zar(x['revenue_zar'])}" for i, x in enumerate(s['top_products'][:3])) +
           "\n\n## Risks\n" + "\n".join(f"- Stock: {i['product']} has {i['days_cover']} days cover" for i in inv['low_stock'][:4]) +
           "\n\n## Recommendations\n- Place replenishment orders for low-stock items.\n- Review high-risk suppliers.\n\n## Action items\n| Action | Owner | Due |\n|---|---|---|\n| Approve replenishment | Procurement Manager | This week |\n")
    res = ai_service.run(db, "reporting_specialist", f"Write a management report for the last {period_days} days.", data, skill="management-report-generator", offline_fallback=off, max_tokens=2000)
    return _store(db, "management_report", f"Management Report ({date.today():%d %b %Y})", res, user)


def supplier_analysis(db: Session, user: str, supplier_id: int | None = None) -> dict:
    sup = an.supplier_performance(db, supplier_id)
    off = "# Supplier Performance Review\n\n" + _tbl(sup, [("Supplier", lambda r: r["name"]), ("On-time %", lambda r: r["on_time_delivery_pct"]),
        ("Fill rate %", lambda r: r["fill_rate_pct"]), ("Avg days late", lambda r: r["avg_days_late"]), ("Quality", lambda r: r["quality_rating"]),
        ("Spend", lambda r: zar(r["spend_zar"])), ("Risk", lambda r: r["risk"].upper())]) + "\n## Recommended actions\n" + "\n".join(
        f"- **{x['name']}**: " + ("escalate; overdue/partial orders " + ", ".join(x["overdue_or_partial_orders"]) if x["risk"] == "high" else "monitor") for x in sup)
    res = ai_service.run(db, "supplier_analyst", "Review supplier performance.", {"suppliers": sup}, skill="supplier-performance-review", offline_fallback=off)
    return _store(db, "supplier_evaluation", "Supplier Evaluation Report", res, user)


def sales_analysis(db: Session, user: str) -> dict:
    s = an.sales_summary(db, 30)
    off = (f"# Sales Performance\n\nRevenue {zar(s['current']['revenue_zar'])} versus {zar(s['previous']['revenue_zar'])} previously ({s['revenue_change_pct']}%).\n\n"
           "## Top products\n" + _tbl(s["top_products"], [("Product", lambda r: r["product"]), ("Revenue", lambda r: zar(r["revenue_zar"]))]) +
           "\n## By region\n" + _tbl(s["by_region"], [("Region", lambda r: r["region"]), ("Revenue", lambda r: zar(r["revenue_zar"]))]))
    return _store(db, "sales_analysis", "Sales Performance Analysis", ai_service.run(db, "business_analyst", "Analyse sales performance and trends.", s, offline_fallback=off), user)


def operational_review(db: Session, user: str) -> dict:
    o = an.operations_overview(db)
    off = (f"# Operational Review\n\n- Revenue (30d): {zar(o['sales']['current']['revenue_zar'])}\n- Stock value: {zar(o['stock_value_zar'])}\n"
           f"- Low-stock products: {o['inventory_low_stock_count']}\n- Open/partial purchase orders: {o['open_purchase_orders']}\n"
           f"- High-risk suppliers: {', '.join(o['high_risk_suppliers']) or 'none'}\n")
    return _store(db, "operational_review", "Operational Performance Review", ai_service.run(db, "business_analyst", "Review overall operational performance.", o, offline_fallback=off), user)


def executive_briefing(db: Session, user: str, mailbox: str = "director") -> dict:
    prov = get_provider()
    events, mails = prov.list_events(mailbox, 3), [m for m in prov.list_emails(mailbox, 10) if m["important"]]
    o = an.operations_overview(db)
    pending = db.query(PurchaseOrder).filter(PurchaseOrder.status.in_(["open", "partial"])).count()
    data = {"calendar": events, "important_emails": mails, "operations": o, "calendar_source": prov.label}
    off = (f"# Executive Briefing - {date.today():%A %d %B %Y}\n\n*Calendar/email source: {prov.label}*\n\n## Today and coming days\n" +
           "\n".join(f"- {e['start'][:16].replace('T',' ')} {e['subject']} ({e['location']})" for e in events) +
           "\n\n## Needs attention\n" + "\n".join(f"- Email from {m['from']}: {m['subject']}" for m in mails) +
           f"\n- {o['inventory_low_stock_count']} low-stock products; {pending} open/partial purchase orders\n- High-risk suppliers: {', '.join(o['high_risk_suppliers']) or 'none'}\n"
           f"\n## Numbers\nRevenue last 30 days {zar(o['sales']['current']['revenue_zar'])} ({o['sales']['revenue_change_pct']}% vs prior period).\n")
    return _store(db, "executive_briefing", f"Executive Briefing {date.today():%d %b}", ai_service.run(db, "executive_assistant", "Prepare my morning executive briefing.", data, offline_fallback=off), user)


def meeting_brief(db: Session, user: str, topic: str, attendees: str = "") -> dict:
    data = {"topic": topic, "attendees": attendees, "operations": an.operations_overview(db)}
    off = f"# Meeting Brief: {topic}\n\n## Objectives\nAgree actions on: {topic}\n\n## Background\nHigh-risk suppliers: {', '.join(data['operations']['high_risk_suppliers']) or 'none'}. Low-stock items: {data['operations']['inventory_low_stock_count']}.\n\n## Previous action items\nNone supplied.\n\n## Discussion points\n1. Current performance\n2. Risks\n3. Decisions needed\n"
    return _store(db, "meeting_brief", f"Meeting Brief: {topic}", ai_service.run(db, "executive_assistant", f"Prepare a meeting brief on: {topic}", data, skill="meeting-brief-generator", offline_fallback=off), user)


def business_letter(db: Session, user: str, audience: str, purpose: str, details: str = "") -> dict:
    off = (f"**Subject: {purpose}**\n\nDear Sir/Madam,\n\nWe write regarding: {purpose}.\n\n{details}\n\nPlease confirm by return before the date agreed.\n\n"
           "Kind regards,\n[Name]\n[Title]\nSwiss Build (Pty) Ltd\n\n*Draft only: review before sending. Sending requires approval.*")
    return _store(db, "business_letter", f"Letter to {audience}: {purpose}"[:150], ai_service.run(db, "executive_assistant", f"Draft a letter to {audience}. Purpose: {purpose}. Details: {details}", skill="business-letter-writer", offline_fallback=off), user)


def analyse_document(db: Session, user: str, doc: BusinessDocument) -> dict:
    import re
    dates = re.findall(r"\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December) \d{4}", doc.content)
    amounts = re.findall(r"ZAR [\d ]+|\d+(?:\.\d+)?%", doc.content)
    off = f"# Document Analysis: {doc.title}\n\n- Type: {doc.doc_type}\n- Classification: {doc.classification}\n- Dates found: {', '.join(dates) or 'None'}\n- Figures found: {', '.join(a.strip() for a in amounts) or 'None'}\n\n*Regex extraction only; Claude adds obligations and risks.*"
    res = ai_service.run(db, "document_assistant", f"Analyse this document titled '{doc.title}'.", {"document_text": doc.content}, skill="document-analysis", offline_fallback=off)
    doc.summary = res.text[:2000]; db.commit()
    return _store(db, "document_analysis", f"Analysis: {doc.title}", res, user)


def summarise_documents(db: Session, user: str, role: str) -> dict:
    from ..security import can_view_classification
    docs = [d for d in db.query(BusinessDocument).all() if can_view_classification(role, d.classification)]
    off = "# Document Summaries\n\n" + "\n".join(f"- **{d.title}** ({d.doc_type}, {d.classification}): {d.content[:140]}..." for d in docs)
    res = ai_service.run(db, "document_assistant", "Summarise each document in two sentences.", {"documents": [{"title": d.title, "text": d.content} for d in docs]}, offline_fallback=off)
    return _store(db, "document_summary", "Business Document Summaries", res, user)
