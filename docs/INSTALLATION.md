# Installation

Requirements: Python 3.11+, Node 20+, Git.

1. `python -m venv .venv` then activate it.
2. `pip install -r backend/requirements.txt`
3. `cp .env.example .env` and set `SECRET_KEY` to a long random value.
4. `cd frontend && npm install && npm run build`
5. `cd backend && uvicorn app.main:app --port 8000` and open http://localhost:8000
6. Development mode: run `npm run dev` in `frontend/` (port 5173, proxies `/api` to 8000).

The database is created and filled with synthetic data on first start (`data/swissbuild.db`). Delete the file to reset.

Tests: `cd backend && python -m pytest -q`
