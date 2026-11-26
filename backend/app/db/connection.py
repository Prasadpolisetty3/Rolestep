"""SQLAlchemy engine and session helpers for Microsoft SQL Server."""

from collections.abc import Generator

from sqlalchemy import URL, create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings


connection_options = {
    "driver": settings.db_driver,
    "TrustServerCertificate": (
        "yes" if settings.db_trust_server_certificate else "no"
    ),
}

if settings.db_trusted_connection:
    connection_options["Trusted_Connection"] = "yes"

database_url = URL.create(
    "mssql+pyodbc",
    host=settings.db_server,
    database=settings.db_name,
    query=connection_options,
)

engine: Engine = create_engine(
    database_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    pool_timeout=30,
    pool_recycle=1800,
    echo=settings.debug,
)

SessionFactory = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def get_db_session() -> Generator[Session, None, None]:
    """Yield a database session and always close it after a request."""

    session = SessionFactory()
    try:
        yield session
    finally:
        session.close()
