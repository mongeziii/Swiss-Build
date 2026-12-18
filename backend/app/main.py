import logging
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from .config import get_settings, ROOT
from .database import Base, engine, SessionLocal
from . import models  # noqa: F401
from .seed import seed
from .api.routes import router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Path(get_settings().reports_dir).mkdir(parents=True, exist_ok=True)
    Path(get_settings().exports_dir).mkdir(parents=True, exist_ok=True)
    Path(get_settings().inbox_dir).mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    sch = None
    if get_settings().app_env != "test":
        from .automations.runner import start_scheduler
        sch = start_scheduler()
    yield
    if sch: sch.shutdown(wait=False)


app = FastAPI(title="Swiss Build AI Business Assistant", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["GET", "POST", "PATCH"], allow_headers=["Authorization", "Content-Type"])
app.include_router(router)
dist = ROOT / "frontend" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True), name="ui")
