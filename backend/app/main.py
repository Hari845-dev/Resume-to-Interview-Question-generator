from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import get_settings
from app.database import close_db, connect_db
from app.repositories.indexes import ensure_indexes
from app.routers import api, auth


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    try:
        await ensure_indexes()
    except Exception:
        pass
    yield
    await close_db()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="AI Interview Intelligence Platform",
        description="Resume-grounded, job-aware, cost-optimized interview preparation",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(auth.router)
    app.include_router(api.router)
    return app


app = create_app()
