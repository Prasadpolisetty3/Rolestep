"""Password and one-time token primitives for the first auth sprint."""

import hashlib
import secrets
import unicodedata

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import settings


class PasswordPolicyError(ValueError):
    """Raised when a password does not meet the server-side policy."""


password_hasher = PasswordHasher(
    time_cost=settings.auth_argon2_time_cost,
    memory_cost=settings.auth_argon2_memory_cost_kib,
    parallelism=settings.auth_argon2_parallelism,
)


def validate_password(password: str) -> None:
    """Enforce the minimum passphrase policy without trimming user input."""

    if len(password) < settings.auth_password_min_length:
        raise PasswordPolicyError(
            f"Password must contain at least {settings.auth_password_min_length} characters."
        )
    if len(password) > settings.auth_password_max_length:
        raise PasswordPolicyError(
            f"Password must contain no more than {settings.auth_password_max_length} characters."
        )
    if any(unicodedata.category(character) == "Cs" for character in password):
        raise PasswordPolicyError("Password contains unsupported characters.")


def hash_password(password: str) -> str:
    """Return an Argon2id PHC hash; the input is never persisted or logged."""

    validate_password(password)
    return password_hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Verify a password, returning false for mismatch or malformed hashes."""

    try:
        return password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def generate_verification_token() -> str:
    """Generate a high-entropy URL-safe token for delivery to the user."""

    return secrets.token_urlsafe(32)


def token_verifier(token: str) -> bytes:
    """Hash a random token for storage; never store the original token."""

    return hashlib.sha256(token.encode("utf-8")).digest()
