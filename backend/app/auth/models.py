"""SQL Server models used by the authentication foundation."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Unicode,
    UniqueConstraint,
    Uuid,
    VARBINARY,
    text,
)
from sqlalchemy.dialects.mssql import DATETIME2, ROWVERSION
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserAccount(Base):
    """One Rolestep account; credentials are represented only by a hash."""

    __tablename__ = "user_accounts"
    __table_args__ = (
        UniqueConstraint("email_normalized", name="uq_user_accounts_email_normalized"),
        CheckConstraint(
            "account_status IN ('pending', 'active', 'suspended', 'closed')",
            name="ck_user_accounts_status",
        ),
        CheckConstraint(
            "account_status <> 'active' OR email_verified_at IS NOT NULL",
            name="ck_user_accounts_active_requires_verification",
        ),
        {"schema": "dbo"},
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, server_default=text("NEWID()")
    )
    email_normalized: Mapped[str] = mapped_column(Unicode(320), nullable=False)
    password_hash: Mapped[str | None] = mapped_column(Unicode(255), nullable=True)
    account_status: Mapped[str] = mapped_column(
        Unicode(20), nullable=False, server_default=text("'pending'")
    )
    email_verified_at: Mapped[datetime | None] = mapped_column(
        DATETIME2(precision=3), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DATETIME2(precision=3), nullable=False, server_default=text("SYSUTCDATETIME()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DATETIME2(precision=3), nullable=False, server_default=text("SYSUTCDATETIME()")
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DATETIME2(precision=3))
    closed_at: Mapped[datetime | None] = mapped_column(DATETIME2(precision=3))
    row_version: Mapped[bytes] = mapped_column(ROWVERSION, nullable=False)


class AuthVerificationChallenge(Base):
    """Single-use, expiring verifier for email verification."""

    __tablename__ = "auth_verification_challenges"
    __table_args__ = (
        CheckConstraint(
            "purpose = 'email_verification'", name="ck_auth_challenge_purpose"
        ),
        CheckConstraint("attempt_count >= 0", name="ck_auth_challenge_attempt_count"),
        UniqueConstraint("token_hash", name="uq_auth_challenges_token_hash"),
        Index(
            "ix_auth_challenges_user_purpose_expiry",
            "user_id",
            "purpose",
            "expires_at",
        ),
        {"schema": "dbo"},
    )

    challenge_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, server_default=text("NEWID()")
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("dbo.user_accounts.user_id", ondelete="NO ACTION"),
        nullable=False,
    )
    purpose: Mapped[str] = mapped_column(
        Unicode(40), nullable=False, server_default=text("'email_verification'")
    )
    token_hash: Mapped[bytes] = mapped_column(VARBINARY(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DATETIME2(precision=3), nullable=False, server_default=text("SYSUTCDATETIME()")
    )
    expires_at: Mapped[datetime] = mapped_column(DATETIME2(precision=3), nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DATETIME2(precision=3))
    attempt_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
