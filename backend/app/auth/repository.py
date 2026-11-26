"""SQLAlchemy persistence operations for the authentication foundation."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth.models import AuthVerificationChallenge, UserAccount


class DuplicateAccountError(Exception):
    """A unique constraint prevented a duplicate account."""


class AuthenticationStorageError(Exception):
    """A database operation failed; the original details stay server-side."""


class AuthenticationRepository:
    """Database adapter with explicit commit/rollback boundaries."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def find_account(self, normalized_email: str) -> UserAccount | None:
        try:
            statement = select(UserAccount).where(
                UserAccount.email_normalized == normalized_email
            )
            return self.session.scalar(statement)
        except SQLAlchemyError as error:
            raise AuthenticationStorageError from error

    def save_pending_account(
        self,
        normalized_email: str,
        password_hash: str,
        verifier_hash: bytes,
        expires_at: datetime,
        now: datetime,
    ) -> UUID:
        account = UserAccount(
            email_normalized=normalized_email,
            password_hash=password_hash,
            account_status="pending",
            created_at=now,
            updated_at=now,
        )
        challenge = AuthVerificationChallenge(
            user_id=account.user_id,
            purpose="email_verification",
            token_hash=verifier_hash,
            created_at=now,
            expires_at=expires_at,
            attempt_count=0,
        )
        try:
            self.session.add(account)
            self.session.flush()
            challenge.user_id = account.user_id
            self.session.add(challenge)
            return account.user_id
        except IntegrityError as error:
            self.session.rollback()
            raise DuplicateAccountError from error
        except SQLAlchemyError as error:
            self.session.rollback()
            raise AuthenticationStorageError from error

    def commit_registration(self) -> None:
        try:
            self.session.commit()
        except SQLAlchemyError as error:
            self.session.rollback()
            raise AuthenticationStorageError from error

    def consume_verification(
        self, verifier_hash: bytes, now: datetime
    ) -> bool:
        try:
            statement = select(AuthVerificationChallenge).where(
                AuthVerificationChallenge.token_hash == verifier_hash,
                AuthVerificationChallenge.purpose == "email_verification",
            )
            challenge = self.session.scalar(statement)
            if challenge is None:
                self.session.rollback()
                return False

            consume = (
                update(AuthVerificationChallenge)
                .where(
                    AuthVerificationChallenge.challenge_id == challenge.challenge_id,
                    AuthVerificationChallenge.consumed_at.is_(None),
                    AuthVerificationChallenge.expires_at > now,
                )
                .values(consumed_at=now)
            )
            result = self.session.execute(consume)
            if result.rowcount != 1:
                self.session.rollback()
                return False

            activate = (
                update(UserAccount)
                .where(
                    UserAccount.user_id == challenge.user_id,
                    UserAccount.account_status == "pending",
                    UserAccount.email_verified_at.is_(None),
                )
                .values(
                    account_status="active",
                    email_verified_at=now,
                    updated_at=now,
                )
            )
            if self.session.execute(activate).rowcount != 1:
                self.session.rollback()
                return False
            self.session.commit()
            return True
        except SQLAlchemyError as error:
            self.session.rollback()
            raise AuthenticationStorageError from error

    def rollback(self) -> None:
        self.session.rollback()
