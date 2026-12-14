import logging
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.app.core.config import settings
from backend.app.db.database import init_db, AsyncSessionLocal
from backend.app.api.routes import router
from backend.app.services.document_service import rebuild_bm25

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)
FRONTEND_DIR = Path(__file__).parent.parent.parent / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    await init_db()
    async with AsyncSessionLocal() as db:
        await rebuild_bm25(db)
    agent_ok = bool(
        settings.m365_direct_line_secret
        and settings.m365_direct_line_secret != "YOUR_DIRECT_LINE_SECRET_HERE"
    )
    logger.info(f"M365 Agent configured: {agent_ok}")
    yield
    logger.info("Shutdown")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Corporate HLD platform – M365 Copilot Agent + local hybrid registry",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/")
    async def serve_frontend():
        index = FRONTEND_DIR / "index.html"
        if index.exists():
            return FileResponse(index)
        return {"message": "API at /api"}

    @app.get("/{full_path:path}")
    async def spa(full_path: str):
        fp = FRONTEND_DIR / full_path
        if fp.exists() and fp.is_file():
            return FileResponse(fp)
        index = FRONTEND_DIR / "index.html"
        if index.exists():
            return FileResponse(index)
        return {"detail": "Not found"}