from app.database import SessionLocal
from app.automations import runner


def test_retries_then_succeeds(client, monkeypatch):
    calls = {"n": 0}
    def flaky(db):
        calls["n"] += 1
        if calls["n"] < 3: raise RuntimeError("transient")
        return "ok after retries"
    monkeypatch.setitem(runner.JOBS, "inventory_alerts", flaky)
    with SessionLocal() as db:
        e = runner.run_job(db, "inventory_alerts", backoff=0)
        assert e.status == "success" and e.attempts == 3 and calls["n"] == 3


def test_fails_after_max_retries_and_records_error(client, monkeypatch):
    monkeypatch.setitem(runner.JOBS, "weekly_report", lambda db: (_ for _ in ()).throw(ValueError("boom")))
    with SessionLocal() as db:
        e = runner.run_job(db, "weekly_report", backoff=0)
        assert e.status == "failed" and "ValueError: boom" in e.message and e.attempts == 3
        from app.models import AutomationJob
        assert db.query(AutomationJob).filter_by(key="weekly_report").one().last_status == "failed"
