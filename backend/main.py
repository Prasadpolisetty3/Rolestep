from fastapi import Depends, FastAPI, HTTPException
import uvicorn
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.connection import get_db_session
from app.auth.router import router as authentication_router


app = FastAPI(title=settings.app_name, debug=settings.debug)
app.include_router(authentication_router)


@app.get("/")
def read_root() -> dict[str, str]:
    """Return a simple welcome message for the API."""
    return {"message": "Welcome to the Rolestep API"}


@app.get("/health")
def read_health() -> dict[str, str]:
    """Report whether the API is running."""
    return {"status": "healthy", "application": settings.app_name}


@app.get("/health/database")
def read_database_health(
    session: Session = Depends(get_db_session),
) -> dict[str, str]:
    """Check database availability through the shared session dependency."""

    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        ) from error

    return {"status": "healthy", "database": "connected"}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        log_level=settings.log_level,
        reload=settings.debug,
    )
