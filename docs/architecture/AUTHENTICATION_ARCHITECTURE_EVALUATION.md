# Rolestep Authentication Architecture Evaluation

**Status:** Research recommendation; no provider or design is approved for implementation.
**Research checked:** 26 November 2026 (Europe/London). Provider plans, prices, features, and terms change; re-check before integration.
**Scope:** Authentication, account recovery, two-factor authentication (2FA), sessions, and transactional email for the planned Rolestep application.

> This is an engineering evaluation, not legal advice or a UK GDPR compliance certification. A provider's certifications, DPA, or free plan do not by themselves make Rolestep compliant or secure.

## 1. Executive summary

No reviewed option meets every requested authentication feature, the SQL Server-only architecture, UK SMS, and a strict zero-cost production budget at once.

**Recommended direction for a later approved implementation step:** keep the account and application record in SQL Server and make FastAPI the authentication authority, using established, maintained security libraries and narrowly scoped provider integrations for Google and Microsoft. Use server-side, revocable sessions and a separately replaceable email-delivery adapter. Do not build authentication until the session, recovery, MFA and threat-model acceptance criteria are agreed and independently reviewed. This has no license charge, but it is the option with the greatest engineering and security responsibility. UK SMS cannot be promised at £0.

For early low-volume transactional mail, **Resend Free** is the most straightforward candidate among the services reviewed: its current published allowance is 3,000 emails/month and 100/day, with transactional messages to arbitrary recipients. It requires a verified domain. This is a capped free tier, not a promise of perpetual free service or production capacity. Brevo Free is a reasonable alternative at 300 emails/day and includes transactional email, but its free messages carry Brevo branding. Cloudflare Email Service Free is suitable for testing to verified addresses only; arbitrary user recipients require Workers Paid.

**WorkOS AuthKit** is the strongest managed-auth option for low integration effort and has a generous free user-management allowance. It can verify email, support password and social sign-in, and provide AuthKit TOTP MFA. It does not currently meet the entire requested set: its documented SMS MFA is US-only; email codes are not a second factor; recovery-code support and end-user unlinking were not established in the reviewed docs; and the hosted MFA policy may not meet the desired optional per-user 2FA behavior without a custom flow. Do not select it until those requirements are resolved.

The database design document already proposes `user_accounts`, but intentionally leaves authentication method, identity mapping and session persistence unresolved. Later design work should add provider-identity mapping and session/recovery structures only if required by the chosen model. No current authentication functionality exists.

## 2. Existing project architecture findings

Inspected `AGENTS.md`, `README.md`, `backend/main.py`, `backend/app/core/config.py`, `backend/app/db/connection.py`, `backend/requirements.txt`, and `docs/database/DATABASE_SCHEMA_DESIGN.md`.

- Planned frontend: Next.js App Router and TypeScript; **not present yet**.
- Existing backend: Python/FastAPI, with `/`, `/health` and `/health/database`. No login, account, protected user-data routes, authentication middleware, or authorization dependency was found.
- Existing database: SQL Server through SQLAlchemy 2.x, `pyodbc`, and ODBC Driver 18. The configured local endpoint is `tcp:127.0.0.1,1434`, and the current default database is `master`.
- `get_db_session` is the existing request-scoped session dependency. No user models or SQLAlchemy authentication models exist.
- Existing runtime dependencies include FastAPI, Uvicorn, SQLAlchemy, `pyodbc`, Pydantic, LangGraph and Pydantic Settings. No reviewed provider SDK, password-hashing package, or email client is declared.
- The approved database proposal identifies `user_accounts` and discusses optional authentication identity/session design, but does not yet provide an approved authentication schema. Its 28 tables and relationships remain a proposal, not live database objects.
- The ten planned agents and their responsibilities are out of scope here and remain unchanged. No agents are implemented.
- `backend/.env.example` currently documents app settings only. No actual `.env` file was read. No secret values were inspected or reproduced.

The `/health/database` endpoint tests connectivity only; it does not establish that any caller is authenticated or authorized.

## 3. Provider comparison

“Unverified” means the official documentation reviewed for this report did not establish the precise required behavior. It must not be treated as supported.

| Option | Login and account methods | 2FA, email OTP and recovery | Microsoft and linking | Sessions / FastAPI / SQL Server | Current free-tier and fit |
|---|---|---|---|---|---|
| **WorkOS AuthKit** | Email/password, Google and Microsoft social login; email verification; password reset. | Hosted MFA is authenticator-app TOTP. Magic/email codes are sign-in or verification, not a second factor. SMS MFA API is US-only. End-user recovery codes and optional per-user MFA control: **Unverified** in reviewed docs. | Personal Microsoft is default. Work/school can be enabled for AuthKit by request, with customer credentials and extra verification. Auto-links credentials when WorkOS can verify inbox ownership. User-driven unlink and last-method protection: **Unverified**. | Official Python SDK supports Python 3.10+; validates/uses AuthKit sessions. WorkOS owns identity records; Rolestep business data can remain in SQL Server. Session list/revoke APIs exist. | WorkOS lists AuthKit as free through 1M monthly active users, staging free, then $2,500/month per additional 1M; custom domain is $99/month. Strong managed starting point, but documented feature gaps prevent unconditional recommendation. [Pricing](https://workos.com/pricing), [Python SDK](https://workos.com/docs/sdks/python), [MFA](https://workos.com/docs/authkit/mfa) |
| **Auth.js (NextAuth)** | Google and Microsoft Entra providers; email magic-link/code provider; Credentials can accept password credentials but password storage, reset and rate limiting are application work. | No built-in TOTP or email-as-second-factor workflow established. Email provider is passwordless sign-in, not second factor. Recovery codes require custom implementation. | Entra `common` endpoint can be configured for personal and organizational accounts subject to the app registration. Auth.js disables risky automatic linking by default; linking while already authenticated is supported conceptually. Unlink/last-method enforcement requires app and adapter logic. | Excellent Next.js fit; **not a FastAPI identity/session solution** by itself. FastAPI would need a carefully designed trusted BFF/token boundary. Auth.js allows custom data adapters, but no first-party SQL Server adapter was identified in the reviewed adapter list; use of a separate Node ORM/adapter complicates the current Python/SQLAlchemy direction. | Open source and no Auth.js service fee. Email sender, domain, hosting and any SQL Server-compatible adapter are separate. Good UI-side library if a BFF is chosen, but not the simplest shared Next.js/FastAPI auth authority. [Auth.js adapters](https://authjs.dev/reference/core/adapters), [Credentials](https://authjs.dev/getting-started/authentication/credentials), [Microsoft Entra](https://authjs.dev/reference/core/providers/microsoft-entra-id) |
| **Clerk** | Email/password, email codes, Google and Microsoft social login. | TOTP, SMS and backup codes are documented MFA methods. Email code sign-in does not equal email OTP as an MFA factor. MFA is not included for production use in the current free Hobby plan; use in development is free. | Microsoft `common` audience supports personal, work and school accounts. Clerk automatically attempts to link verified matching addresses and includes additional checks for unverified cases. End-user removal controls and last-method behavior require review in the actual Account Portal/API. | Managed sessions, device/session revocation and a Python backend JWT verification path are available. Application data can remain in SQL Server, with identity maintained at Clerk. | Current pricing page shows Free Hobby at 50,000 retained users/app, up to three social connections, and MFA not included; Pro begins at $25/month USD, before international SMS charges. Free is insufficient for production MFA. Clerk states data is hosted on US infrastructure; assess DPA and transfers. [Pricing](https://clerk.com/pricing), [MFA and sign-in methods](https://clerk.com/docs/guides/configure/auth-strategies/sign-up-sign-in-options), [Microsoft](https://clerk.com/docs/guides/configure/auth-strategies/social-connections/microsoft), [sessions](https://clerk.com/docs/guides/secure/session-options), [security/data region](https://clerk.com/security) |
| **Supabase Auth** | Password, email code, Google and Azure/Microsoft sign-in are documented. | TOTP and phone MFA are documented. Authenticator recovery codes are documented. Email OTP is not listed as a second factor; email codes are an authentication method. Phone MFA needs an SMS provider and the advanced phone MFA feature has a separate charge. | Azure’s `common` tenant generally supports personal and organizational accounts, subject to the Microsoft app registration. Provider identity is managed within Supabase Auth. | Good client SDK experience and JWT-based assurance claims; global sign-out is supported. Auth stores users in the Supabase project's **PostgreSQL `auth` schema**. This conflicts with Rolestep’s SQL Server-only instruction, even if business data were kept in SQL Server. | Free tier currently includes 50,000 MAUs, but does not remove the Postgres architecture conflict. Pro is a paid plan; phone MFA currently lists $75/month for the first project, plus SMS-provider charges. Not recommended for Rolestep. [Pricing](https://supabase.com/pricing), [Auth architecture](https://supabase.com/docs/guides/auth/architecture), [MFA](https://supabase.com/docs/guides/auth/auth-mfa), [Microsoft](https://supabase.com/docs/guides/auth/social-sign-in/auth-azure), [phone MFA pricing](https://supabase.com/docs/guides/platform/manage-your-usage/advanced-mfa-phone) |
| **Self-managed FastAPI authentication** | Can support email/password, Google OAuth and Microsoft OAuth, but every flow must be designed, implemented and maintained by Rolestep. | TOTP, a carefully implemented email second factor and single-use recovery codes are technically feasible. They are not supplied automatically by FastAPI. | Can enforce account linking only after recent reauthentication and explicit user action, bind provider `issuer` + `subject`, avoid email-only merging, and prevent unlinking the last viable method. Microsoft `common` requires correct app registration and claim validation. | Best direct fit with existing FastAPI, SQLAlchemy and SQL Server. Full control over session listing, device metadata, revocation, roles and application-user mapping. Also carries the greatest security and maintenance burden. | No authentication vendor license fee. Production hosting, domain, email and SMS remain separate. Appropriate only with security-focused review, testing, monitoring and documented recovery procedures before public use. [FastAPI password/JWT guidance](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/) |

### Provider conclusions

- Supabase Auth is excluded because its project authentication directory is stored in PostgreSQL, contrary to Rolestep’s explicit SQL Server-only rule. Calling SQL Server the “business database” would still introduce a second user database.
- Auth.js is a frontend/framework library rather than a complete identity provider. It can be part of a Next.js BFF design, but a single, verifiable identity/session boundary shared with FastAPI would need custom integration.
- Clerk offers the broadest documented end-user session and recovery interface among the managed providers evaluated, but the required production MFA moves it off the free plan.
- WorkOS is the most plausible managed zero-subscription-cost candidate, but its precise fit for optional MFA, end-user unlinking and recovery codes is incomplete or unverified. Its MFA backend token behavior also needs careful handling.
- Self-managed FastAPI best preserves the existing database and backend architecture. It is not a “free and easy” implementation: security engineering and operating costs remain real even when licenses are £0.

## 4. Detailed 2FA comparison

| Method | WorkOS AuthKit | Auth.js | Clerk | Supabase Auth | Self-managed FastAPI |
|---|---|---|---|---|---|
| Authenticator app TOTP | **Yes**, hosted AuthKit TOTP; session-bound MFA evidence in backend JWT is not available by default. | **No built-in workflow established**; custom implementation. | **Yes**; production requires paid plan. | **Yes**; MFA API and JWT assurance level available. | Feasible; enroll/challenge/verify and step-up policy must be implemented and tested. |
| Email OTP as second factor | **No documented support.** Email verification/Magic Auth is not the same. | **No built-in second factor.** Email provider is passwordless sign-in. | **No documented MFA email factor.** Email code is sign-in. | **No documented email second-factor provider.** TOTP and phone are the listed MFA factors. | Feasible, but email mailbox compromise and the weaker independence of “email password reset + email second factor” must be considered. |
| SMS as second factor / UK | WorkOS MFA SMS is **US numbers only**. | Custom integration and paid SMS provider required. | SMS factor supported; default country allowlist is US/Canada. UK allowlist/availability and rate must be explicitly confirmed. International SMS is market-priced. | Phone MFA is supported but an external SMS provider is needed; current hosted Advanced MFA Phone add-on is $75/month for the first project plus SMS fees. | Technically feasible with an SMS provider; country coverage, sender registration, delivery and per-message price are separate. No zero-cost UK capacity is established. |
| Recovery codes | Not established by reviewed AuthKit docs; mark **Unverified**. | Custom. | Backup codes are documented on paid Pro, not current free Hobby. | End-user recovery-code APIs are documented, but currently require enabling an experimental client option. | Feasible: random one-time codes, store only keyed/slow hashes as appropriate, show once, rate-limit, audit minimally and allow regeneration with invalidation. |
| Optional per-user enable/disable | Hosted policy exposes required MFA; individual opt-in/opt-out support needs verification/custom flow. | Custom. | User-configurable MFA is documented, subject to paid plan in production. | Enrollment API supports app-defined optional/required policy. | Fully controlled but all controls and safety checks are Rolestep responsibility. |

**Important:** email verification codes and passwordless email sign-in do not satisfy the requested “email OTP as a second authentication factor” requirement. The reports reviewed for WorkOS, Auth.js, Clerk and Supabase do not establish that feature. Treat it as unsupported unless a provider explicitly documents and demonstrates a separate second-factor flow.

## 5. UK SMS availability and cost

| Candidate | UK number support | Cost implication | Finding |
|---|---|---|---|
| WorkOS MFA API | **No**; documented phone numbers are US-only. | No UK SMS price to estimate. | Does not meet UK SMS 2FA. [WorkOS MFA API](https://workos.com/docs/reference/mfa) |
| Clerk | SMS countries are controlled by an allowlist; US/Canada are enabled by default. Pricing says international SMS is market rate. The exact UK availability and current UK unit rate are **Unverified** in the reviewed official pages. | Clerk production MFA also requires Pro, currently from $25/month USD; SMS charges are additional/variable. | Do not assume UK SMS can be enabled for £0. Confirm current allowlist and written UK price before approval. [Clerk pricing](https://clerk.com/pricing), [SMS allowlist guidance](https://clerk.com/docs/js-frontend/reference/types/phone-number) |
| Supabase | Phone MFA can use a configured provider such as Twilio, MessageBird, Vonage or another supported option. UK delivery depends on provider and number/sender rules. | $75/month USD advanced MFA phone add-on for the first project, plus provider’s SMS fees; not zero-budget. | Technically possible but fails SQL Server-only constraint. [Supabase phone MFA charges](https://supabase.com/docs/guides/platform/manage-your-usage/advanced-mfa-phone), [phone sign-in/provider setup](https://supabase.com/docs/guides/auth/phone-login) |
| Brevo SMS as custom sender | UK is in the documented supported SMS destination list. | SMS credits must be purchased; cost varies by destination country and message length. There is no free SMS plan. | UK delivery is available but not £0. A separate OTP sender needs anti-abuse controls, cost alerts, consent and a current UK price quote. [Brevo SMS countries/pricing](https://help.brevo.com/hc/en-us/articles/208717449-Supported-countries-and-pricing-for-SMS-messages) |
| Self-managed | Depends on selected SMS vendor. | Pay-per-message or a paid monthly service is typical; no specific £0 guaranteed allowance was verified. | For the strict budget, offer TOTP and email-based recovery first. Keep SMS out of the release until budget approval. |

## 6. Email delivery comparison

Email delivery should be behind an interface independent of authentication: e.g. `send_security_email(template, recipient, variables)` with provider-specific adapters, idempotency/correlation IDs, safe logs, retry policy, bounce/suppression handling and provider webhook verification. Store only the minimum delivery metadata needed; never log OTPs or reset tokens. Domain registration and DNS administration can incur costs even when a sender's plan is free.

| Service | Free allowance / paid price checked | Domain, DNS and protocol | Failure/retry and limits | Assessment |
|---|---|---|---|---|
| **Cloudflare Email Service** | Free sends only to verified destinations. Workers Paid starts at **$5 USD/month** and Email Sending currently includes 3,000/month, then $0.35 per 1,000; verified recipients remain free. | Cloudflare DNS and an onboarded domain required; MX bounce handling and SPF, DKIM and DMARC records; REST API, Workers binding or SMTP. | Current docs describe account limits and rejected sends; application must track API/SMTP outcomes and retry transient failures safely. | Great for controlled testing; **not general-user email on free plan**. Paid Workers is at least $5/month before domain costs. [Email pricing](https://developers.cloudflare.com/email-service/platform/pricing/), [send setup](https://developers.cloudflare.com/email-service/get-started/send-emails/), [limits](https://developers.cloudflare.com/email-service/platform/limits/), [Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/) |
| **Resend** | Free: **3,000/month, 100/day**. Pro: **$20 USD/month for 50,000/month**; paid plan overages may be enabled, so keep them disabled for a hard £0 ceiling. | Requires a verified domain that Rolestep owns. Supports REST API and SMTP; sender authentication includes SPF/DKIM/DMARC; domain region choices exist, but region selection is distinct from a promise that all stored/processed data stays in that region. | Webhooks report delivered, bounced and other events, with retry/replay support; application should use idempotent notification jobs and stop/requeue policy. Free event/log retention is 30 days. | Best low-volume transactional candidate if Rolestep already has a domain and can stay within 100/day and 3,000/month. Pricing states transactional messages can go to arbitrary addresses. [Pricing](https://resend.com/pricing), [verified domains](https://resend.com/docs/dashboard/domains/introduction), [webhooks](https://resend.com/docs/webhooks/introduction), [DPA](https://resend.com/legal/dpa) |
| **Brevo** | Free: **300/day**, up to 100,000 stored contacts; Starter currently from **$9 USD/month** for 5,000 sends/month. Free mail includes “Sent with Brevo” branding. | Sending domain/sender verification required. Transactional email supported via HTTPS API and SMTP; configure sender authentication records as instructed during domain setup. | Transactional mail beyond daily limit is held in a retry queue up to 1,000 messages; further sends are not delivered. App must monitor webhook/event status and queue/retry appropriately. | Strong free quota for an early MVP and UK SMS country support (paid credits). More all-in-one contact/marketing capabilities mean keep authentication email data minimal and review DPA/subprocessors before use. [Pricing and limits](https://help.brevo.com/hc/en-us/articles/208589409-About-Brevo-s-pricing-plans), [free limits](https://help.brevo.com/hc/en-us/articles/208580669-FAQs-What-are-the-limits-of-the-Free-plan), [transactional API](https://developers.brevo.com/docs/send-a-transactional-email) |

### Email feature coverage

All three can send transactional messages that Rolestep can use for account verification, password reset, 2FA email codes (if separately implemented), security notifications, account notifications, application reminders and job alerts—subject to provider terms, domain setup, quotas and acceptable-use rules. Job alerts are higher-volume and may exceed free limits; keep them opt-in, batched, unsubscribe-capable and separate from essential security email.

Cloudflare is not a free production solution for arbitrary recipients. Resend and Brevo currently document free plans that permit transactional recipient delivery within plan limits. Their quotas are hard capacity limits for the GBP 0 objective: disable overage/autopay, stop nonessential mail when capped, and never use an unapproved paid fallback.

WorkOS can use a custom email provider, including Resend and Cloudflare. It can also emit events for custom email handling. This keeps email transport more independent, but introduces WorkOS webhooks/API events, provider credentials in WorkOS configuration and additional failure paths. Brevo is not among the listed built-in WorkOS custom provider choices in the reviewed documentation; whether WorkOS will support it is **Unverified**. [WorkOS custom email providers](https://workos.com/docs/authkit/custom-email-providers), [WorkOS custom emails](https://workos.com/docs/authkit/custom-emails)

## 7. Account linking and Microsoft account support

### Account linking

Never merge based on an unverified matching email. Use the provider's stable identity (`issuer` + `subject`/provider account ID) as the external identity key. For a link initiated from an existing account, require a current authenticated session, recent reauthentication, OAuth `state`/PKCE/nonce validation, and proof of the new provider account. Show the method being linked, notify the account, and record a minimal event. For unlinking, reauthenticate, verify that another working sign-in/recovery method remains, and prevent removal of the final usable method. A verified email match alone should not let a new identity take over an existing Rolestep account.

- WorkOS documents automatic identity linking when it can prove control of the email inbox. That is safer than unverified email matching, but it does not establish a user-facing link/unlink manager or “cannot unlink last method” control. Mark those requirements **Unverified** until demonstrated. [WorkOS identity linking](https://workos.com/docs/authkit/identity-linking)
- Auth.js does not automatically link OAuth users to an existing account by default; its docs call automatic email-based linking dangerous unless the provider's email verification is trusted. Linking/unlinking and SQL persistence still need adapter/app implementation. [Auth.js provider security](https://authjs.dev/reference/core/providers)
- Clerk automatic linking uses email match and verification checks, including safeguards around unverified local addresses. A product-specific review is still needed for unlink behavior and last-method protection. [Clerk account linking](https://clerk.com/docs/guides/configure/auth-strategies/social-connections/account-linking)
- Supabase identity linking works within its own Auth directory. Its built-in PostgreSQL dependency makes it unsuitable for this product's current constraint.

### Microsoft accounts

- **WorkOS:** personal accounts are the default. Work/school accounts can be enabled for AuthKit through WorkOS support, with the app registration configured for both audiences and email verification considered. This is not an automatic default. [WorkOS Microsoft OAuth](https://workos.com/docs/integrations/microsoft-oauth)
- **Clerk:** documented `common` audience supports personal, work and school accounts; app registration and nOAuth protections must be configured. [Clerk Microsoft connection](https://clerk.com/docs/guides/configure/auth-strategies/social-connections/microsoft)
- **Supabase:** defaults to Microsoft `common`, with provider app-registration constraints determining eligible account types. [Supabase Azure login](https://supabase.com/docs/guides/auth/social-sign-in/auth-azure)
- **Auth.js:** the Microsoft Entra provider supports configurable tenant endpoints; configure and test `common` with a suitable app registration and validate both account types. No test was performed for Rolestep.
- **Self-managed:** use a reviewed OAuth/OIDC library and Microsoft-supported endpoints/claim rules. A provider email claim is not by itself sufficient proof to link to an existing Rolestep account.

## 8. Session and recovery-code analysis

The desired Security & Sign-in page requires a data source that can list active sessions and revoke one or all sessions. It should show a privacy-conscious device label, approximate last activity, and creation/expiry, while minimizing or expiring IP/user-agent data.

- WorkOS documents session-list and session-revoke APIs. Its AuthKit access token does not carry built-in `amr`, `acr`, or a session-bound MFA-completion claim. For sensitive actions, the API cannot infer a specific session completed MFA merely from an enrolled factor; this needs a controlled step-up flow. [WorkOS sessions](https://workos.com/docs/authkit/sessions), [session API](https://workos.com/docs/reference/authkit/session), [WorkOS MFA limitations](https://workos.com/docs/authkit/mfa)
- Clerk exposes session management and individual session revocation. [Clerk session options](https://clerk.com/docs/guides/secure/session-options), [revoke session API](https://clerk.com/docs/reference/backend/sessions/revoke-session)
- Supabase supports local/other/global sign-out; the inspected docs do not establish an end-user interface listing device sessions with the required device/last-activity detail. That UI may need custom persistence. Its end-user recovery-code API is documented but experimental. [Supabase sign-out](https://supabase.com/docs/guides/auth/signout), [recovery-code generation](https://supabase.com/docs/reference/javascript/auth-mfa-recovery-codes-generate)
- Auth.js can use JWT cookies or database sessions. Database sessions can be deleted; stateless JWT revocation and “show every device” require additional state or short expiry and still need an explicit security design. [Auth.js session strategies](https://authjs.dev/concepts/session-strategies)
- For self-managed sessions, use random opaque session secrets in secure `HttpOnly`, `Secure`, appropriately `SameSite` cookies and store only a verifier/hash in SQL Server. Implement idle and absolute expiry, rotation after login/privilege changes, single-session and all-session revocation, and reauthentication after password/recovery/2FA changes. OWASP recommends cookie-only session exchange, TLS, secure cookie attributes, server-enforced expiry and session renewal. [OWASP Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet)

Recovery codes should be generated with a cryptographically secure random generator, shown once, stored only as non-reversible verifiers, single-use, rate-limited, invalidated on regeneration, and never logged or emailed. The product must offer a secure recovery route if all factors are lost; support staff must not bypass it by email matching alone.

## 9. Recommended Next.js / FastAPI / SQL Server architecture

### Preferred zero-subscription-cost direction (subject to security review)

1. **One identity authority:** FastAPI owns the authentication flows and verified `user_id` resolution. Use maintained OAuth/OIDC and password-hashing/session libraries rather than writing cryptographic primitives.
2. **One product account store:** `user_accounts` remains the Rolestep user root in SQL Server. Provider identities are associated through stable provider/issuer/subject values. Do not make email the identity primary key and do not create a second user database.
3. **Browser boundary:** prefer a same-origin Next.js server-side BFF/proxy for browser-to-API traffic, or use a deliberately designed same-site cookie arrangement with strict CORS and CSRF controls. Avoid storing bearer/refresh tokens in `localStorage`. The exact local-development and deployment cookie topology must be designed before implementation.
4. **Backend validation:** FastAPI validates session on every protected request, resolves the session to the SQL Server account, checks account/email-verification state, checks authorization server-side, and scopes every query by authenticated `user_id`. Client-supplied user IDs are not proof of ownership.
5. **OAuth:** Google and Microsoft use authorization code flow with PKCE, unpredictable `state`, `nonce`, exact redirect URI allowlists, issuer/audience/signature/expiry validation, and no excess scopes. Map verified sign-in to the existing account only through a signed-in explicit linking flow or an otherwise proven identity policy.
6. **Password:** if local email/password is retained, hash with Argon2id (or a reviewed current recommendation), use generic responses for unknown account/password, use a dummy hash for timing consistency, and rate-limit sign-in/reset/verification/MFA endpoints. Never store reversible passwords.
7. **Verification/recovery:** use expiring one-time tokens; persist only hashes/verifiers; make them single-use and invalidate on completion. Require verification before protected app routes. Recovery and 2FA resets trigger user notification and revoke existing sessions.
8. **Sessions:** use server-side opaque sessions in SQL Server to support the requested session dashboard, individual/all-device revoke and invalidation after security changes. Do not put personal data or roles in a long-lived unsigned client state.
9. **Email:** separate `EmailSender` interface and queue/outbox from the auth domain logic. Reuse Resend or Brevo for verification, reset, OTP and security notices; support Cloudflare as a later provider only if paid/free-recipient requirements change. Stop noncritical notifications at quota; never upgrade automatically.
10. **Roles and agent permissions:** FastAPI authorizes all roles/scopes. A future agent request receives only minimum structured user context, bounded by explicit consent; no agent gains application-submit permission without a separate user confirmation. The ten-agent architecture does not change.

The Next.js frontend may call FastAPI directly with the designed secure cookie and CSRF controls. A BFF is recommended to simplify same-origin cookie handling, but it must not make Next.js the second independent user/session authority. Choose exactly one session issuer and document how FastAPI validates it.

### Managed-provider alternative

If minimizing implementation risk/time outweighs a fully SQL Server-owned identity store, revisit WorkOS AuthKit. WorkOS stores authentication identities, while Rolestep still stores profile and career data in SQL Server. Before approval, prove optional user-controlled MFA, recovery-code support, linking/unlinking with last-method protection, user-facing session controls, UK SMS expectations, and a written data-transfer assessment. A provider user ID can map to `user_accounts` as an external identity reference; it is not a reason to duplicate career data in the provider.

## 10. SQL Server compatibility and proposed schema changes

No schema changes were made. The approved schema proposal should be updated only in a separate reviewed step after the auth choice is approved.

Likely additions or decisions:

| Proposed table/field group | Purpose | Decision status |
|---|---|---|
| `auth_identities` | Map a Rolestep `user_id` to `provider_key`, issuer/tenant, stable subject, verified metadata and link timestamps; unique provider+issuer+subject; composite tenant FK. Store no provider access token unless a feature explicitly needs one. | Likely for Google/Microsoft and/or external AuthKit; name and provider fields require approval. |
| `user_sessions` | Opaque session verifier hash, `user_id`, created/last_seen/idle/absolute expiry, revocation timestamps/reason and minimized device metadata; supports per-session and all-session sign-out. | Needed if self-managed auth and a user-facing session list are retained. Avoid storing raw bearer tokens. |
| `user_mfa_factors` | Factor type, encrypted TOTP secret or provider factor reference, lifecycle, verification time and optional label. | Needed only if FastAPI owns 2FA. Encrypt TOTP secrets with a key outside SQL Server. |
| `recovery_code_verifiers` | One-way verifiers for generated one-time recovery codes, used/created timestamps and generation set. | Needed only if the chosen provider does not provide the required codes. A keyed HMAC may be appropriate for high-entropy random codes; store the HMAC key outside SQL Server and rotate with a defined plan. |
| `auth_verification_challenges` | Hashed, single-use, expiring email verification/password reset/email-OTP challenges, purpose and attempt count. | Needed only if self-managed; never store raw OTP/reset token. Consider one-purpose rows and retention. |
| `security_events` | Minimal event types/time/actor for link, unlink, password, MFA, recovery and session changes. | Use existing conditional `audit_events` proposal only if product/security need is demonstrated. Do not duplicate security logs without a retention/access purpose. |

The proposal's `user_accounts` fields should be revisited: whether `password_hash` is present/nullable depends on a mixed external/local identity model. Never put secrets, raw refresh tokens, plaintext OTPs, password reset tokens or TOTP secrets in ordinary columns. Add composite foreign keys for tenant safety; implement account deletion explicitly, detaching the minimal deletion receipt as already proposed. Keep the existing 10-agent definitions unchanged.

## 11. UK GDPR and security assessment

### Security controls required before real accounts

- Use TLS throughout; secure, `HttpOnly`, `Secure`, `SameSite` cookies; appropriate CSRF defense for cookie-authenticated mutations; strict CORS if browser calls cross-origin.
- Protect OAuth state, nonce, PKCE verifier, redirect URI allowlists and token signature/audience/issuer/expiry checks. Never link based on unverified email.
- Implement password hashing with a maintained password-hashing library, breached/common password checks if available at £0, constant-shape failures, login throttling and recovery throttling. Do not expose whether an email address exists.
- Require recent reauthentication for password change, email change, linking/unlinking, MFA reset/disable, recovery-code regeneration, and session revoke-all. Enforce the “one working sign-in/recovery method remains” rule server-side.
- Apply brute-force controls at IP and account/challenge levels. Rate limit OTP sends and guesses. For any paid SMS, set a strict provider spend cap and country allowlist.
- Log security event type, result, correlation and minimal account reference; never passwords, OTPs, bearer/refresh tokens, recovery codes, authorization headers or CV content. Limit access and retention.
- Revoke sessions after password reset/change, provider unlink, account recovery, MFA reset/disable or suspicious compromise. Notify the verified address and explain the event; do not include secrets in notification emails.
- Use least-privilege SQL Server credentials, encrypted SQL connections with certificate validation in production, encrypted backups, and scoped repository queries. Current local `TrustServerCertificate=True` is a development setting, not a production TLS posture.
- Test cross-user access, account linking/takeover cases, reset token expiry/reuse, OTP brute force, CSRF, session rotation/revocation and account deletion. Use SQL Server or mocks; no SQLite/PostgreSQL test databases.

These align with OWASP's authentication and session guidance: reauthenticate before sensitive changes; use unguessable server-managed sessions, protected cookies, TLS, expiry and revocation. [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet), [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet)

### UK GDPR considerations

Rolestep must decide controller purposes, lawful bases, notices, retention periods, data-subject rights, processor contracts, incident response, and whether a DPIA or other assessment is appropriate. Collect only the identity information needed to operate authentication. Do not send CV, job-search or career-profile content to identity/email providers. Keep email delivery payloads short and avoid using authentication-email providers as marketing contact stores.

Review current DPAs, subprocessors, support access, hosting/processing locations, deletion and backup rules, incident notice, and international-transfer mechanism before onboarding real users. For example, WorkOS's DPA authorizes transfers including UK-to-US and refers to SCCs; Clerk says its data is hosted on US infrastructure; Supabase lets a project choose a region but documents that data may be processed outside it for limited categories. A region label alone is not a compliance guarantee. ICO guidance treats remote access by an overseas organization as potentially a restricted transfer and says to assess the transfer mechanism and risks. [WorkOS DPA](https://workos.com/legal/data-processing-addendum), [Clerk security/data region](https://clerk.com/security), [Supabase regions](https://supabase.com/docs/guides/platform/regions), [ICO international-transfer FAQ](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/international-transfers/quick-reference-faqs/)

Use documented purpose-based retention and erase/anonymize when no longer needed. A user account deletion flow must include provider identities, sessions, reset/MFA challenges, recovery codes, security events where applicable, email provider logs where controllable, backups and support exports. [ICO storage limitation](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-protection-principles/a-guide-to-the-data-protection-principles/storage-limitation/), [ICO data protection by design](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/accountability-and-governance/guide-to-accountability-and-governance/data-protection-by-design-and-by-default)

## 12. Development and production cost estimates

Prices below are current official plan prices found on 26 November 2026. USD values are left as USD because no same-day GBP/USD exchange rate was included; taxes, currency conversion, domain registration, hosting, and any account-specific restrictions may add cost. Production deployment is deferred.

| Path | Development estimate | Production estimate / limits |
|---|---:|---|
| Self-managed FastAPI + SQL Server + Resend Free | **£0 service subscription** if using current local tools and an already owned/verified domain; Resend free plan is $0. Engineering/security review is not priced. | **£0 provider subscription** only within 3,000/month and 100/day, with an owned domain and already funded hosting. At 50,000/month Resend Pro is $20/month. Hosting, domain and SMS are excluded/unknown. |
| Self-managed FastAPI + Brevo Free | **£0 service subscription**; domain required. | **£0 email subscription** within 300/day (transactional retry queue up to 1,000); Brevo Starter begins $9/month USD, currently 5,000 sends/month. SMS credits cost extra. Hosting/domain excluded. |
| WorkOS AuthKit + default/custom email | Staging is free. AuthKit is listed $0 up to 1M MAU; verified custom auth subdomain is available without a fee, but an own custom domain is $99/month. | AuthKit $0 up to 1M MAU, then $2,500/month per additional 1M. To remain at £0, use the free domain, avoid paid custom domains, and verify the currently available AuthKit email allowances/limits. External email sender still costs according to provider limits. |
| Clerk | Development mode is free; current Hobby allowance is 50,000 retained users/app. | Production MFA needs Clerk Pro from $25/month USD; international SMS is market-priced. So complete production MFA is **not £0** under the stated plan. |
| Supabase Auth | Free plan lists 50,000 MAU but SQL Server constraint is violated. | Pro plan and phone MFA cost extra; phone MFA add-on lists $75/month plus SMS. Not a valid Rolestep architecture. |
| Cloudflare Email Service | £0 for verified destination testing; domain must use Cloudflare DNS. | Workers Paid minimum $5/month USD; 3,000 email sending/month included then $0.35/1,000. Not a £0 arbitrary-user sender. |

**Cost conclusion:** development can be kept at a nominal **£0 in service fees** using self-managed local development, Resend/Brevo Free, and an already-owned domain. A real public service also needs an operating host and domain; those prices have not been selected or verified. UK SMS is not budgeted and cannot be guaranteed free. Do not enable automatic billing, overages or paid fallback.

## 13. Risks, limitations and unresolved decisions

1. The requested feature set has no proven zero-cost managed provider that satisfies all conditions. Decide whether UK SMS is a hard launch requirement or can be deferred in favor of TOTP.
2. Decide self-managed identity versus external identity provider. Self-managed preserves SQL Server ownership but needs higher assurance and much more engineering.
3. If WorkOS is revisited, obtain written confirmation/demonstration for optional MFA, end-user account link/unlink, last-method enforcement, recovery codes, user-facing session management and Microsoft work/school enablement.
4. If Clerk is revisited, budget for production MFA and confirm UK SMS unit cost, allowlist, data terms and account-link/unlink UX.
5. Auth.js uses Next.js as an authentication runtime; choose a single authority boundary so FastAPI does not accept unverified frontend claims or require a second user/session store.
6. Decide email sender, domain ownership, data-region constraints, acceptance/retry/suppression behavior, security templates, notification preferences, and how quotas stop gracefully.
7. Decide whether local password authentication is necessary if Google and Microsoft OAuth are offered; every extra recovery path increases attack surface.
8. Clarify whether “email OTP second factor” remains a hard requirement. It is not documented as a second factor by evaluated providers and is weaker if the same mailbox enables account recovery.
9. Define session retention, device details, IP handling, session idle/absolute lifetimes, notification triggers and revocation behavior.
10. Review provider subprocessors, UK transfer safeguards, security evidence and deletion behavior before real candidate data is processed.
11. Authentication database changes need a separate schema review; this report does not approve adding any tables.
12. The report does not verify any provider account, billing setup, test credentials, deliverability, SDK compatibility in the current Python 3.14 venv, or Microsoft app registration. Those require separate authorized verification.

## 14. Final recommendation

**Recommended architecture:** FastAPI-managed account/session authority in Microsoft SQL Server, with provider identities for Google and Microsoft, secure local email/password only if explicitly required, TOTP MFA, single-use recovery codes, and revocable server-side sessions. Make email transport replaceable; use Resend Free for an early constrained test/MVP or Brevo Free if its daily limit and branding are acceptable. Defer SMS 2FA until a specific UK provider and paid budget are approved.

This recommendation is conditional: do not expose public registration or process real CVs until authentication is independently reviewed and tested. If the project instead chooses managed authentication for reduced build risk, WorkOS AuthKit is the first candidate to investigate further because of the free user allowance and Python SDK—but it is not approved here, and the documented/unverified gaps above must be addressed first. Do not use Supabase Auth while SQL Server remains the only permitted application database.

## 15. Official sources and research date

All provider/source pages were checked on **26 November 2026**. These links are primary vendor, project or regulator documentation wherever available.

### WorkOS

- [Pricing](https://workos.com/pricing)
- [AuthKit MFA](https://workos.com/docs/authkit/mfa)
- [Identity linking](https://workos.com/docs/authkit/identity-linking)
- [Microsoft OAuth and work/school setup](https://workos.com/docs/integrations/microsoft-oauth)
- [Sessions and token validation](https://workos.com/docs/authkit/sessions)
- [Session list/revocation API](https://workos.com/docs/reference/authkit/session)
- [Python SDK](https://workos.com/docs/sdks/python)
- [Custom email providers](https://workos.com/docs/authkit/custom-email-providers)
- [Custom emails](https://workos.com/docs/authkit/custom-emails)
- [DPA](https://workos.com/legal/data-processing-addendum)

### Auth.js / NextAuth

- [Getting started and authentication methods](https://authjs.dev/getting-started)
- [Credentials provider and implementation responsibilities](https://authjs.dev/getting-started/authentication/credentials)
- [Adapters, account and session data model](https://authjs.dev/reference/core/adapters)
- [Account-linking safety](https://authjs.dev/reference/core/providers)
- [Microsoft Entra provider](https://authjs.dev/reference/core/providers/microsoft-entra-id)
- [Session strategies](https://authjs.dev/concepts/session-strategies)
- [Third-party backend integration](https://authjs.dev/guides/integrating-third-party-backends)

### Clerk

- [Pricing](https://clerk.com/pricing)
- [Sign-in methods and MFA](https://clerk.com/docs/guides/configure/auth-strategies/sign-up-sign-in-options)
- [Microsoft Entra connection](https://clerk.com/docs/guides/configure/auth-strategies/social-connections/microsoft)
- [OAuth account linking](https://clerk.com/docs/guides/configure/auth-strategies/social-connections/account-linking)
- [Session settings and revocation](https://clerk.com/docs/guides/secure/session-options)
- [SMS country allowlist behavior](https://clerk.com/docs/js-frontend/reference/types/phone-number)
- [Security, data hosting and transfers](https://clerk.com/security)
- [DPA](https://clerk.com/legal/dpa)

### Supabase

- [Pricing](https://supabase.com/pricing)
- [Auth architecture and Postgres user store](https://supabase.com/docs/guides/auth/architecture)
- [MFA methods](https://supabase.com/docs/guides/auth/auth-mfa)
- [TOTP MFA](https://supabase.com/docs/guides/auth/auth-mfa/totp)
- [Microsoft Azure sign-in](https://supabase.com/docs/guides/auth/social-sign-in/auth-azure)
- [Sign-out/session revocation](https://supabase.com/docs/guides/auth/signout)
- [Advanced MFA Phone pricing](https://supabase.com/docs/guides/platform/manage-your-usage/advanced-mfa-phone)
- [Regions and data location](https://supabase.com/docs/guides/platform/regions)
- [Data residency and transfers FAQ](https://supabase.com/legal/privacy-resources/data-residency-and-transfers-faq)

### Email services

- [Cloudflare Email Service pricing](https://developers.cloudflare.com/email-service/platform/pricing/)
- [Cloudflare send setup and DNS records](https://developers.cloudflare.com/email-service/get-started/send-emails/)
- [Cloudflare sending limits](https://developers.cloudflare.com/email-service/platform/limits/)
- [Cloudflare Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/)
- [Resend pricing](https://resend.com/pricing)
- [Resend verified domains](https://resend.com/docs/dashboard/domains/introduction)
- [Resend webhooks](https://resend.com/docs/webhooks/introduction)
- [Resend DPA](https://resend.com/legal/dpa)
- [Brevo pricing and free transactional email](https://help.brevo.com/hc/en-us/articles/208589409-About-Brevo-s-pricing-plans)
- [Brevo Free daily limit and transactional retry queue](https://help.brevo.com/hc/en-us/articles/208580669-FAQs-What-are-the-limits-of-the-Free-plan)
- [Brevo transactional email API](https://developers.brevo.com/docs/send-a-transactional-email)
- [Brevo UK SMS support and variable credit pricing](https://help.brevo.com/hc/en-us/articles/208717449-Supported-countries-and-pricing-for-SMS-messages)

### Security and UK data protection

- [FastAPI OAuth2/JWT and password-hashing guidance](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/)
- [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet)
- [ICO international-transfer FAQs](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/international-transfers/quick-reference-faqs/)
- [ICO UK IDTA and Addendum guidance](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/international-transfers/appropriate-safeguards/what-are-standard-data-protection-clauses-the-uk-idta-and-the-addendum/)
- [ICO storage limitation](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-protection-principles/a-guide-to-the-data-protection-principles/storage-limitation/)
- [ICO data protection by design and default](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/accountability-and-governance/guide-to-accountability-and-governance/data-protection-by-design-and-by-default)

## Decision table

| Decision item | Evaluation result |
|---|---|
| Recommended authentication provider/authority | **Self-managed FastAPI auth in SQL Server**, conditional on security review; WorkOS AuthKit is a managed alternative requiring more feature verification. |
| Recommended email delivery provider | **Resend Free** for a low-volume, capped MVP if an owned verified domain is available; Brevo Free is an alternative. |
| Email OTP as a second factor | **Not established/supported by evaluated provider docs.** Custom implementation is possible but needs risk review; email verification/passwordless login is not equivalent. |
| UK SMS 2FA | **No guaranteed £0 option verified.** WorkOS MFA is US-only; Clerk UK availability/rate unverified and SMS is extra; Supabase phone MFA has a monthly add-on plus SMS costs. |
| Microsoft personal accounts | Supported/configurable by WorkOS, Clerk, Supabase and Microsoft Entra OAuth integrations, subject to correct app setup. |
| Microsoft work/school accounts | WorkOS requires support enablement for AuthKit; Clerk documents `common`; Supabase/Auth.js/self-managed depend on Microsoft app registration and endpoint configuration. |
| Recovery codes | Clerk documents backup codes on paid production plan; Supabase documents end-user recovery-code APIs behind an experimental option; WorkOS is unverified; Auth.js/self-managed require custom implementation. |
| Development service cost | **£0 nominal** using local existing tooling and free tiers; excludes domain if not already owned, any required SMS, and engineering/security review. |
| Production service cost | **Potentially £0 only within free email/provider limits and with already funded hosting/domain.** Not a complete deployment estimate. Clerk production MFA starts at $25/month; Cloudflare arbitrary-recipient email needs at least $5/month Workers Paid; SMS is additional. |
| Requirements unresolved or not met at £0 | UK SMS pricing/availability, email OTP MFA, confirmed WorkOS recovery and end-user unlink controls, owned domain/hosting cost, authentication provider choice, retention/data-transfer review. |

## Scope confirmation

This report is an evaluation only. It does not select a provider for implementation, change the approved database design, create SQL objects or migrations, modify backend/frontend code, install packages, change configuration, start/stop services, or alter the ten-agent architecture.
