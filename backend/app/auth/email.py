"""Provider-neutral email boundary; this sprint does not send real email."""

from datetime import datetime
from typing import Protocol


class EmailDeliveryError(RuntimeError):
    """Raised when no delivery provider is configured or delivery fails."""


class EmailSender(Protocol):
    """Small boundary the future email provider and test fake must implement."""

    is_available: bool

    def send_verification(self, email: str, token: str, expires_at: datetime) -> None:
        """Deliver a verification link without logging its token."""


class UnconfiguredEmailSender:
    """Safe default that refuses registration until a provider is approved."""

    is_available = False

    def send_verification(self, email: str, token: str, expires_at: datetime) -> None:
        raise EmailDeliveryError("Email delivery is not configured.")
