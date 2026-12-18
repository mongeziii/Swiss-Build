"""Live-path logic tested against a stubbed Anthropic client (no network, no real key)."""
from types import SimpleNamespace
import app.services.ai_service as ai
from app.config import get_settings
from app.database import SessionLocal
from app.models import AIUsage


def _enable(monkeypatch):
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "sk-test"); monkeypatch.setattr(get_settings(), "ai_external_processing_approved", True)


class FakeClient:
    calls = []
    def __init__(self, **kw): self.messages = self
    def create(self, **kw):
        FakeClient.calls.append(kw)
        return SimpleNamespace(content=[SimpleNamespace(type="text", text="STUB ANSWER")], usage=SimpleNamespace(input_tokens=11, output_tokens=7), model=kw["model"])


def test_live_path_logs_usage_and_keeps_context(monkeypatch, client):
    _enable(monkeypatch); import anthropic; monkeypatch.setattr(anthropic, "Anthropic", FakeClient)
    with SessionLocal() as db:
        r1 = ai.run(db, "business_analyst", "first", {"x": 1}, session_id="t1", skill="supplier-performance-review")
        r2 = ai.run(db, "business_analyst", "second", session_id="t1")
        assert r1.mode == "live" and r1.text == "STUB ANSWER" and r1.input_tokens == 11
        assert "Workflow instructions" in FakeClient.calls[0]["system"]          # SKILL.md loaded as app prompt
        assert len(FakeClient.calls[1]["messages"]) == 3                           # history carried
        assert db.query(AIUsage).filter_by(status="ok").count() >= 2


def test_api_error_falls_back_offline_and_is_logged(monkeypatch, client):
    _enable(monkeypatch); import anthropic
    class Boom(FakeClient):
        def create(self, **kw): raise RuntimeError("down")
    monkeypatch.setattr(anthropic, "Anthropic", Boom)
    with SessionLocal() as db:
        r = ai.run(db, "executive_assistant", "hi", offline_fallback="FALLBACK")
        assert r.mode == "offline" and r.text == "FALLBACK" and "failed" in r.note
        assert db.query(AIUsage).filter_by(status="error").count() >= 1


def test_unknown_role_rejected(client):
    import pytest
    with SessionLocal() as db, pytest.raises(ValueError): ai.run(db, "nope", "x")
