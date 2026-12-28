from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from backend.app.config.settings import get_settings


settings = get_settings()


def create_database_engine() -> Engine:
    """Create and return the SQLAlchemy database engine."""

    if not settings.database_url:
        raise ValueError(
            "DATABASE_URL is not configured. "
            "Please check your .env file."
        )

    return create_engine(
        settings.database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        echo=settings.debug,
    )


engine = create_database_engine()
