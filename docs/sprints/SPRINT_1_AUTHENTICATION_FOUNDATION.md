# Sprint 1 — Registration and Email Verification Foundation

**Status:** Code and fake-backed tests are implemented. The SQL Server migration and live API verification are blocked by the local SQL Server connection failure described below. This is a development foundation, not a production-ready authentication system.

## Sprint goal and boundaries

Add a small FastAPI foundation for password-based registration and single-use email verification. This sprint does not add Next.js pages, login, sessions/cookies, password reset, OAuth, MFA, an email vendor, deployment, or any AI agents. The ten planned agents are unchanged.

The API uses the existing FastAPI, SQLAlchemy 2.x, `pyodbc`, and SQL Server-only stack. Persistence models reuse `dbo.user_accounts` and add only `dbo.auth_verification_challenges`. No SQLite or PostgreSQL database is used.

## Implemented behavior

### `POST /api/v1/auth/register`

- Requires an email and password; rejects additional request fields.
- Trims email whitespace, normalizes Unicode/domain names through IDNA, and case-folds the local part and domain. Plus tags and dots are preserved. This initial deterministic policy should be reviewed before real accounts are accepted because some mail systems treat local-part casing as significant.
- Requires at least 15 characters and allows passphrases. Maximum is configurable (default 128 characters). Passwords are neither trimmed nor logged.
- Stores an Argon2id PHC hash only. Initial configurable server settings are time cost 3, memory 65,536 KiB, and parallelism 4. Benchmark these on target hardware before production.
- Creates a pending account and a 24-hour verification challenge. The challenge table stores a SHA-256 verifier of a 32-byte cryptographically random token, never the raw token.
- Returns the same generic `202` response for new and duplicate email addresses. It never returns the token or reveals database errors.
- Uses a provider-neutral `EmailSender` interface. The default sender is deliberately unconfigured; the endpoint returns a sanitized `503` until a provider is separately approved. Automated tests inject an in-memory fake sender. There is no live email integration or token-bearing log.

### `POST /api/v1/auth/email/verify`

- Accepts a token using a secret request field.
- Atomically consumes an unexpired, unused challenge and changes its account from `pending` to `active`, setting `email_verified_at` in the same SQL transaction.
- Invalid, expired, replayed, or consumed tokens return the same generic `400` response. Storage errors return a generic `503`.
- Verification does not issue a session or cookie. Login and sessions are excluded from this sprint, and there are currently no protected user-feature routes. New accounts remain pending until a valid verification succeeds.

## SQL Server persistence

`backend/app/auth/models.py` defines two SQLAlchemy models:

1. **`dbo.user_accounts`** — reuses the approved account entity with unique normalized email, password hash, pending/active lifecycle, UTC timestamps, verification time, and SQL Server `rowversion`.
2. **`dbo.auth_verification_challenges`** — account FK with `NO ACTION`, purpose check, unique 32-byte token verifier, expiry, consumed timestamp, and owner/purpose/expiry index.

The guarded repeatable migration is `backend/migrations/versions/0001_auth_foundation.sql`. Its runner refuses to target `master` and verifies the selected database before execution. It does not create a database. **The migration has not been applied.** The configured SQL Server endpoint failed during the ODBC pre-login handshake; TCP port 1434 was not accepting a connection. Restore SQL Server connectivity and select a dedicated `RolestepDev` database before applying it.

Suggested local steps after SQL Server is available:

1. In SSMS, create an empty `RolestepDev` development database, or use an already approved empty Rolestep development database.
2. In PowerShell opened at `D:\ROLESTEP-v1\backend`, select it for that process only: `$env:DB_NAME = 'RolestepDev'`.
3. Apply the guarded script: `..\backend.venv\Scripts\python.exe -m migrations.apply_auth_foundation`.
4. Set `DB_NAME=RolestepDev` in the ignored local `backend/.env` only after confirming the target. Never run this migration on production or a database with existing account data.

## Verification and tests

Tests use built-in `unittest`, FastAPI `TestClient`, an in-memory fake repository, and a test-only fake email sender. They do not use SQLite, PostgreSQL, a live email service, or production credentials.

From `D:\ROLESTEP-v1\backend`:

```powershell
..\backend.venv\Scripts\python.exe -m unittest discover -s tests -v
..\backend.venv\Scripts\python.exe -m pip check
```

Coverage includes registration, normalization, duplicate response shape, password policy and Argon2id verification, token entropy/verifier behavior, expiry and replay, pending-to-active transition, fake email failure rollback, and sanitized storage failures. These tests do not prove SQL Server locking/transaction behavior; that requires a dedicated SQL Server integration run after connectivity is restored.

The existing `/`, `/health`, and `/health/database` routes remain in the application. `/health/database` requires a working SQL Server endpoint. Start locally from `backend`:

```powershell
..\backend.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 5184
```

Then inspect `/`, `/health`, `/health/database`, and `/docs`. Registration returns `503` while no approved sender is configured. Real email testing needs a separately approved delivery approach.

## Dependency and cost

Added `argon2-cffi==25.1.0` to `backend/requirements.txt` and installed it only in the existing D: virtual environment. The library is open source, has no paid runtime requirement, and its official PyPI release notes list Python 3.14 support. Its native binding and transitive packages were installed only inside `backend.venv`; existing application packages were not upgraded. It is required for Argon2id because the Python standard library does not provide this password hashing algorithm.

No paid services, AI calls, or deployment were added.

## Security and privacy limits

- Passwords use a maintained Argon2id implementation; the helper verifies hashes without logging input or output. Parameters are configurable on the server.
- Tokens use Python's cryptographic secrets module. Only SHA-256 verifiers are stored. The raw token exists only for delivery by the email adapter.
- Database/provider failures map to generic API messages; raw exception text is not returned.
- Request fields are validated; SQLAlchemy statements are parameterized.
- Duplicate responses are generic, but rate limiting and distributed abuse controls are not implemented in this local-only sprint.
- No live email is configured. A future provider/outbox task must address retries, idempotency, quotas, provider privacy terms and token redaction.
- Login, sessions, cookies, verified-user authorization middleware, password reset, account deletion, and production security review remain unimplemented. No GDPR compliance claim is made.

## Decisions for review and next sprint

- Approve or revise email normalization, especially local-part case-folding.
- Confirm password limits and benchmark Argon2id settings on target hardware.
- Restore local SQL Server connectivity and use a dedicated development database before migration.
- Approve an email delivery approach; no provider is selected here.
- Decide whether SQL Server integration/email verification operations or login/session foundation is the next separate sprint.

## Sprint outcome

Code and fake-backed tests are present. **Sprint acceptance is incomplete:** the API has not been verified against SQL Server, migration is unapplied, and real email delivery is absent by design. No SQL Server objects were created or changed during this work. Deployment, provider integrations, and the ten-agent design are unchanged.
