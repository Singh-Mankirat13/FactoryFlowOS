from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    echo=False,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    class_=Session,
)


def get_db() -> Generator[Session, None, None]:
    """Yield a scoped SQLAlchemy session and guarantee clean teardown."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_health() -> dict:
    """Run a live connectivity check and confirm pgvector extension presence."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            vector_ext = conn.execute(
                text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
            ).scalar_one_or_none()
        return {
            "database": "connected",
            "pgvector": vector_ext is not None,
            "pgvector_version": vector_ext,
        }
    except Exception as exc:
        return {
            "database": "disconnected",
            "pgvector": False,
            "pgvector_version": None,
            "error": str(exc),
        }
