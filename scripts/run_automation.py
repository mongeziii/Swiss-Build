#!/usr/bin/env python
"""Run one automation from the command line (for Windows Task Scheduler, cron or a demo).

  python scripts/run_automation.py daily_briefing
  python scripts/run_automation.py --list
Exit code 0 = success, 1 = failed after retries, 2 = unknown automation.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.database import Base, engine, SessionLocal
from app import models  # noqa: F401
from app.seed import seed
from app.automations.runner import JOBS, run_job

def main(argv):
    if not argv or argv[0] in ("-h", "--help", "--list"):
        print("Automations:", ", ".join(JOBS)); return 0
    if argv[0] not in JOBS:
        print(f"Unknown automation '{argv[0]}'. Available: {', '.join(JOBS)}"); return 2
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
        e = run_job(db, argv[0], actor="cli")
        print(f"[{e.status.upper()}] {argv[0]} attempts={e.attempts} mode={e.mode}: {e.message}")
        return 0 if e.status == "success" else 1

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
