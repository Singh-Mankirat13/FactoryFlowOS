from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.db.session import check_database_health

configure_logging(debug=settings.DEBUG)
logger = logging.getLogger("factoryflow.main")


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Log database and pgvector connectivity at startup."""
    status_info = check_database_health()
    logger.info(
        "FactoryFlow OS startup | env=%s | db=%s | pgvector=%s",
        settings.ENVIRONMENT,
        status_info["database"],
        status_info["pgvector"],
    )
    yield
    logger.info("FactoryFlow OS shutdown complete.")


def create_app() -> FastAPI:
    """Instantiate and configure the FastAPI application."""
    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="AI-Powered Operating System for Automobile Manufacturing Workshops",
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
        docs_url=f"{settings.API_V1_PREFIX}/docs",
        redoc_url=f"{settings.API_V1_PREFIX}/redoc",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(api_router, prefix=settings.API_V1_PREFIX)
    return application


app = create_app()
