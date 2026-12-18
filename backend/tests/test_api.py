import json
from app.security import hash_password, verify_password, create_token, decode_token
import pytest
from fastapi import HTTPException


def test_password_hashing_and_tokens():
    h = hash_password("secret"); assert verify_password("secret", h) and not verify_password("wrong", h)
    assert decode_token(create_token(1, "director"))["sub"] == 1
    with pytest.raises(HTTPException): decode_token(create_token(1, "director") + "x")


def test_login_rejects_bad_password(client):
    assert client.post("/api/auth/login", json={"email": "director@demo.swissbuild.example", "password": "nope"}).status_code == 401


def test_requires_auth(client):
    assert client.get("/api/dashboard").status_code == 401


def test_dashboard_director(client, director):
    d = client.get("/api/dashboard", headers=director).json()
    assert d["data_label"] == "SYNTHETIC DEMO DATA" and "operations" in d and d["calendar"]["mode"] == "mock"
    assert d["ai"]["live_enabled"] is False


def test_rbac_staff_cannot_see_business_data_or_audit(client, staff):
    d = client.get("/api/dashboard", headers=staff).json(); assert "operations" not in d
    assert client.get("/api/audit", headers=staff).status_code == 403
    assert client.post("/api/actions/management_report", headers=staff).status_code == 403


def test_auditor_reads_audit_but_not_documents(client, auditor):
    assert client.get("/api/audit", headers=auditor).status_code == 200
    assert client.get("/api/documents", headers=auditor).status_code == 403


def test_denied_access_is_audited(client, staff, director):
    client.get("/api/audit", headers=staff)
    log = client.get("/api/audit?limit=50", headers=director).json()
    assert any(a["action"] == "access_denied" and a["outcome"] == "denied" for a in log)


def test_confidential_document_permissions(client, manager, director):
    docs = client.get("/api/documents", headers=director).json()
    conf = next(d for d in docs if d["classification"] == "confidential")
    assert client.get(f"/api/documents/{conf['id']}", headers=director).status_code == 200
    assert client.get(f"/api/documents/{conf['id']}", headers=manager).status_code == 403
    assert all(d["classification"] != "confidential" for d in client.get("/api/documents", headers=manager).json())


def test_quick_actions_offline_labelled(client, manager):
    for name in ["management_report", "supplier_analysis", "sales_analysis", "operational_review", "executive_briefing", "meeting_brief", "summarise_documents"]:
        r = client.post(f"/api/actions/{name}", headers=manager); assert r.status_code == 200, name
        j = r.json(); assert j["mode"] == "offline" and "OFFLINE TEMPLATE" in j["body_markdown"]


def test_unknown_action_404(client, manager):
    assert client.post("/api/actions/nope", headers=manager).status_code == 404


def test_letter_validation(client, manager):
    assert client.post("/api/actions/business_letter/draft", headers=manager, json={"audience": "x", "purpose": "y"}).status_code == 422
    ok = client.post("/api/actions/business_letter/draft", headers=manager, json={"audience": "Supplier", "purpose": "Delivery follow-up"})
    assert ok.status_code == 200 and "Delivery follow-up" in ok.json()["body_markdown"]


def test_chat_offline_and_validation(client, manager):
    r = client.post("/api/ai/chat", headers=manager, json={"role": "business_analyst", "message": "How are sales?"}).json()
    assert r["mode"] == "offline" and "OFFLINE" in r["reply"]
    assert client.post("/api/ai/chat", headers=manager, json={"role": "hacker", "message": "x"}).status_code == 422
    assert client.post("/api/ai/chat", headers=manager, json={"message": ""}).status_code == 422


def test_project_isolation(client, manager, director):
    keys = {p["key"] for p in client.get("/api/projects", headers=manager).json()["projects"]}
    assert "hr" not in keys and "executive" not in keys
    assert client.get("/api/projects/hr/knowledge", headers=manager).status_code == 403
    k = client.get("/api/projects/warehouse/knowledge", headers=director).json()
    assert k["documents"] and all("Safety" in d["title"] for d in k["documents"])


def test_skills_listed(client, manager):
    names = {s["name"] for s in client.get("/api/skills", headers=manager).json()["native_skills"]}
    assert names == {"management-report-generator", "business-letter-writer", "supplier-performance-review", "meeting-brief-generator", "document-analysis"}


def test_approval_flow_nothing_sent_without_approval(client, manager, director):
    a = client.post("/api/approvals", headers=manager, json={"action_type": "send_email", "summary": "Email supplier", "payload": {"to": "a@b.example", "subject": "Hi", "body": "Body"}}).json()
    assert a["status"] == "pending"
    assert client.post(f"/api/approvals/{a['id']}/decision", headers=manager, json={"approve": True}).status_code == 403  # managers cannot approve
    r = client.post(f"/api/approvals/{a['id']}/decision", headers=director, json={"approve": True}).json()
    assert r["status"] == "executed"
    assert client.post(f"/api/approvals/{a['id']}/decision", headers=director, json={"approve": True}).status_code == 409


def test_rejected_approval_not_executed(client, manager, director):
    a = client.post("/api/approvals", headers=manager, json={"action_type": "create_event", "summary": "Mtg", "payload": {"subject": "x", "start": "2026-12-18T09:00", "end": "2026-12-18T10:00"}}).json()
    assert client.post(f"/api/approvals/{a['id']}/decision", headers=director, json={"approve": False}).json()["status"] == "rejected"


def test_automation_run_and_history(client, manager):
    r = client.post("/api/automations/inventory_alerts/run", headers=manager).json()
    assert r["status"] == "success" and "low-stock" in r["message"]
    assert client.post("/api/automations/bogus/run", headers=manager).status_code == 404
    hist = client.get("/api/automations", headers=manager).json()["history"]; assert hist[0]["job"] == "inventory_alerts"


def test_cron_validation(client, manager):
    assert client.patch("/api/automations/daily_briefing", headers=manager, json={"schedule_cron": "not cron"}).status_code == 422
    assert client.patch("/api/automations/daily_briefing", headers=manager, json={"schedule_cron": "30 6 * * 1-5"}).status_code == 200


def test_document_processing_automation(client, manager, tmp_path):
    from app.config import get_settings
    (__import__("pathlib").Path(get_settings().inbox_dir) / "demo_invoice.txt").write_text("Invoice 123 due 5 January 2027 amount ZAR 12 000")
    r = client.post("/api/automations/document_processing/run", headers=manager).json()
    assert "1 new document" in r["message"]
    assert "0 new document" in client.post("/api/automations/document_processing/run", headers=manager).json()["message"]


def test_exports_pdf_docx(client, manager):
    rid = client.post("/api/actions/management_report", headers=manager).json()["id"]
    pdf = client.get(f"/api/reports/{rid}/export/pdf", headers=manager); assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    docx = client.get(f"/api/reports/{rid}/export/docx", headers=manager); assert docx.status_code == 200 and docx.content[:2] == b"PK"
    assert client.get(f"/api/reports/{rid}/export/exe", headers=manager).status_code == 400


def test_m365_labelled_mock(client, manager):
    s = client.get("/api/m365/status", headers=manager).json(); assert s["mode"] == "mock" and not s["configured"]
    assert "MOCK" in client.get("/api/m365/emails", headers=manager).json()["label"]


def test_settings_director_only_and_no_secrets(client, manager, director):
    assert client.get("/api/settings", headers=manager).status_code == 403
    assert "sk-" not in json.dumps(client.get("/api/settings", headers=director).json())


def test_governance_gate_blocks_live_without_approval(monkeypatch):
    from app.services import ai_service
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "sk-test"); monkeypatch.setattr(get_settings(), "ai_external_processing_approved", False)
    assert ai_service.governance_status()["live_enabled"] is False
