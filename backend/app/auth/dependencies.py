"""FastAPI dependency providers for authentication use cases."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.auth.email import EmailSender, UnconfiguredEmailSender
from app.auth.repository import AuthenticationRepository
from app.db.connection import get_db_session


def get_auth_repository(
    session: Session = Depends(get_db_session),
) -> AuthenticationRepository:
    """Build a request-scoped repository from the existing SQLAlchemy session."""

    return AuthenticationRepository(session)


def get_email_sender() -> EmailSender:
    """Return no real provider until one is explicitly approved and configured."""

    return UnconfiguredEmailSender()
