"""Use cases for pending registration and one-time email verification."""

from datetime import datetime, timedelta, timezone
import unicodedata

from app.auth.email import EmailDeliveryError, EmailSender
from app.auth.repository import (
    AuthenticationRepository,
    AuthenticationStorageError,
    DuplicateAccountError,
)
from app.auth.security import (
    PasswordPolicyError,
    generate_verification_token,
    hash_password,
    token_verifier,
)
from app.core.config import settings


class InvalidEmailError(ValueError):
    """Email cannot be normalized into a safe account identifier."""


def normalize_email(email: str) -> str:
    """Trim outer whitespace, normalize Unicode and canonicalize local/domain case."""

    value = unicodedata.normalize("NFC", email.strip())
    if len(value) > 320 or value.count("@") != 1 or any(ch.isspace() for ch in value):
        raise InvalidEmailError
    local, domain = value.rsplit("@", 1)
    if not local or not domain or len(local.encode("utf-8")) > 64:
        raise InvalidEmailError
    try:
        normalized_local = local.casefold()
        normalized_domain = domain.encode("idna").decode("ascii").lower()
    except (UnicodeError, ValueError):
        raise InvalidEmailError from None
    normalized = f"{normalized_local}@{normalized_domain}"
    if (
        len(normalized) > 320
        or normalized_domain.startswith(".")
        or normalized_domain.endswith(".")
    ):
        raise InvalidEmailError
    if (
        "." not in normalized_domain
        or normalized_local.startswith(".")
        or normalized_local.endswith(".")
    ):
        raise InvalidEmailError
    if ".." in normalized_local or ".." in normalized_domain:
        raise InvalidEmailError
    allowed_local_punctuation = set(".!#$%&'*+/=?^_`{|}~-")
    for character in normalized_local:
        category = unicodedata.category(character)
        if not (
            character.isascii() and (character.isalnum() or character in allowed_local_punctuation)
        ) and category[0] not in {"L", "M", "N"}:
            raise InvalidEmailError
    labels = normalized_domain.split(".")
    if any(
        not label
        or len(label) > 63
        or label.startswith("-")
        or label.endswith("-")
        or any(not (char.isascii() and (char.isalnum() or char == "-")) for char in label)
        for label in labels
    ):
        raise InvalidEmailError
    return normalized


def utc_now_naive() -> datetime:
    """Create UTC time for the schema's documented SQL Server datetime2 values."""

    return datetime.now(timezone.utc).replace(tzinfo=None)


class RegistrationService:
    def __init__(
        self,
        repository: AuthenticationRepository,
        email_sender: EmailSender,
    ) -> None:
        self.repository = repository
        self.email_sender = email_sender

    def register(self, email: str, password: str) -> None:
        normalized_email = normalize_email(email)
        password_hash = hash_password(password)
        if not self.email_sender.is_available:
            raise EmailDeliveryError

        # Check first for the common duplicate path. The unique constraint remains
        # authoritative for concurrent registrations.
        if self.repository.find_account(normalized_email) is not None:
            return

        token = generate_verification_token()
        now = utc_now_naive()
        expires_at = now + timedelta(
            hours=settings.auth_email_verification_token_hours
        )
        try:
            self.repository.save_pending_account(
                normalized_email,
                password_hash,
                token_verifier(token),
                expires_at,
                now,
            )
        except DuplicateAccountError:
            # Do not reveal which address already exists.
            return
        except AuthenticationStorageError:
            raise

        try:
            self.email_sender.send_verification(normalized_email, token, expires_at)
            self.repository.commit_registration()
        except EmailDeliveryError:
            self.repository.rollback()
            raise
        except AuthenticationStorageError:
            self.repository.rollback()
            raise

    def verify(self, token: str) -> bool:
        if not token or len(token) > 256:
            return False
        return self.repository.consume_verification(
            token_verifier(token), utc_now_naive()
        )
