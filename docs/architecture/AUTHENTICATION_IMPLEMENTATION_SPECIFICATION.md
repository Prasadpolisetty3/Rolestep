# Rolestep Authentication Implementation Specification

**Document status:** Proposed implementation blueprint; not authorization to implement.
**Parent research:** [Authentication architecture evaluation](AUTHENTICATION_ARCHITECTURE_EVALUATION.md)
**Product:** ROLSTEP (display name: Rolestep)
**Last reviewed:** 26 November 2026
**Database:** Microsoft SQL Server only; SQLAlchemy and `pyodbc` remain the application database stack.

> This document is a technical proposal, not legal advice, a security certification, or a guarantee that an application cannot be hacked. Provider capabilities, free quotas, terms, Microsoft endpoints and dependency compatibility must be re-verified at the implementation milestone. Nothing here creates SQL objects, routes, models or integrations.

## 1. Objective and scope

Specify a secure, maintainable design for Rolestep authentication across the planned Next.js frontend, existing FastAPI backend, and SQL Server account store.

Working choices supplied for this specification are treated as proposed direction: FastAPI is the authentication authority; local email/password, Google, and Microsoft personal/work/school sign-in are required; email verification precedes protected features; optional TOTP and recovery codes are planned; email OTP as a second factor and UK SMS are deferred; sessions are server-side and individually revocable; Resend Free is an initial email-provider candidate; deployment remains deferred.

This task does not implement authentication, frontend screens, SQLAlchemy models, migrations, SQL objects, email integration, provider clients, or tests. It does not change the ten-agent design.

## 2. Existing architecture inspected

Read `AGENTS.md`, `README.md`, `backend/main.py`, `backend/app/core/config.py`, `backend/app/db/connection.py`, `backend/requirements.txt`, `docs/database/DATABASE_SCHEMA_DESIGN.md`, and `docs/architecture/AUTHENTICATION_ARCHITECTURE_EVALUATION.md`.

- The backend is FastAPI with `/`, `/health`, and `/health/database`. The database health endpoint uses the shared SQLAlchemy session dependency and `SELECT 1`.
- Central settings currently use development host `127.0.0.1`, API port `5184`, SQL Server endpoint `tcp:127.0.0.1,1434`, database `master`, ODBC Driver 18, and Windows trusted connection. The local `TrustServerCertificate=True` setting is not a production TLS policy.
- SQLAlchemy 2.x and `pyodbc` are used. `get_db_session` yields and closes request-scoped sessions.
- There are no current user/account models, auth routes, password controls, OAuth clients, session records, MFA features, email sender, frontend, or tests for authentication.
- Existing dependencies include FastAPI, Uvicorn, SQLAlchemy, `pyodbc`, Pydantic, LangGraph and Pydantic Settings. No new dependency is selected or installed here.
- `user_accounts` is proposed in the schema document with `user_id`, normalized email, optional `password_hash`, account status, email verification timestamp and lifecycle timestamps. The schema explicitly leaves authentication provider and session decisions open.
- The existing schema proposal calls for tenant ownership via `user_id`, composite ownership keys for user-owned parent/child links, `NO ACTION` deletion behavior, explicit deletion ordering, and reuse of the conditional `audit_events` table only if operational need is demonstrated.
- The ten planned agents remain: Career Strategist; Candidate Profile Analyst; CV and LinkedIn Agent; Company Research Agent; Job Discovery Agent; Job Matching Agent; Application Preparation Agent; Application Tracking Agent; Interview Coach; Offer Evaluation Agent. This design changes none of them.

No actual `.env` contents or secret values were read.

## 3. Architecture decisions and unresolved points

### Working architecture decisions

1. FastAPI owns sign-in flows, issues the application session, validates it on every protected API request and resolves it to a Rolestep `user_id`.
2. SQL Server is the only Rolestep application database and stores accounts, external identity mappings, session verifiers, MFA state, recovery-code verifiers and single-use challenges.
3. Next.js renders the application and acts as a same-origin BFF/proxy. It does not maintain a separate account directory or issue a competing session.
4. Google and Microsoft authentication use authorization-code/OIDC flows. Rolestep identifies an external user by validated issuer and subject, never by email alone.
5. Email verification is required before protected product data, career features or agent workflows are accessible.
6. TOTP is optional and becomes active only after successful enrollment verification. Recovery codes recover access after loss of TOTP; they do not replace primary account recovery.
7. Session cookies are opaque, `HttpOnly`, secure in production, and backed by a revocable SQL Server row. Tokens do not go in browser localStorage.
8. Email delivery is behind a provider adapter. Resend Free is a candidate only; no permanent vendor is selected.
9. No email OTP second factor or SMS 2FA is in the first authentication release. SMS remains blocked until the user approves a cost and a verified UK-capable provider.

### Decisions still requiring approval or verification

- Whether the recommended BFF topology, cookie domain, production origin, and deployment topology are acceptable. Deployment itself is deferred.
- Whether `email_normalized` treats local-part casing as case-insensitive. A possible policy is trim + Unicode NFC, IDNA-normalize and lowercase the domain, lowercase the local part, and never remove `+tags` or dots; this must be explicitly approved because email providers have differing rules.
- Password minimum length, breached-password check, Argon2id parameters, login and reset rate limits, token lifetimes, session idle/absolute lifetimes, and maximum enrolled factors. Values below are proposals to tune, not approved production settings.
- Whether an authoritative Google `email_verified` claim can satisfy Rolestep verification in all cases, or whether Rolestep always sends its own challenge. Safe default: require `user_accounts.email_verified_at` to be set by Rolestep's accepted verification policy; do not treat Microsoft `email` as verified proof.
- OAuth client registration, redirect URIs, Google project consent configuration, Microsoft multitenant/personal app registration and test accounts.
- Production key-management and TOTP encryption key rotation. Local DPAPI may protect development secrets, but is not a portable production key-management plan.
- Resend account eligibility, sending domain ownership/cost, current free quota, data-processing terms, delivery retention, and no-overage settings.
- Whether optional TOTP must be enabled by default as a recommendation or remain entirely opt-in; product default is opt-in per the working direction.
- Whether database-backed rate-limit buckets are approved or an already-approved edge/gateway service will be available. This proposal prefers SQL Server to avoid adding Redis or another datastore.
- Data retention periods, lawful bases and transfer safeguards require organizational/legal decisions.

Numerical defaults in this document are design starting points. Implementation must record and approve final values in configuration and tests.

## 4. Browser, BFF, and session authority

### Compared approaches

| Approach | Flow | Strengths | Costs and risks |
|---|---|---|---|
| **A. Next.js BFF forwarding to FastAPI — recommended** | Browser talks only to same-origin Next.js routes. Next.js forwards the request and opaque session cookie to FastAPI over the trusted application network. FastAPI authenticates and authorizes; it returns data, not a replacement browser token. FastAPI's `Set-Cookie` and expiry headers are passed through by the BFF. | Simple browser origin and cookie policy; no broad CORS; browser never reads the session secret; one central FastAPI authority; natural place to add CSRF and response-header policy. | Adds a forwarding layer, request/response latency, streaming/body-size considerations and server-side proxy code. BFF must not trust client-supplied identity headers or cache protected responses. Network and cookie forwarding need integration tests. |
| **B. Browser directly calls FastAPI with a protected cookie** | Browser calls the API origin with credentials; FastAPI sets and validates its cookie. Next.js reads only a safe `/auth/session` response. | Fewer moving parts; FastAPI is clearly the only session authority. | Cross-origin requests need exact credentialed CORS, preflight and CSRF controls. Cookie domain and `SameSite` behavior must be proven for app/API domains. A broad parent-domain cookie can expose more hosts. More browser/network configuration. |

**Recommendation: Approach A, same-origin Next.js BFF.** It reduces cross-origin browser complexity while keeping one identity/session authority. The BFF is a thin transport layer; it does not issue, refresh, interpret or persist authentication state independently. If later hosting makes the BFF impractical, Approach B may be reconsidered in a separate approved decision.

### Request and response path

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Browser
    participant Next as Next.js BFF
    participant API as FastAPI auth/API
    participant DB as SQL Server
    User->>Browser: Sign in / request protected feature
    Browser->>Next: Same-origin HTTPS request + HttpOnly session cookie
    Next->>API: Forward request and cookie; strip client identity headers
    API->>DB: Validate session verifier, expiry, revocation, account state
    DB-->>API: Session and user_id
    API->>DB: User-scoped SQLAlchemy query and authorization
    DB-->>API: Authorized result
    API-->>Next: Safe response; session cookie set/cleared only by auth flow
    Next-->>Browser: Safe response / UI auth state
```

### Authority and browser state

- **Session issuer:** FastAPI creates a random session secret after primary authentication and, if enabled, successful TOTP. It stores only a verifier hash in `user_sessions`.
- **Cookie:** FastAPI sets an opaque cookie such as `__Host-rolestep_session=<random session token>; Path=/; Secure; HttpOnly; SameSite=Lax`. The BFF forwards this cookie to FastAPI and relays `Set-Cookie`/expiry on authentication flows. Production uses HTTPS. A local HTTP-only development cookie may use a distinct name and be enabled only for loopback; it must never be accepted in production.
- **Cookie hardening:** use a `__Host-` cookie in production (Secure, Path `/`, no Domain attribute). Ensure no untrusted sibling subdomain can set cookies. `SameSite=Lax` is defense-in-depth, not the only CSRF protection.
- **Frontend auth state:** UI requests a safe `/api/auth/session` representation through the BFF: signed-in boolean, user ID if needed for rendering, verified status, display name, enabled factor state and expiry summary. It never receives the session secret, password hash, TOTP secret, recovery code or provider access/refresh token.
- **FastAPI user resolution:** FastAPI extracts the cookie, verifies the selector/verifier against a non-revoked, unexpired database session, confirms account status and email verification for route policy, and constructs a server-side authenticated-user context. The database `user_id` is the authority. Never trust a `user_id`, role, `is_admin`, verified flag, or MFA flag posted by the browser.
- **Protected requests:** repositories include `user_id` in every query and mutation; SQL Server composite foreign keys protect cross-user child relationships. Check authorization on every API call, including BFF-forwarded and direct API requests.
- **BFF controls:** allowlist upstream API origin; strip inbound `X-User-*`, `X-Role`, `X-Authenticated-*` and forwarding headers unless regenerated by trusted infrastructure; do not cache auth responses; cap request body size; forward only required headers; redact cookies and `Authorization` from logs.
- **CORS:** browser only talks to the same-origin BFF in Approach A. FastAPI should not allow the public browser origin for authenticated API calls as a convenience path. CORS for non-browser health/docs or tooling must be explicitly configured and narrow. Do not use wildcard origin with credentials.

### CSRF and XSS boundary

Because authentication uses cookies, every state-changing browser request requires a CSRF control: validate `Origin` against the exact application origin and use a synchronizer token or signed double-submit token bound to the session. Require JSON content type where suitable, reject cross-site form content types, and never treat `SameSite` alone as sufficient. OAuth `state` separately protects the callback.

`HttpOnly` prevents JavaScript reading the cookie but does not stop injected JavaScript from acting as the user. Use React's escaped output, avoid unsafe HTML, sanitize any necessary rich text, Content Security Policy with nonces/hashes, and no inline event handlers. A XSS vulnerability remains a serious compromise even with HttpOnly cookies.

## 5. Authentication flows

The example time limits below are **proposals** for review and should be centralized in server configuration. Do not hard-code them in routes.

### A. Email/password registration

1. Accept email and password over HTTPS only. Validate size/format; normalize under the approved email policy; never silently trim password characters or truncate.
2. Proposed password policy: at least 15 characters for password-only authentication; allow passphrases and password managers; set a generous maximum (proposed 128 Unicode code points after defined normalization); reject known common/compromised passwords where this can be done without sending the password to an unapproved third party. Do not require arbitrary character classes or routine periodic changes. Final policy needs security approval.
3. Apply endpoint rate limits by normalized-account pseudonym and network source. Use the same generic response for new and already-registered email addresses.
4. Hash password using a maintained Argon2id implementation with parameters calibrated on target hardware; store only its PHC-formatted output in `user_accounts.password_hash`. Rehash on successful sign-in when stored parameters are obsolete. Never log the password or hash.
5. In a single SQL transaction, create a `pending` account with `email_verified_at=NULL`, then create an `email_verification` challenge storing only a hash of a cryptographically random token (at least 256 bits). No provider email or password is a separate row.
6. Send a verification message to the submitted address with a short-lived HTTPS link/code. Proposed expiry: 24 hours. Do not place raw tokens in logs, analytics, referrers or database columns. A link should deliver the token in a fragment or prompt for code, then POST it; set `Referrer-Policy: no-referrer` and do not load third-party scripts on the verification page.
7. The API returns a generic `202 Accepted` response such as “If registration can continue, check the address for next steps.” No authenticated session is issued.
8. On verification, atomically compare the challenge token hash, expiry and unused state; consume it; set `email_verified_at`; set `account_status=active`. Require a successful commit before reporting success. Verification does not automatically create a session.
9. Expired attempts may request a new code under rate limits; previous unexpired code should be invalidated or have a small bounded number of live challenges. Duplicate account requests must not reveal whether an account exists.

### B. Email/password sign-in

1. Receive credentials only over HTTPS; rate-limit before expensive password verification and use a dummy Argon2 verification for unknown accounts to reduce timing differences.
2. Return one generic failure for unknown email, wrong password, closed/suspended account, or otherwise unusable credentials. Do not identify which field failed.
3. If account is pending verification, respond with a generic next step and offer rate-limited resend; do not grant a session.
4. Use progressive throttling/backoff and challenge/monitor suspicious attempts rather than indefinite account lockout that attackers can trigger. Proposed initial throttle thresholds are listed in §10 and require tuning.
5. If TOTP is enabled, do not issue a full session. Create a short-lived `totp_login` challenge and return `202` with the next step; successful factor verification consumes the challenge and only then creates the session. The challenge must not authorize normal routes.
6. Otherwise create a new random session, store its hash/verifier and metadata, rotate away any pre-authentication identifier, then set the cookie. Never put a token in JSON/localStorage.
7. Send a security notice for a genuinely new device/browser or suspicious context, using privacy-minimized device change detection. Do not email on every routine sign-in. Avoid collecting a device fingerprint.

### C. Google sign-in

1. Start the authorization-code flow on FastAPI. Use Google OIDC discovery, minimal scopes (`openid email profile` only if the display name is needed), PKCE S256, random one-time `state`, and `nonce`. Store a short-lived transaction in a signed/encrypted HttpOnly transaction cookie or a short-lived server-side transaction; bind it to the browser and link intent. Proposed transaction expiry: 5 minutes.
2. Use an exact registered HTTPS callback URI; no wildcard, open redirect or client-supplied callback. Development callback is separate and loopback-only.
3. On callback, validate state once, exchange the code server-to-server with the configured client credentials, verify PKCE and nonce, then validate the ID token signature using Google's OIDC discovery/JWKS, exact accepted issuer, `aud` (Rolestep client ID), expiry, `iat`/`nbf` where present, and nonce. Reject unexpected algorithms/issuers/audience.
4. Use Google `sub` plus validated issuer as the stable identity key. Email is mutable and is not the primary key. Google documents `email_verified`; Google notes that an address outside Gmail/Workspace may not be authoritative for continued mailbox ownership. Rolestep should set `email_verified_at` only when its documented verification policy is met; safe default is send its own verification challenge unless Google is authoritative for that address under approved criteria.
5. If `(provider, issuer, subject)` already maps to an active account, authenticate that account and apply email verification/account status checks.
6. If the identity is unknown but its email matches an existing Rolestep account, **do not auto-link or merge**. Stop with a generic message that the user should sign in to the existing account and link Google from Security settings. Provide the normal recovery path if needed. If it maps to no account, create an account and identity in one transaction, complete required verification, then issue a session only after allowed verification.
7. Discard ID/access tokens after extracting minimum claims unless a separately approved product feature needs them. Current scope requests no Google API data.

### D. Microsoft sign-in

1. Use Microsoft identity platform v2 OIDC discovery at the `common` authority so both personal Microsoft accounts and work/school accounts are eligible: `https://login.microsoftonline.com/common/v2.0/.well-known/openid-configuration`. The Microsoft app registration must select an account audience supporting both organizational directories and personal Microsoft accounts. Confirm tenant/admin consent and brand/redirect settings in a separate provider setup step.
2. Use authorization code + PKCE S256, one-time `state`, `nonce`, exact registered callback, and a short-lived browser-bound OAuth transaction. Ask for only `openid` and the minimum email/profile scopes needed. Do not request Microsoft Graph permissions for sign-in alone.
3. Validate the signed ID token using the discovery document's `jwks_uri`; validate signature/algorithm, expected `aud` (client ID), `exp`, `nbf`, `iat`, `nonce`, and the issuer according to the `common` metadata/template. Validate `tid` format and permitted identity type; do not pin the `tid` to one organization because the product is consumer/multitenant. Reject app-only tokens and require user claims appropriate to an interactive login. Ensure `sub` is present.
4. Persist stable identity as exact `(provider_key='microsoft', issuer, sub)`; keep `tid` as validated metadata if useful. Do not use `email`, `preferred_username`, `upn`, `name`, or `unique_name` as identity key or authorization proof. Microsoft says email may be absent, inaccurate or mutable; a tenant administrator may control claims.
5. Treat Microsoft email as a suggested contact address. If user needs that address for Rolestep, send a Rolestep email-verification challenge before marking it verified or allowing protected access. Do not merge an existing Rolestep account because the Microsoft claim email matches.
6. New Microsoft identity matching an existing account is handled only through explicit authenticated account-linking. Unknown identities follow new-account flow and mandatory Rolestep verification.
7. Test at least one personal MSA and one organizational Entra test account before enabling the button. Multiple cloud environments/app registrations and consent behavior remain provider-verification items.

### E. Account linking

1. User is already authenticated to the Rolestep account and visits Security & Sign-in.
2. Require recent reauthentication (proposed within 5 minutes) using the current password or current TOTP if enabled. Do not accept a frontend boolean claiming reauthentication.
3. Start OAuth with state, nonce and PKCE, exact callback, and a short-lived transaction bound to both current `user_id` and `session_id`. Include a one-time `intent=link` server-side value; never trust a query parameter by itself.
4. Validate external provider identity as for sign-in. Verify email where required, but use provider issuer+subject—not email—as ownership key.
5. Before insert, enforce unique provider identity. If it already belongs to this account, return idempotent success; if it belongs to another account, return generic `409 identity_already_linked` and provide account recovery guidance. Never move it automatically.
6. Require explicit confirmation in the UI naming the provider/account being linked before final commit. The confirmation must be tied to the just-validated OAuth transaction.
7. Insert in a transaction. Notify the Rolestep verified email about method and time, without secrets. Revoke or rotate the current session after link completion if session-binding policy requires it; record minimal event.

### F. Account unlinking

1. List linked provider methods from `auth_identities`; never ask browser state to supply the true linked list.
2. Require recent reauthentication and explicit confirmation naming the identity to remove.
3. In one locked/transactional operation, verify that another working sign-in method remains: another external identity or a local password. Also verify a usable verified email/recovery route exists. TOTP and recovery codes alone do not count as primary sign-in credentials.
4. Prevent deleting the final primary sign-in method. If the user wants to switch methods, they must first add and verify another, then unlink the old one.
5. Delete only the selected provider identity; do not remove the user account or application records. Revoke sessions created using that provider if provider-specific attribution exists; conservative policy is revoke all sessions and require sign-in again after an identity security change.
6. Notify the verified address. Log only the event kind, time, result and correlation ID.

### G. Password reset

1. `POST /auth/password-reset/request` always returns the same `202` response whether the address exists or not. Apply per-address and IP/source quotas.
2. For an eligible local-password account, create a cryptographically random 256-bit token, store only its SHA-256 hash (the token has high entropy), set a proposed 30-minute expiry, and send it through the email adapter. Do not expose account existence or token in logs.
3. Link opens a page that accepts the token and new password; post the token to the backend over HTTPS. Use `Referrer-Policy: no-referrer`; no analytics or third-party scripts on reset page.
4. On completion, verify token hash, expiry, attempts and unused state. In one SQL transaction consume the challenge, replace `password_hash`, update `updated_at`, and revoke all active sessions. A transaction conflict or reuse fails closed.
5. Notify the verified email that the password changed. Do not include the new password or reset token. Do not automatically sign in after reset; require normal login and TOTP if enabled.
6. For OAuth-only accounts, return the same generic request response; do not create a local password without an authenticated, reauthenticated account action.

### H. TOTP enrollment, challenge and disablement

**Enrollment**

1. Require verified email, active session and recent reauthentication. Enforce a small approved maximum number of active factors.
2. Generate a random TOTP secret using a cryptographic RNG; provision standard RFC 6238 TOTP (proposed 6 digits, 30-second step, SHA-1 for broad authenticator interoperability; verify current library defaults and security review). Store the secret only encrypted using an AEAD construction; store ciphertext/key version, never plaintext. Encryption key is outside SQL Server and source control.
3. Return the provisioning URI/QR only to the authenticated user over TLS. Render QR locally; do not call a third-party QR service. Use no-store cache headers and avoid logs, analytics, screenshots or telemetry containing the URI/secret.
4. Enrollment is pending until the user enters a current code. Verify, then set `verified_at` and clear any pending secret on failure/expiry. Create recovery codes in the same activation journey or prompt the user to create them before finishing.

**Login challenge**

1. Following correct password or OAuth primary sign-in, if TOTP is enabled create a short-lived `totp_login` challenge and do not issue a full session.
2. Accept code only for the challenge's user and factor, enforce proposed maximum five wrong attempts before challenge expiry/cooldown, and add IP/account throttling.
3. Validate time window (proposed current 30-second step ± one step for clock drift), and atomically require accepted counter to be greater than `last_accepted_time_step`. Update it and consume challenge in a transaction to prevent replay/races.
4. On success create a fresh session and clear the pre-auth challenge. A TOTP factor enrolled but not verified is not active.

**Disable/reset**

Require recent password + current TOTP, or an explicit high-assurance recovery process; do not let a session alone silently disable 2FA. Notify user, revoke all sessions, invalidate recovery codes and any pending enrollment, and require reauthentication. Support staff may not bypass verification by matching email.

### I. Recovery codes

1. Generate proposed 10 single-use codes from at least 128 bits of CSPRNG entropy each, encoded for readable entry. Exact count/format requires approval.
2. Display plaintext once over a no-store authenticated response. Tell the user to save them in a password manager. Never email, log or re-display them.
3. Store only SHA-256 verifier hashes of high-entropy codes; a keyed HMAC may be chosen if threat review justifies keeping a pepper outside SQL Server. Never store reversible plaintext. A generation ID groups codes.
4. During login, require successful primary sign-in first, then accept one recovery code in place of TOTP. Compare safely, atomically mark `used_at`, consume the login challenge, then issue a fresh session. Concurrent replay must allow at most one success.
5. Rate-limit attempts by challenge, account and network source. Proposed 5 failures per challenge, followed by challenge invalidation and cool-off; avoid permanent account lockout.
6. Regeneration requires recent reauthentication with password plus valid TOTP (or a separate strong recovery process). In one transaction revoke all prior unused codes and insert the new set. Notify user. Notify after any code use, but do not include the code or disclose unnecessary activity detail.
7. If user loses both authenticator and every recovery code, do not bypass via an unverified email claim or support email. Design a separate identity recovery process with delays, user notification and session revocation; this remains a security-policy decision.

### J. Session management

- **Creation:** after all primary and required second-factor checks, generate a high-entropy random verifier. Store only a SHA-256 verifier hash (or reviewed keyed verifier), session selector, user, timestamps and minimal device label. Rotate away pre-auth state; separate session ID from verifier.
- **Expiry:** proposed 12-hour idle expiry and 30-day absolute expiry, enforced server-side on every request. Shorter/longer values require risk and usability review. A refresh request extends idle expiry only up to absolute expiry. Cookies do not determine security expiry.
- **Activity:** update `last_seen_at` on a throttled cadence to avoid a DB write on every route; do not update from health checks. Store a short parsed user-agent family/device label only if necessary; do not collect canvas/browser fingerprints. Do not persist raw IP by default. If abuse protection requires an IP-derived value, use a short-lived HMAC pseudonym and retention limit.
- **Listing:** user sees current session, approximate creation and last activity, and broad device/browser label. No exact IP/location display in the first version.
- **Individual termination:** owner-scoped `DELETE /auth/sessions/{session_id}` sets `revoked_at`, then clears cookie if it was current. Never permit one user to revoke another's session.
- **Sign out all:** require recent reauthentication, revoke all other sessions and current session, clear current cookie, and return 204. Password reset/change, account recovery, identity unlink, MFA disable/reset and suspicious compromise revoke all sessions.
- **Suspicious sessions:** use a minimal risk policy: unusually high failure, impossible state transitions, or confirmed provider/security event. Avoid automatic lockout solely due to IP changes; notify, require reauthentication or revoke as appropriate.
- **Cookie invalidation:** clear cookie using exactly the same Path/SameSite/Secure/Host scope. Revoke server row first; browser deletion alone is not revocation.

## 6. Proposed SQL Server authentication schema

This proposal complements—but does not edit—the approved `DATABASE_SCHEMA_DESIGN.md`. All timestamps are UTC `datetime2(3)`. Use SQLAlchemy parameterized operations. The exact constraint and migration design requires separate approval.

### Existing `user_accounts` review

Retain one account row per Rolestep person:

- `user_id uniqueidentifier` PK.
- `email_normalized nvarchar(320)` unique, subject to approved normalization policy.
- `password_hash nvarchar(255) NULL` for email/password accounts; null for OAuth-only users.
- `account_status nvarchar(20)` (`pending`, `active`, `suspended`, `closed`).
- `email_verified_at datetime2(3) NULL`, `created_at`, `updated_at`, `last_login_at NULL`, `closed_at NULL`, `row_version rowversion`.

Do not store Google/Microsoft identities as multiple account rows. Local password is a sign-in method on this one account, not a new user record. An implementation review should ensure account status cannot become `active` for protected features while email verification is pending, and decide whether `password_hash` plus verified provider identities provides the usable-method invariant.

### Proposed tables

#### `auth_identities` — external identity links

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `auth_identity_id` | `uniqueidentifier` | PK, NN | Internal identity-link row |
| `user_id` | `uniqueidentifier` | FK, NN | Account owner |
| `provider_key` | `nvarchar(20)` | NN | `google` or `microsoft` |
| `issuer_url` | `nvarchar(300)` | NN | Exact validated issuer |
| `provider_subject` | `nvarchar(200)` | NN | Stable provider `sub` |
| `provider_tenant_id` | `nvarchar(80)` | NULL | Validated Microsoft tenant ID; not an app permission by itself |
| `provider_email_normalized` | `nvarchar(320)` | NULL | Provider claim for display/reverification only |
| `provider_email_verified` | `bit` | NN | Claim evidence, not automatically Rolestep verification |
| `linked_at` | `datetime2(3)` | NN | Link time |
| `last_authenticated_at` | `datetime2(3)` | NULL | Last use |
| `row_version` | `rowversion` | NN | Optimistic concurrency |

Constraints/indexes: FK `user_id → user_accounts.user_id` `NO ACTION`; UQ (`provider_key`, `issuer_url`, `provider_subject`) prevents one provider identity linking to multiple accounts; UQ (`user_id`, `auth_identity_id`) supports tenant-safe references from future child rows; index (`user_id`, `provider_key`). Check provider key. Store no provider password, client secret, access token or refresh token. Claim email is personal data; minimize retention and clear/replace after unlink or account erase.

#### `user_sessions` — server-side revocable sessions

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `session_id` | `uniqueidentifier` | PK, NN | Selector/listing ID; not authentication secret |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `verifier_hash` | `varbinary(32)` | UQ, NN | SHA-256 of 256-bit random cookie verifier |
| `auth_method` | `nvarchar(30)` | NN | `password`, `google`, `microsoft` |
| `mfa_verified_at` | `datetime2(3)` | NULL | Session TOTP/recovery verification time, if completed |
| `created_at` | `datetime2(3)` | NN | Session creation |
| `last_seen_at` | `datetime2(3)` | NN | Throttled last activity |
| `idle_expires_at` | `datetime2(3)` | NN | Server-enforced inactivity expiry |
| `absolute_expires_at` | `datetime2(3)` | NN | Maximum lifetime |
| `device_summary` | `nvarchar(160)` | NULL | Coarse parsed browser/device description, no fingerprint |
| `revoked_at` | `datetime2(3)` | NULL | Revocation time |
| `revocation_reason` | `nvarchar(40)` | NULL | Controlled reason code |

Constraints/indexes: FK `user_id → user_accounts.user_id` `NO ACTION`; UQ (`user_id`, `session_id`) for tenant-safe children; unique `verifier_hash`; index (`user_id`, `revoked_at`, `absolute_expires_at`) for active-session list and revocation; index expiries for cleanup. Never store raw cookie, bearer token or refresh token. `device_summary` and timestamps are personal data; no raw IP by default. Delete/revoke sessions before account erasure; prune expired/revoked rows under a defined retention job.

#### `user_mfa_factors` — TOTP factors

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `mfa_factor_id` | `uniqueidentifier` | PK, NN | Factor ID |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `factor_type` | `nvarchar(20)` | NN | `totp` in this release |
| `factor_label` | `nvarchar(80)` | NULL | User-selected label |
| `secret_ciphertext` | `varbinary(512)` | NN | AEAD-encrypted TOTP secret including nonce/tag as designed |
| `encryption_key_version` | `nvarchar(40)` | NN | Key version for rotation |
| `created_at` | `datetime2(3)` | NN | Pending enrollment creation |
| `verified_at` | `datetime2(3)` | NULL | Set only after initial correct code |
| `last_accepted_time_step` | `bigint` | NULL | Reject replay of an already-used TOTP step |
| `disabled_at` | `datetime2(3)` | NULL | Disable timestamp |

Constraints/indexes: FK `user_id → user_accounts.user_id` `NO ACTION`; UQ (`user_id`, `mfa_factor_id`) tenant-safe reference; index (`user_id`, `disabled_at`); check `factor_type='totp'`. The encryption key is outside SQL Server, source and frontend. TOTP secret is highly sensitive; ciphertext still requires restricted DB access and backups encryption. Expired/unverified enrollment is purged quickly; disablement erases ciphertext after any necessary audit/retention interval. Key ownership/rotation/recovery is unresolved and must be decided before production.

#### `recovery_code_verifiers` — single-use backup codes

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `recovery_code_id` | `uniqueidentifier` | PK, NN | Code row |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `generation_id` | `uniqueidentifier` | NN | Set identifier for bulk invalidation |
| `verifier_hash` | `varbinary(32)` | NN | SHA-256 of random high-entropy code; HMAC alternative requires pepper outside SQL |
| `created_at` | `datetime2(3)` | NN | Generated time |
| `used_at` | `datetime2(3)` | NULL | Atomic one-time use |
| `revoked_at` | `datetime2(3)` | NULL | Regeneration/security event invalidation |

Constraints/indexes: FK `user_id → user_accounts.user_id` `NO ACTION`; UQ (`user_id`, `generation_id`, `verifier_hash`); index (`user_id`, `generation_id`, `used_at`). Use a random ≥128-bit code so fast hash resists offline guessing; if code entropy/format is lower, use a keyed verifier or slow hash after review. Never store the code itself. Code hashes and use time remain account security data. Delete unused codes on regeneration and all code rows during account deletion.

#### `auth_verification_challenges` — one-time email and pre-auth challenges

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `challenge_id` | `uniqueidentifier` | PK, NN | Public selector; not sufficient without verifier |
| `user_id` | `uniqueidentifier` | FK, NN | Target account |
| `challenge_type` | `nvarchar(30)` | NN | `email_verification`, `password_reset`, or `totp_login` |
| `token_hash` | `varbinary(32)` | UQ, NN | SHA-256 verifier of 256-bit token/challenge secret |
| `created_at` | `datetime2(3)` | NN | Creation time |
| `expires_at` | `datetime2(3)` | NN | Expiry |
| `consumed_at` | `datetime2(3)` | NULL | Atomic one-use completion |
| `attempt_count` | `smallint` | NN | Failed checks |
| `delivery_status` | `nvarchar(20)` | NULL | Sanitized email status for email challenges only |
| `provider_message_id` | `nvarchar(160)` | NULL | Provider event correlation if needed; not message content |

Constraints/indexes: FK `user_id → user_accounts.user_id` `NO ACTION`; UQ (`user_id`, `challenge_id`) for tenant-safe operations; unique `token_hash`; index (`user_id`, `challenge_type`, `expires_at`, `consumed_at`) for bounded live challenges/cleanup. Check types, attempts ≥0 and delivery states. Never store raw token, OTP, email body or password. Set strict expiry, revoke prior challenges where appropriate, purge consumed/expired rows after a short operational window. `totp_login` is not a session and grants no protected access.

#### Conditional `auth_rate_limit_buckets` — only if no suitable edge limiter exists

This is a justified possible additional table because process-local counters reset on restart and do not coordinate multiple FastAPI workers. Do not add it if a previously approved, zero-cost edge limiter provides the required shared policy.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `scope_code` | `nvarchar(30)` | PK, NN | `login_account`, `login_source`, `verification_send`, `otp_challenge`, etc. |
| `subject_hmac` | `varbinary(32)` | PK, NN | HMAC of normalized account/source key; no raw email/IP |
| `window_started_at` | `datetime2(3)` | PK, NN | Fixed-window start |
| `attempt_count` | `int` | NN | Count in the window |
| `blocked_until` | `datetime2(3)` | NULL | Temporary progressive delay |
| `expires_at` | `datetime2(3)` | NN | Cleanup bound |

Constraints/indexes: composite PK (`scope_code`, `subject_hmac`, `window_started_at`); index `expires_at`; SQL transaction/atomic update prevents races. HMAC key is a server secret outside the database, versioned/rotated. HMAC values remain pseudonymous data; short TTL and access restriction are required. Proposed retention ≤24 hours unless a documented abuse need justifies otherwise.

### Security events and deletion behavior

Do not add a new auth-specific security-event table at this stage. Reuse the schema proposal's conditional `audit_events` only after a later step documents required event coverage and retention. Extend its controlled `event_type` vocabulary for registration/verification result, login success/failure category, link/unlink, password/MFA/recovery change, session termination and deletion. Do not log emails, tokens, codes, passwords, headers, CV/profile content or raw IP. Use a correlation ID and minimal result code. If this table is not approved, use restricted application/platform logs with the same redaction and retention rules.

For account deletion, first block sign-in and revoke sessions/challenges/factors/recovery codes/identity links. Delete user-owned authentication rows in a controlled transaction/dependency order with `NO ACTION` FKs. Detach the existing `account_deletion_requests.user_id` before deleting `user_accounts` as specified by the approved schema. Resolve provider-side identity deletion and email-service log deletion separately; do not claim deletion from vendor backups without evidence.

### Authentication-only ER diagram

```mermaid
erDiagram
    USER_ACCOUNTS ||--o{ AUTH_IDENTITIES : links
    USER_ACCOUNTS ||--o{ USER_SESSIONS : owns
    USER_ACCOUNTS ||--o{ USER_MFA_FACTORS : enrolls
    USER_ACCOUNTS ||--o{ RECOVERY_CODE_VERIFIERS : receives
    USER_ACCOUNTS ||--o{ AUTH_VERIFICATION_CHALLENGES : requests
    USER_ACCOUNTS ||--o{ AUDIT_EVENTS : may_act
    AUTH_RATE_LIMIT_BUCKETS }o..o{ USER_ACCOUNTS : pseudonymous_key_only

    USER_ACCOUNTS {
        uniqueidentifier user_id PK
        nvarchar email_normalized UK
        nvarchar password_hash
        nvarchar account_status
        datetime2 email_verified_at
    }
    AUTH_IDENTITIES {
        uniqueidentifier auth_identity_id PK
        uniqueidentifier user_id FK
        nvarchar provider_key
        nvarchar issuer_url
        nvarchar provider_subject
        nvarchar provider_tenant_id
    }
    USER_SESSIONS {
        uniqueidentifier session_id PK
        uniqueidentifier user_id FK
        varbinary verifier_hash UK
        datetime2 idle_expires_at
        datetime2 absolute_expires_at
        datetime2 revoked_at
    }
    USER_MFA_FACTORS {
        uniqueidentifier mfa_factor_id PK
        uniqueidentifier user_id FK
        varbinary secret_ciphertext
        datetime2 verified_at
        bigint last_accepted_time_step
        datetime2 disabled_at
    }
    RECOVERY_CODE_VERIFIERS {
        uniqueidentifier recovery_code_id PK
        uniqueidentifier user_id FK
        uniqueidentifier generation_id
        varbinary verifier_hash
        datetime2 used_at
        datetime2 revoked_at
    }
    AUTH_VERIFICATION_CHALLENGES {
        uniqueidentifier challenge_id PK
        uniqueidentifier user_id FK
        nvarchar challenge_type
        varbinary token_hash UK
        datetime2 expires_at
        datetime2 consumed_at
        smallint attempt_count
    }
```

`AUTH_RATE_LIMIT_BUCKETS` deliberately has no direct account FK: its HMAC key must not become a reversible account identifier, and rows expire rapidly. `AUDIT_EVENTS` is conditional/reused, not a required auth table. All other user-owned rows carry `user_id` and reference `user_accounts.user_id`; composite `(user_id, child_id)` unique keys should be added when another user-owned table references them.

## 7. Security control matrix

| Threat/control area | Required design and acceptance evidence |
|---|---|
| Password storage | Argon2id via maintained library; unique salts handled by library; never plaintext/reversible; rehash on success. Verify no password/hash in logs or responses. |
| OAuth/OIDC | Authorization code + PKCE S256; unpredictable single-use `state`; `nonce`; exact redirect allowlist; validate issuer, audience, signature, expiry/not-before; stable issuer+subject; minimum scopes; no email-based merge. Provider callback negative tests reject bad state/nonce/signature/issuer/audience. |
| CSRF | SameSite cookie plus CSRF token and exact Origin/Referer checks for unsafe methods; no wildcard credentialed CORS; OAuth state separately validated. Browser test for cross-origin request rejection. |
| XSS | React escaped output; no unsafe HTML absent reviewed sanitizer; CSP nonce/hash; no third-party scripts on token pages; session cookie HttpOnly. Verify stored/reflected XSS payloads remain inert. |
| Session fixation | Fresh random session after sign-in/MFA; never promote pre-auth session selector; rotate after reauth/privilege change; revoke old ID. Integration test proves old token fails. |
| Session hijacking | TLS, Secure/HttpOnly cookie, high-entropy secret, only verifier hash in DB, idle+absolute expiry, revocation checks on every request, no token in URL/localStorage/log. Test stolen/revoked/expired cookie. |
| Account enumeration | Generic registration/reset/login messages and similar work for known/unknown accounts; dummy password hash; no different status/body or direct account existence from OAuth linking. Timing tests as a signal, not sole proof. |
| Brute force | Shared per-account and per-source rate limits, progressive delays, challenge/email/TOTP quotas, safe `429 Retry-After`, monitoring. Avoid permanent attacker-triggerable lockout. Test across multiple workers/restart. |
| OTP guessing/replay | Short-lived challenge, bounded attempts, time window, TOTP step atomically recorded, single-use challenge, resend quota. Test same and concurrent code replay. |
| Recovery abuse | High-entropy codes, show once, hashes only, atomic consume, attempt limits, regenerate invalidates old set, reauth and notices. Test race reuse and invalid code throttling. |
| Account-linking attacks | Authenticated session + recent reauth; state/nonce/PKCE tied to user/session; verified identity; unique DB constraint; no merge by email; explicit confirmation; notifications; cannot unlink last primary method. Attempt cross-account state/identity reuse. |
| IDOR/cross-user access | Resolve owner exclusively from authenticated session; user-scoped query, composite tenant FKs. Alter every identifier in direct API tests; expect 404/403 with no data. |
| SQL injection | SQLAlchemy parameterized statements; no concatenated user text in SQL/order clauses; allowlist dynamic identifiers. Security review and adversarial parameter tests. |
| Secure headers | HTTPS/HSTS in production; CSP; `X-Content-Type-Options: nosniff`; `Referrer-Policy: no-referrer` on auth pages; `frame-ancestors 'none'`/anti-clickjacking; conservative Permissions-Policy; no-store for auth responses. Review headers with browser tooling. |
| Cookie security | Production `__Host-` HttpOnly, Secure, Path `/`, SameSite Lax; no Domain; CSRF; clear exact cookie on logout. Browser cannot read it; reject cookie from alternate domain. |
| Secrets | OAuth client secrets, email key, session/HMAC/TOTP encryption keys only in server environment/approved secret store; local `.env` ignored; `.env.example` placeholders; no Git history. Key rotation and backup recovery documented. |
| Logging/monitoring | Structured minimal events and correlation ID; redact credentials, cookies, codes, provider tokens and personal document data; alert on bursts/failures without exposing account existence. Verify redaction with captured logs. |
| Dependency security | Select maintained libraries at implementation, check Python 3.14 compatibility, licences and CVEs; lock/pin versions and review transitive dependencies. Automated vulnerability scan and update process; no package installed here. |
| Account deletion | Revoke sessions, challenges and factors, remove external identity mappings, erase dependent account data in SQL Server, detach deletion receipt, address provider mail/log retention/backups. Test idempotent deletion and failed transaction rollback. |
| Browser state/direct API manipulation | UI state is presentation only. Direct requests pass the same FastAPI session, verification, authorization, rate-limit and ownership checks; changing hidden fields, user IDs, roles or `mfa_enabled` cannot grant access. Test with crafted HTTP requests, not just UI flows. |

OWASP references: [Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet), [Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet), [Password Storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet), [Multifactor Authentication](https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet), [Forgot Password](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet), [CSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet), [XSS Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet), [REST Security](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet).

## 8. UK GDPR and privacy design

- **Minimise:** store only account email, password hash where used, provider subject, verification status, session metadata and security state. Do not copy CVs, job history or profile data into auth-provider records. Do not persist provider access tokens for sign-in-only scopes.
- **Purpose and lawful basis:** document the purpose and lawful basis per processing operation (account provision, account security, fraud prevention, email notifications). Consent is not a universal lawful basis for necessary sign-in/security processing. Provide clear privacy information before signup and obtain separate choices for optional marketing/job alerts.
- **Transparency:** explain what Google/Microsoft identity claims are read, why email verification may be required, which email service receives the recipient/template, retention, and how to link/unlink and delete.
- **Data minimisation for sessions:** no browser fingerprint; no raw IP in session rows by default; short coarse device summary and last activity only if needed for the security screen. Rate-limit HMACs are pseudonymous personal data and short-lived.
- **Retention:** proposal only, to be approved: reset/verification/TOTP challenges expire and are purged within 1–7 days after expiry/consumption; sessions purged after revocation/absolute expiry and a short operational period (e.g. 30 days); used recovery-code hashes deleted on set regeneration/account deletion; security event retention set by documented risk and purpose, not indefinite. Backups follow a defined expiry and restore-time deletion process.
- **Deletion:** user deletion must cover `auth_identities`, sessions, MFA ciphertext, recovery verifiers, challenges, rate-limit HMAC buckets, application data and provider identity. `account_deletion_requests.user_id` is detached before account deletion as the approved schema states. The service must distinguish “deleted in application” from vendor backups/abuse logs that age out under vendor retention.
- **Email provider:** Resend may retain delivery metadata/content for its published period; minimize content to link/code and essential copy, then review current DPA/subprocessors, deletion controls, regions and transfer terms. Provider deletion limitations must be reflected in privacy notices and retention records.
- **Transfers:** before sending UK user data to a non-UK auth/email processor, document recipient, country, data categories, access, DPA, subprocessor chain, lawful transfer mechanism and any required transfer risk assessment. A region setting is not by itself a compliance determination.
- **Support/admin:** least privilege, named accounts, MFA for staff, no shared support accounts, logged support access, no password/OTP visibility, narrowly controlled impersonation (prefer none for initial release), periodic access review.
- **Breach response:** define detection, containment, evidence, processor notification, risk assessment, user/regulator communication decisions and recovery. Do not log auth secrets in incident telemetry.

ICO primary guidance: [data protection by design and default](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/accountability-and-governance/guide-to-accountability-and-governance/data-protection-by-design-and-by-default), [storage limitation](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-protection-principles/a-guide-to-the-data-protection-principles/storage-limitation/), [international transfer FAQ](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/international-transfers/quick-reference-faqs/). This specification does not claim compliance.

## 9. Provider-independent email architecture

### Interface and message boundaries

Proposed backend interface:

```text
EmailSender.send(message, idempotency_key) -> DeliveryResult

EmailMessage:
  template_key: controlled enum
  recipient: one destination
  locale: optional supported locale
  variables: validated template data
  expires_at: optional link/code deadline
  correlation_id: random request trace ID

DeliveryResult:
  status: accepted | rejected | transient_failure | unknown
  provider_message_id: optional opaque provider ID
  retry_after: optional duration
```

Templates: `verify_email`, `reset_password`, `new_sign_in`, `password_changed`, `identity_linked`, `identity_unlinked`, `totp_enabled`, `totp_disabled`, `recovery_code_used`, `recovery_codes_regenerated`, `session_revoked`, and later `application_reminder` / `job_alert`. Security messages are essential service messages and are not controlled by marketing preferences. Job alerts/reminders require separate preference/consent or lawful-basis policy and unsubscribe controls.

### Resend Free as a candidate

At the 26 Nov 2026 research check, Resend pricing listed a free tier of 3,000 emails/month and 100/day, with 30-day retention; it requires a verified sending domain. Resend documents idempotency keys on email send and webhooks for delivered/bounced events. Reverify plan/quota, card requirement, automatic overage settings, account eligibility, DPA, region and domain cost before use: [pricing](https://resend.com/pricing), [verified domains](https://resend.com/docs/dashboard/domains/introduction), [idempotency](https://resend.com/changelog/idempotency-keys), [webhooks](https://resend.com/docs/webhooks/introduction), [DPA](https://resend.com/legal/dpa).

No package/account/configuration is selected now. Candidate environment names (placeholder names only; do not add them to settings until a future task): `EMAIL_PROVIDER`, `EMAIL_FROM`, `RESEND_API_KEY`, `PUBLIC_APP_URL`, `EMAIL_REPLY_TO`. Credentials remain server-side in the ignored local environment or approved deployment secret store. Development and production use separate provider credentials, domains, callback URLs and allowlists. Never put a credential in a Next.js `NEXT_PUBLIC_*` variable.

### Delivery, retry and quota behavior

- Render templates server-side from an allowlisted template key and validated variables; escape HTML, include text alternative, avoid sensitive profile content.
- Link tokens are random, purpose-bound, expire, and are stored hashed in SQL Server. The email sender receives plaintext only for the single send operation. Never include tokens/codes in logs, delivery metadata fields, analytics, or support dashboards.
- Generate deterministic per-challenge idempotency key (for example challenge ID + template version). Resend currently documents idempotency; adapter must use it. For a provider without idempotency, retry only explicit transient failures; for timeout/unknown-delivery, do not blindly send many duplicates. Permit a throttled user resend of the same valid challenge or issue a new challenge and invalidate the old one.
- Use bounded retry for `429`/`5xx`/network failure with jitter and `Retry-After`, capped by challenge expiry; never retry permanent recipient rejection. If notification sends are asynchronous later, design a SQL Server outbox in a separate approved schema step; do not add a Redis/PostgreSQL queue. Do not put plaintext OTP/token in an outbox.
- Record only sanitized delivery state, provider message ID, template key and timestamps if a product/operations need is approved. Verify provider webhooks with signature, deduplicate event ID, map bounce/suppression, and never process webhook body as trusted user input.
- On hard bounce or suppression, stop repeated sends and show a safe alternate path; never reveal account existence. A change-email flow requires current authentication and verification of the new address.
- On quota exhaustion, return safe retry-later for verification/reset actions, leave account in pending state, allow a carefully throttled resend later, and stop nonessential alerts first. Do not enable automatic paid upgrades, overages or paid fallback. Emit a sanitized operations alert.
- Automated tests use an in-memory fake `EmailSender` that captures messages only in test process memory. Never call a live provider in ordinary automated tests. Manual provider verification uses a verified test inbox and explicit user approval.

## 10. Proposed API contract

Versioned route prefix shown for planning: `/api/v1`. All state-changing browser routes require CSRF protection and exact Origin checking. Every protected route derives `user_id` from FastAPI session context. Error body is a stable generic code/message; no stack trace, token or provider details.

| Method / route | Authentication / reauth | Purpose | Success | Expected errors / rate limit |
|---|---|---|---|---|
| `POST /api/v1/auth/register` | Public | Create pending password account and issue verification message | `202 {"message":"If registration can continue, check your email."}` | `400 invalid_request`, generic duplicate response, `429`; strict per-account/source limit |
| `POST /api/v1/auth/email/verify` | Public with one-time token | Consume verification token and activate account | `204` | `400 invalid_or_expired`, `409 already_consumed`, `429`; attempt and source limits |
| `POST /api/v1/auth/email/verification/resend` | Public, no account disclosure | Resend/new verification challenge | Generic `202` | `429`; per address/source and daily ceiling |
| `POST /api/v1/auth/login` | Public | Password login; creates session or starts TOTP challenge | `204` + cookie; or `202` challenge state | Generic `401 invalid_credentials`, `403 verification_required` or `202` next step; `429` progressive throttle |
| `POST /api/v1/auth/2fa/challenge` | Pre-auth challenge cookie/handle | Verify TOTP or recovery code for the pending login | `204` + full session cookie | `400 invalid_challenge`, generic `401 invalid_code`, `410 expired`, `429`; per challenge/account/source |
| `POST /api/v1/auth/logout` | Current session | Revoke current server row and clear cookie | `204` | Idempotent `204`; CSRF check |
| `GET /api/v1/auth/session` | Current session if present | Safe UI auth state, no token material | `200` safe DTO or `401` | `429` only if abusive; no-store |
| `GET /api/v1/auth/oauth/{provider}/start` | Public sign-in or authenticated/recent reauth when `intent=link` | Create state/nonce/PKCE transaction and redirect to Google/Microsoft | `302` provider URL; sets short-lived transaction cookie | `400 unsupported_provider`, `429`; link intent rate-limited; no open redirect |
| `GET /api/v1/auth/oauth/{provider}/callback` | Public callback plus valid transaction; linking also requires same active session | Verify code/claims; sign in or complete identity link | `303` to fixed frontend route + session cookie only for sign-in | `400 invalid_state`, `401 provider_auth_failed`, `409 identity_already_linked`, `429`; generic details |
| `POST /api/v1/auth/password-reset/request` | Public | Start reset for local-password account | Generic `202` | `429`; same response for existing/non-existing account |
| `POST /api/v1/auth/password-reset/complete` | Public one-time token | Replace password and revoke sessions | `204` | `400 invalid/expired token or policy`, `429`; single-use |
| `POST /api/v1/auth/password/change` | Current session + recent password/TOTP reauth | Change local password | `204`, cookie cleared/reissued per policy | `401 reauth_required`, `400 policy`, `429`; revoke other sessions and notify |
| `POST /api/v1/auth/2fa/totp/enrollment` | Verified current session + recent reauth | Create pending TOTP secret and return one-time provisioning URI/QR payload | `201` setup response, no activated state | `401 reauth_required`, `409 already_enabled`, `429`; no-store response |
| `POST /api/v1/auth/2fa/totp/enrollment/confirm` | Current session + pending factor | Verify initial code; activate factor and generate codes | `200` one-time recovery-code display | `400 invalid_code`, `410 expired`, `429`; attempt cap |
| `POST /api/v1/auth/2fa/totp/disable` | Current session + recent password and TOTP/recovery policy | Disable factor and revoke recovery codes/sessions | `204` | `401 reauth_required`, `409 last recovery policy`, `429`; notify |
| `POST /api/v1/auth/2fa/recovery-codes/regenerate` | Current session + recent reauth and fresh TOTP (or approved recovery flow) | Replace current set | `200` plaintext new codes once | `401 reauth_required`, `429`; old set invalidated atomically |
| `GET /api/v1/auth/sessions` | Current session | List caller's active sessions with coarse device summary/last activity | `200 [{session_id,current,created_at,last_seen_at,expires_at,device_summary}]` | `401`, `429`; owner-scoped, no-store |
| `DELETE /api/v1/auth/sessions/{session_id}` | Current session + recent reauth for other devices | Revoke one owned session | `204` | `404` if not caller-owned, `401`, `429`; notify if security policy requires |
| `POST /api/v1/auth/sessions/revoke-all` | Current session + recent reauth | Revoke all sessions including current; clear cookie | `204` | `401 reauth_required`, `429`; no cache |
| `GET /api/v1/auth/identities` | Current session | List caller's linked methods, safe provider labels and dates | `200 [{identity_id,provider,linked_at,last_used_at}]` | `401`, `429`; omit provider tokens/email unless needed |
| `DELETE /api/v1/auth/identities/{identity_id}` | Current session + recent reauth + explicit confirmation | Unlink provider identity if another valid primary remains | `204` | `404` non-owned, `409 last_method`, `401`, `429`; notify, revoke/rotate sessions |

Potential response DTOs above are illustrative. Do not expose SQL row shapes. `GET /oauth/{provider}/callback` can use a single fixed callback path; route matching/provider transaction must be validated server-side. Do not return OAuth access/refresh/ID tokens to the browser. If an OAuth flow cannot set the final cookie through BFF safely, revise the callback design before coding.

## 11. Test strategy and acceptance matrix

No tests are run or created in this documentation step. Implementation tests must use SQL Server for DB integration or mocks/fakes for unit/provider calls; never SQLite or PostgreSQL.

| Area | Unit tests | SQL Server/API integration | Security test | Manual provider check |
|---|---|---|---|---|
| Registration/verification | Normalization, password policy/hash, token generation/expiry | New pending user, verify once, status/verified timestamp commit | Duplicate account enumeration, expired/reused token, CSRF, rate limits | Email delivered to verified test inbox; link expiry behavior |
| Duplicate registration | Stable generic response mapping | Unique email constraint race | Compare status/body/timing signals for existing/non-existing accounts | N/A |
| Login/failures | Argon2 verify, dummy hash, policy | Success, pending, disabled, sessions | User enumeration, brute force, throttling across API workers | N/A |
| Password reset/change | Token hash, expiry, session invalidation | Reset consumes once and revokes all sessions | Unknown address response, expired/replay, CSRF, abuse | Email sender failure/bounce/quota |
| Google OAuth | State/nonce/issuer/aud/JWKS verifier with fixtures | Callback creates/loads identity exactly once | Invalid state, replay, wrong aud/issuer/signature/nonce, link collision | Personal Google account; Google Workspace; unverified external-domain address behavior |
| Microsoft OAuth | `common` issuer/tenant/claim validation fixtures | Callback and account/identity mapping | Wrong tenant/issuer/aud, forged email, missing subject, replay | Personal MSA + work/school Entra test account and app audience |
| Linking/unlinking | Existing/new identity decision table | Unique provider subject collision; last-method transaction | Cross-account link state, unverified matching-email merge, last identity removal, concurrent unlink | Link Google and Microsoft to one existing account; notification |
| TOTP enrollment/login | RFC 6238 vectors, time-step/replay logic, encryption wrapper | Pending/verified factor, challenge consumes once | Invalid/replayed code, concurrent replay, attempt cap, no plaintext in DB/log | Multiple authenticator apps and clock drift |
| Recovery codes | RNG/hash/atomic consume/regeneration | One use succeeds; reuse fails; old generation invalid | Parallel reuse race, guessing limits, support bypass forbidden | User saves once and recovers authenticator-lost session |
| Sessions | Expiry/revocation predicates | List, individual revoke, revoke-all, account-owner scoping | Cookie fixation/hijack simulation, altered session IDs, expiry, no localStorage | Browser cookie attributes and logout behavior |
| Cross-user access | Authorization policy unit tests | Two-user fixtures and FK constraints | Change user ID, resource ID, identity/session ID directly via HTTP; zero data leak | Direct API request independent of UI |
| CSRF/XSS | CSRF token/origin policy, sanitizer behavior | Mutating request without token rejected | Cross-site form/fetch and stored/reflected XSS payloads | Browser devtools inspect headers/cookies only; do not expose secrets |
| Rate limits | Fixed-window/progressive logic | SQL Server atomic counter across workers/restarts | Burst login/OTP/reset/email; ensure no account lockout DoS | Provider quota cap behavior |
| Account deletion | Purge planning, retry/idempotence | Delete children, detach receipt, delete account; rollback injection | Access impossible after deletion; no retained live secret | Verify identity provider/email provider retention/deletion operations |
| Email delivery | Fake provider acceptance/failures/idempotency | Persist challenge independently of send; sanitized delivery results | No token in logs; provider webhook signature/deduplication | Resend domain/DNS, send, bounce, quota exhausted; no auto-bill |

### Test categories

- **Unit:** claim validation helpers, policy, password hash verification, TOTP vectors, recovery-code consume, normalizers, email templates, provider adapter mapping. Mock time and keys; no live OAuth/email/AI.
- **Integration:** FastAPI routes, SQLAlchemy unit-of-work/transaction behavior, composite FKs/unique constraints, session revocation, deletion sequence, email fake. Use a dedicated SQL Server test database and never point integration tests at production or `master`.
- **Security:** automated adversarial tests above, dependency/static checks, code review, secret scanning, log-redaction checks and independent penetration assessment before public release.
- **Manual OAuth/provider verification:** use approved test accounts and dev app registrations, inspect issuer/audience/redirect/cookie behavior, verify Microsoft consumer plus work/school, and test email deliverability/quota. Do not expose secret values in report output.
- **Pre-release acceptance:** security sign-off; no critical/high unresolved auth findings; all account takeover, CSRF, IDOR, replay and revocation cases pass; restore/deletion behavior documented; provider contracts, costs, DPA and environment settings reviewed; public deployment separately approved.

## 12. Safe implementation sequence

Each item is a separate Codex task with its own user approval and review. Names below are anticipated file areas, not files to create now. Dependencies are selected only during the named step after Python 3.14 compatibility, licence, zero-cost and security checks. Never bundle the whole auth system into one change.

| Milestone | Scope | Expected files (future) | Dependencies | Tests | Security acceptance / evidence |
|---|---|---|---|---|---|
| 0. Approve spec and threat model | Resolve topology, cookie/origins, policy defaults, provider ownership, data retention and schema decisions; no runtime auth | This specification; later ADR/schema review only if approved | None | Review checklist only | User approves decisions; open assumptions tracked; no implementation implied |
| 1. Auth database design/migration | Approve minimal tables and composite constraints; SQL Server migration strategy | `backend/app/db/models/auth*.py`, migration config/scripts, docs | SQLAlchemy-compatible SQL Server migration tool chosen after licence/security review | SQL Server schema integration tests | Unique identity, tenant FKs, protected columns, down/rollback plan, no credentials in schema |
| 2. Auth configuration and security primitives | Add settings, password hash adapter, crypto/key interface, cookie/CSRF policies, rate-limit adapter interface; no public routes | `backend/app/core/config.py`, `backend/app/auth/*`, tests | Pick maintained Argon2/OIDC/crypto dependencies after compatibility review | Unit tests for crypto wrapper/policies; config tests | Secrets external; key rotation plan; never logs secret; Python 3.14 support PASS |
| 3. Session and verified-email foundation | Session create/validate/revoke; register, verification, login/logout; fake email adapter | `backend/app/auth/*`, routers, schemas, repository/service, tests | FastAPI/SQLAlchemy existing stack; email interface only | SQL Server/API integration; session/CSRF/rate-limit tests | Unverified users denied protected API; revocation immediate; generic responses |
| 4. Provider-neutral email adapter | Resend candidate adapter, templates, bounded retry and provider event webhook | `backend/app/email/*`, config template, tests, setup docs | Provider SDK or HTTP client selected for Python 3.14; no paid upgrade | Fake adapter, idempotency/retry/bounce/quota tests; manual test inbox separately | Token redaction, no automatic billing, domain/DPA/quota evidence |
| 5. Password reset and change | Generic reset request, single-use token, session revoke and security notice | Auth routes/services/schemas/tests | Existing/new vetted hash and email adapter | API/SQL Server reset/reuse/expiry tests | Enumeration, CSRF, session revocation and notification checks pass |
| 6. Google OIDC | Login flow only, no linking yet; validated identity mapping | OAuth routes/client/provider config, tests/docs | Maintained OIDC/JWT library selected and pinned | Claims fixtures and callback integration; manual Google dev app | State/nonce/PKCE, signature/JWKS, issuer/aud/exp, exact redirect verified |
| 7. Microsoft OIDC | Personal + work/school via `common`; tenant claim validation | Same provider boundary/config/tests | Same reviewed OIDC dependency | Unit tenant cases + manual MSA/Entra sign-ins | App registration audience, issuer/subject validation and email policy PASS |
| 8. Identity link/unlink and security page API | Explicit add/remove, last-method protection, user notifications | Identity service/routes and later Next.js UI; no fake UI links | Existing auth/OIDC | SQL race/uniqueness and API authorization tests | Cannot merge via email; cannot remove last method; reauth proven server-side |
| 9. TOTP and recovery codes | Enrollment, encrypted secret, challenge, recovery code management | MFA service/routes/models/tests; later Security UI | TOTP library, reviewed AEAD/key store | RFC vectors, SQL Server integration, replay/concurrency/rate tests | No plaintext secrets, replay fails, one-time codes, safe recovery/revoke-all |
| 10. Session management UX/API | List device summaries, revoke one/all, notifications | Session routes and Next.js security settings page | No new datastore | Browser/API tests for cookie/proxy/session handling | Backend owner checks; HttpOnly/Secure cookie; session changes revoke as planned |
| 11. Deletion, hardening and pre-release review | Account deletion, vendor erasure, monitoring, penetration/security review | Deletion workflow, runbooks, docs, relevant tests | No paid tool unless separately approved | Full pre-release suite and SQL Server restore/deletion verification | External legal/security review; no high-risk findings; deployment approval separate |

Do not implement a milestone merely because its files are listed. Keep the project on D:, use SQL Server (not SQLite/PostgreSQL) for relational tests, preserve the ten-agent architecture, and wait for approval between milestones.

## 13. Confirmed working design decisions

These are confirmed as the user's requested working direction for this specification, not implemented facts:

- FastAPI is the one authentication and session authority.
- Microsoft SQL Server is the one Rolestep application database; existing SQLAlchemy remains.
- Next.js/TypeScript is the frontend and should use the recommended BFF pattern unless a later review approves direct-to-API cookies.
- Include email/password, Google, and Microsoft personal plus work/school sign-in.
- Require verified email before protected feature access.
- Optional TOTP and recovery codes are included in the intended design; email OTP 2FA and UK SMS are deferred.
- Sessions are server-side and individually revocable.
- Email sending is provider-independent; Resend Free is a candidate only.
- Deployment is deferred; no external submission, application or AI agent behavior is changed.
- All ten planned agents stay unchanged.

## 14. Unresolved decisions, assumptions and review risks

### Technical/provider verification

- Confirm Python 3.14 compatibility for selected password, OIDC/JWT, TOTP, AEAD and Resend HTTP/SDK libraries; no package installation or compatibility test occurred in this task.
- Confirm Google client registration and current Google OIDC validation library behavior.
- Confirm Microsoft `common` registration supports consumer + organization accounts for the planned redirect/platform, how `iss` template validation is implemented, and how invited guest/personal MSA cases map.
- Verify that Microsoft email claims are not trusted as verified ownership; decide how to collect/verify a Rolestep contact email for OAuth-only users.
- Confirm Resend free plan availability, daily/monthly quota, card/verification requirements, idempotency window, retention, DPA, sender domain cost, bounce webhooks and no-overage configuration on the day of setup.
- Confirm whether WorkOS/Clerk or any hosted identity provider is reconsidered; current recommendation is self-managed by FastAPI, so provider-specific limitations differ.
- Decide key-encryption management/rotation/recovery for TOTP secrets in local Windows development and future production.
- Decide session lifetimes, password policy, TOTP parameters/attempt policy, challenge lifetimes, supported device display, rate thresholds and retention after threat review.
- Decide whether to add the conditional `auth_rate_limit_buckets` table or use a verified shared ingress limiter without introducing a paid service/second database.
- Decide whether reliable asynchronous email delivery is needed. The first pass proposes bounded provider-idempotent retries; a durable outbox would need a separately approved SQL Server table/design.

### Privacy, legal and operational review

- Determine purpose-specific lawful bases, notices, retention, user-right handling, vendor DPAs/subprocessors, international-transfer mechanism and transfer risk assessment.
- Determine support/admin access and security-notification policy; decide whether `audit_events` is justified, who can read it, and how long events stay.
- Ensure email provider logs, user deletion, backups and downstream vendor retention are understood and accurately disclosed.
- Commission qualified security review before public accounts and legal/privacy review before real UK job-seeker data is processed.
- Strict GBP 0 means SMS remains deferred; free mail quotas can change or be exhausted. Hosting and domain cost estimates are not part of this spec.

### Important limits

- This is a design specification, not proof of secure implementation.
- A Next.js BFF reduces browser-origin complexity but can still be vulnerable to XSS, CSRF, SSRF/misrouting, cache leakage or insecure proxy headers if implemented incorrectly.
- TOTP and recovery codes reduce certain risks but do not eliminate phishing, compromised devices, email takeover, insider access, database compromise or provider compromise.
- Email is not a strong independent second factor if the same mailbox controls password recovery. Email OTP as 2FA is therefore deferred.
- A valid Microsoft or Google token proves a provider identity under validated claims; it does not automatically prove ownership of a previously registered Rolestep account.

## 15. Official references checked

Official documents were consulted on **26 November 2026** for the design statements below. Re-check at implementation.

### Existing Rolestep/vendor research

- [Authentication architecture evaluation](AUTHENTICATION_ARCHITECTURE_EVALUATION.md)
- [Approved database schema proposal](../database/DATABASE_SCHEMA_DESIGN.md)
- [FastAPI security and password hashing guidance](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/)
- [Resend pricing](https://resend.com/pricing)
- [Resend verified sending domains](https://resend.com/docs/dashboard/domains/introduction)
- [Resend idempotency keys](https://resend.com/changelog/idempotency-keys)
- [Resend webhook events](https://resend.com/docs/webhooks/introduction)
- [Resend DPA](https://resend.com/legal/dpa)

### Google

- [Google OIDC sign-in and server-side ID token validation](https://developers.google.com/identity/openid-connect/openid-connect)
- [Google OIDC ID token claims (`sub`, `email_verified`, `nonce`, `iss`, `aud`, `exp`)](https://developers.google.com/identity/openid-connect/reference)
- [Google backend authentication guidance](https://developers.google.com/identity/sign-in/web/backend-auth)

### Microsoft

- [OIDC protocol and `common`/`organizations`/`consumers` authorities](https://learn.microsoft.com/en-us/entra/identity-platform/v2-protocols-oidc)
- [Microsoft ID token claims reference](https://learn.microsoft.com/en-us/entra/identity-platform/id-token-claims-reference)
- [Microsoft claim validation (audience, tenant, subject, actor)](https://learn.microsoft.com/en-us/entra/identity-platform/claims-validation)
- [Microsoft supported identity/account types](https://learn.microsoft.com/en-us/security/zero-trust/develop/identity-supported-account-types)

### Security and privacy

- [OWASP Authentication](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet)
- [OWASP Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet)
- [OWASP Password Storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet)
- [OWASP MFA](https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet)
- [OWASP Forgot Password](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet)
- [OWASP CSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet)
- [OWASP XSS Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet)
- [OWASP REST Security](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet)
- [ICO data protection by design/default](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/accountability-and-governance/guide-to-accountability-and-governance/data-protection-by-design-and-by-default)
- [ICO storage limitation](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-protection-principles/a-guide-to-the-data-protection-principles/storage-limitation)
- [ICO international transfers FAQ](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/international-transfers/quick-reference-faqs)

## Scope confirmation

Only this specification is created. It is a proposal. No source code, existing schema design file, requirements file, environment variable, `.env` file, SQL Server object, migration, service, deployment or Git history is changed. No authentication provider or email service is selected for implementation by this document.
