"""Apply the guarded SQL Server authentication foundation script."""

from pathlib import Path

from sqlalchemy import text

from app.core.config import settings
from app.db.connection import engine


MIGRATION_FILE = Path(__file__).parent / "versions" / "0001_auth_foundation.sql"


def apply_migration() -> None:
    """Apply only after DB_NAME points to a dedicated Rolestep database."""

    if settings.db_name.casefold() == "master":
        raise RuntimeError(
            "Refusing to apply authentication tables to SQL Server master. "
            "Set DB_NAME to a dedicated Rolestep database first."
        )

    migration_sql = MIGRATION_FILE.read_text(encoding="utf-8")
    with engine.begin() as connection:
        database_name = connection.execute(text("SELECT DB_NAME()")).scalar_one()
        if database_name.casefold() != settings.db_name.casefold():
            raise RuntimeError("Connected database does not match configured DB_NAME.")
        connection.exec_driver_sql(migration_sql)


if __name__ == "__main__":
    apply_migration()
    print("Authentication foundation migration applied.")
