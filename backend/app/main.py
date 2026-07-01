import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.routers import router

STATIC_DIR = Path(__file__).parent / "static"

logging.basicConfig(level=logging.INFO)


def _init_db() -> None:
    import app.db_models  # noqa: F401 — side-effect: register ORM models
    Base.metadata.create_all(bind=engine)
    from app.services.db_seed import seed
    with SessionLocal() as db:
        seed(db)


app = FastAPI(
    title="AI 펀드추천 어시스턴트",
    description="변액보험 상담사 보조 시스템",
    version="1.0.0",
)
logging.info(
    "SMTP settings loaded: host=%s user=%s tls=%s ssl=%s",
    settings.smtp_host,
    settings.smtp_username,
    settings.smtp_use_tls,
    settings.smtp_use_ssl,
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_init_db()

app.include_router(router)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def root():
    index = STATIC_DIR / "index.html"
    if index.exists():
        return FileResponse(index)
    return {"app": "AI Fund Rcmd Assistant", "docs": "/docs", "ui": "/static/index.html"}
