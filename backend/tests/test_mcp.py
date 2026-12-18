import pytest
from mcp_server import core


def test_staff_denied_business_tools(client, monkeypatch):
    monkeypatch.setenv("MCP_ROLE", "staff")
    with pytest.raises(core.ToolError, match="Permission denied"): core.get_sales_summary(period_days=30)


def test_manager_read_tools(client, monkeypatch):
    monkeypatch.setenv("MCP_ROLE", "manager")
    assert core.get_sales_summary(period_days=30)["current"]["revenue_zar"] > 0
    assert core.get_inventory_summary(low_stock_only=True)["items"]
    assert core.get_supplier_information(supplier_name="Steel")["suppliers"][0]["category"] == "Steel"
    assert core.get_calendar_events(days=3)["source"].startswith("MOCK")


def test_input_validation(client, monkeypatch):
    monkeypatch.setenv("MCP_ROLE", "manager")
    with pytest.raises(core.ToolError): core.get_sales_summary(period_days=0)
    with pytest.raises(core.ToolError): core.search_business_documents(query="a")
    with pytest.raises(core.ToolError): core.get_supplier_information(supplier_name="zzz-none")


def test_document_clearance(client, monkeypatch):
    monkeypatch.setenv("MCP_ROLE", "manager")
    ids = {r["classification"]: r["id"] for r in core.search_business_documents(query="Demo")["results"]}
    assert "confidential" not in ids
    monkeypatch.setenv("MCP_ROLE", "director")
    conf = [r for r in core.search_business_documents(query="Demo")["results"] if r["classification"] == "confidential"][0]
    assert core.read_business_document(document_id=conf["id"])["content"]


def test_write_tool_only_queues_approval(client, monkeypatch):
    monkeypatch.setenv("MCP_ROLE", "manager")
    r = core.create_meeting_event(subject="Steel review", start_iso="2026-12-18T09:00:00", end_iso="2026-12-18T10:00:00")
    assert r["status"] == "pending" and "No event has been created" in r["message"]
    with pytest.raises(core.ToolError): core.create_meeting_event(subject="Bad", start_iso="2026-12-18T10:00:00", end_iso="2026-12-18T09:00:00")
    with pytest.raises(core.ToolError): core.create_meeting_event(subject="Bad", start_iso="notadate", end_iso="x")


def test_mcp_calls_are_audited(client, monkeypatch, director):
    monkeypatch.setenv("MCP_ROLE", "staff")
    with pytest.raises(core.ToolError): core.get_inventory_summary()
    log = client.get("/api/audit?limit=100", headers=director).json()
    assert any(a["action"] == "mcp_get_inventory_summary" and a["outcome"] == "denied" for a in log)


@pytest.mark.asyncio
async def test_sdk_registers_tools_with_readonly_hints():
    import sys; from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "mcp_server"))
    import server
    tools = {t.name: t for t in await server.mcp.list_tools()}
    assert len(tools) == 8 and tools["get_sales_summary"].annotations.read_only_hint is True
    assert tools["create_meeting_event"].annotations.read_only_hint is False
