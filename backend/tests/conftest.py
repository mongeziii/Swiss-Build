import os, sys, tempfile
from pathlib import Path
_tmp = tempfile.mkdtemp()
os.environ.update({"APP_ENV": "test", "DATABASE_URL": f"sqlite:///{_tmp}/test.db", "ANTHROPIC_API_KEY": "", "AI_EXTERNAL_PROCESSING_APPROVED": "false",
                   "MS_TENANT_ID": "", "MS_CLIENT_ID": "", "MS_CLIENT_SECRET": "", "SECRET_KEY": "test-secret"})
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import pytest
from fastapi.testclient import TestClient
from app.config import get_settings
get_settings.cache_clear()
s = get_settings()
for d in (s.reports_dir, s.exports_dir, s.inbox_dir): pass
from app.main import app


@pytest.fixture(scope="session")
def client(tmp_path_factory):
    import app.config as c
    object.__setattr__(c.get_settings(), "exports_dir", str(tmp_path_factory.mktemp("exports")))
    object.__setattr__(c.get_settings(), "inbox_dir", str(tmp_path_factory.mktemp("inbox")))
    object.__setattr__(c.get_settings(), "reports_dir", str(tmp_path_factory.mktemp("reports")))
    with TestClient(app) as cl:
        yield cl


def login(client, who):
    r = client.post("/api/auth/login", json={"email": f"{who}@demo.swissbuild.example", "password": "ChangeMe!2026"})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


@pytest.fixture(scope="session")
def director(client): return login(client, "director")
@pytest.fixture(scope="session")
def manager(client): return login(client, "procurement")
@pytest.fixture(scope="session")
def staff(client): return login(client, "staff")
@pytest.fixture(scope="session")
def auditor(client): return login(client, "auditor")
