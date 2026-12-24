from datetime import datetime, timezone

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.db.session import check_database_health

router = APIRouter(tags=["System Health"])


@router.get("/health", summary="Check API, PostgreSQL, and pgvector connectivity")
def health_check() -> JSONResponse:
    """Return service health and live PostgreSQL + pgvector readiness."""
    db_status = check_database_health()
    is_healthy = db_status["database"] == "connected" and db_status["pgvector"] is True
    payload = {
        "status": "ok" if is_healthy else "degraded",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "database": db_status["database"],
        "pgvector": db_status["pgvector"],
        "pgvector_version": db_status["pgvector_version"],
    }
    if "error" in db_status:
        payload["database_error"] = db_status["error"]

    code = status.HTTP_200_OK if is_healthy else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=code, content=payload)
