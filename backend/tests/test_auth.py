"""Sprint 1 tests use fake persistence and email delivery, never SQLite."""

import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.auth.dependencies import get_auth_repository, get_email_sender
from app.auth.email import EmailDeliveryError
from app.auth.repository import AuthenticationStorageError
from app.auth.security import (
    PasswordPolicyError,
    generate_verification_token,
    hash_password,
    token_verifier,
    validate_password,
    verify_password,
)
from app.auth.service import normalize_email
from app.db.connection import get_db_session
from migrations.apply_auth_foundation import apply_migration
from main import app


class FakeEmailSender:
    is_available = True

    def __init__(self) -> None:
        self.deliveries: list[tuple[str, str, datetime]] = []
        self.fail = False

    def send_verification(self, email: str, token: str, expires_at: datetime) -> None:
        if self.fail:
            raise EmailDeliveryError
        self.deliveries.append((email, token, expires_at))


class FakeRepository:
    def __init__(self) -> None:
        self.accounts: dict[str, dict[str, object]] = {}
        self.challenges: dict[bytes, dict[str, object]] = {}
        self.staged_account: tuple[str, dict[str, object]] | None = None
        self.staged_challenge: tuple[bytes, dict[str, object]] | None = None
        self.rollback_called = False
        self.fail_storage = False

    def find_account(self, normalized_email: str):
        if self.fail_storage:
            raise AuthenticationStorageError
        return self.accounts.get(normalized_email)

    def save_pending_account(
        self, normalized_email, password_hash, verifier_hash, expires_at, now
    ):
        if self.fail_storage:
            raise AuthenticationStorageError
        if normalized_email in self.accounts:
            raise AuthenticationStorageError
        self.staged_account = (normalized_email, {
            "email": normalized_email,
            "password_hash": password_hash,
            "account_status": "pending",
            "email_verified_at": None,
        })
        self.staged_challenge = (verifier_hash, {
            "email": normalized_email,
            "expires_at": expires_at,
            "consumed_at": None,
        })

    def commit_registration(self) -> None:
        if self.fail_storage:
            raise AuthenticationStorageError
        if self.staged_account is not None and self.staged_challenge is not None:
            email, account = self.staged_account
            digest, challenge = self.staged_challenge
            self.accounts[email] = account
            self.challenges[digest] = challenge
            self.staged_account = None
            self.staged_challenge = None

    def rollback(self) -> None:
        self.rollback_called = True
        self.staged_account = None
        self.staged_challenge = None

    def consume_verification(self, verifier_hash, now) -> bool:
        challenge = self.challenges.get(verifier_hash)
        if (
            challenge is None
            or challenge["consumed_at"] is not None
            or challenge["expires_at"] <= now
        ):
            return False
        challenge["consumed_at"] = now
        account = self.accounts[challenge["email"]]
        if account["account_status"] != "pending":
            return False
        account["account_status"] = "active"
        account["email_verified_at"] = now
        return True


class AuthenticationApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repository = FakeRepository()
        self.email_sender = FakeEmailSender()
        app.dependency_overrides[get_auth_repository] = lambda: self.repository
        app.dependency_overrides[get_email_sender] = lambda: self.email_sender
        app.dependency_overrides[get_db_session] = self.fake_db_session
        self.client = TestClient(app)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    @staticmethod
    def fake_db_session():
        class Session:
            def execute(self, statement):
                return 1

            def close(self):
                pass

        yield Session()

    def test_existing_root_and_health_routes_remain_unchanged(self) -> None:
        root = self.client.get("/")
        health = self.client.get("/health")
        database_health = self.client.get("/health/database")
        self.assertEqual(root.status_code, 200)
        self.assertEqual(root.json(), {"message": "Welcome to the Rolestep API"})
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json(), {"status": "healthy", "application": "Rolestep API"})
        self.assertEqual(database_health.status_code, 200)
        self.assertEqual(database_health.json(), {"status": "healthy", "database": "connected"})

    def test_registration_creates_pending_account_and_hides_token(self) -> None:
        with patch("app.auth.service.hash_password", return_value="test-hash"):
            response = self.client.post(
                "/api/v1/auth/register",
                json={"email": " Person@Example.com ", "password": "a sufficiently long passphrase"},
            )
        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json(), {
            "message": "If registration can continue, check your email for next steps."
        })
        self.assertNotIn(self.email_sender.deliveries[0][1], response.text)
        account = self.repository.accounts["person@example.com"]
        self.assertEqual(account["account_status"], "pending")
        self.assertIsNone(account["email_verified_at"])
        self.assertEqual(len(self.repository.challenges), 1)

    def test_invalid_email_is_rejected(self) -> None:
        with patch("app.auth.service.hash_password", return_value="test-hash"):
            response = self.client.post(
                "/api/v1/auth/register", json={"email": "not-an-email", "password": "long enough passphrase"}
            )
        self.assertEqual(response.status_code, 422)

    def test_weak_password_is_rejected(self) -> None:
        response = self.client.post(
            "/api/v1/auth/register", json={"email": "person@example.com", "password": "short"}
        )
        self.assertEqual(response.status_code, 422)

    def test_duplicate_email_has_same_generic_success_shape(self) -> None:
        self.repository.accounts["person@example.com"] = {"account_status": "pending"}
        with patch("app.auth.service.hash_password", return_value="test-hash"):
            response = self.client.post(
                "/api/v1/auth/register", json={"email": "PERSON@example.com", "password": "long enough passphrase"}
            )
        self.assertEqual(response.status_code, 202)
        self.assertEqual(len(self.email_sender.deliveries), 0)

    def test_email_delivery_failure_rolls_back_pending_registration(self) -> None:
        self.email_sender.fail = True
        with patch("app.auth.service.hash_password", return_value="test-hash"):
            response = self.client.post(
                "/api/v1/auth/register", json={"email": "person@example.com", "password": "long enough passphrase"}
            )
        self.assertEqual(response.status_code, 503)
        self.assertTrue(self.repository.rollback_called)
        self.assertEqual(len(self.repository.accounts), 0)

    def test_database_failure_is_sanitized(self) -> None:
        self.repository.fail_storage = True
        with patch("app.auth.service.hash_password", return_value="test-hash"):
            response = self.client.post(
                "/api/v1/auth/register", json={"email": "person@example.com", "password": "long enough passphrase"}
            )
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("SQL", response.text)

    def test_successful_verification_activates_account_once(self) -> None:
        token = "opaque-test-token"
        digest = token_verifier(token)
        self.repository.accounts["person@example.com"] = {
            "account_status": "pending", "email_verified_at": None
        }
        self.repository.challenges[digest] = {
            "email": "person@example.com",
            "expires_at": datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=1),
            "consumed_at": None,
        }
        first = self.client.post("/api/v1/auth/email/verify", json={"token": token})
        second = self.client.post("/api/v1/auth/email/verify", json={"token": token})
        self.assertEqual(first.status_code, 200)
        self.assertEqual(self.repository.accounts["person@example.com"]["account_status"], "active")
        self.assertIsNotNone(self.repository.accounts["person@example.com"]["email_verified_at"])
        self.assertEqual(second.status_code, 400)

    def test_invalid_and_expired_verification_tokens_are_rejected(self) -> None:
        expired_token = "expired-token"
        self.repository.accounts["person@example.com"] = {
            "account_status": "pending", "email_verified_at": None
        }
        self.repository.challenges[token_verifier(expired_token)] = {
            "email": "person@example.com",
            "expires_at": datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(seconds=1),
            "consumed_at": None,
        }
        self.assertEqual(
            self.client.post("/api/v1/auth/email/verify", json={"token": "unknown"}).status_code, 400
        )
        self.assertEqual(
            self.client.post("/api/v1/auth/email/verify", json={"token": expired_token}).status_code, 400
        )


class SecurityPrimitiveTests(unittest.TestCase):
    def test_email_normalization_is_consistent(self) -> None:
        self.assertEqual(normalize_email(" Person@Example.COM "), "person@example.com")

    def test_password_is_argon2_hashed_and_verifies(self) -> None:
        plain_password = "a sufficiently long passphrase"
        hashed = hash_password(plain_password)
        self.assertTrue(hashed.startswith("$argon2id$"))
        self.assertNotEqual(hashed, plain_password)
        self.assertTrue(verify_password(hashed, plain_password))
        self.assertFalse(verify_password(hashed, "a different sufficiently long passphrase"))

    def test_password_policy_rejects_short_input(self) -> None:
        with self.assertRaises(PasswordPolicyError):
            validate_password("short")

    def test_verification_tokens_are_random_and_only_verifiers_are_stable(self) -> None:
        first = generate_verification_token()
        second = generate_verification_token()
        self.assertNotEqual(first, second)
        self.assertNotEqual(first.encode(), token_verifier(first))
        self.assertEqual(token_verifier(first), token_verifier(first))


class MigrationSafetyTests(unittest.TestCase):
    def test_migration_refuses_master_before_connecting(self) -> None:
        with patch("migrations.apply_auth_foundation.settings.db_name", "master"):
            with self.assertRaisesRegex(RuntimeError, "Refusing to apply.*master"):
                apply_migration()


if __name__ == "__main__":
    unittest.main()
