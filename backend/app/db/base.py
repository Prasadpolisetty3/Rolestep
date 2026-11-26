"""Shared SQLAlchemy model base."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for SQL Server ORM models."""
