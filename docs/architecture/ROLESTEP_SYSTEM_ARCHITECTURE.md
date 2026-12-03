# Rolestep System Architecture

## 1. Document information

| Field | Value |
|---|---|
| Product | Rolestep (project identifier: ROLSTEP) |
| Purpose | Describe a reviewable target architecture and separate it from the verified implementation. |
| Architecture status | Proposed target architecture; not all components are implemented. |
| Version | 1.0 |
| Last updated | 2 December 2026 |
| Scope | Product application, its delivery pipeline, security/privacy boundaries, and implementation status. |
| Audience | Product owner, developers, reviewers, and future operations/security contributors. |

This document records a proposed architecture from repository evidence available on the date above. It is not authorization to implement every proposed component, a production-readiness statement, or a UK GDPR compliance claim. `AGENTS.md` remains the authoritative instruction file. When this document and implementation disagree, verify the current code and update this status rather than treating the proposal as proof of implementation.

## 2. Product overview

Rolestep is planned as a profession-independent career and job-seeking platform for people across professions, industries, countries, locations, experience levels, education levels, and career stages. Users provide their own preferences; the product must not restrict them to hardcoded occupational categories.

Planned capabilities include candidate profile management; CV analysis, improvement, and creation; cover-letter generation; job discovery and job-description analysis; evidence-based matching; skills-gap analysis; employer research; application preparation and supported browser-based completion; application tracking; interview preparation; career planning and development; learning recommendations; and offer evaluation. Vacancy sources, dates, candidate evidence, and model-generated analysis should remain distinguishable. The product must not fabricate vacancies, candidate qualifications, employer facts, or outcomes.

The current repository contains a FastAPI foundation, SQL Server connection support, a database health endpoint, and a partially accepted registration/email-verification sprint. The Next.js application, user login/session handling, product workspaces, agents, provider integrations, application automation, CI workflows, and deployment are not present. The status table in section 23 gives evidence and remaining work.

## 3. Architecture principles

- Preserve exactly the ten specialist agents and their established names and responsibilities.
- Use one FastAPI backend and one Microsoft SQL Server application database.
- Copilot and Manual modes call the same backend and shared application services; do not duplicate business logic or authorization.
- LangGraph is the planned primary orchestrator for specialist-agent workflows. It is not the security authority.
- FastAPI is the authority for authentication, authorization, ownership checks, validation, business rules, and consequential actions.
- Playwright is the planned browser automation tool, not an agent or orchestrator.
- Require explicit, application-specific human approval before external job-application submission. Bind approval to an immutable application version or content hash and validate it server-side immediately before submission.
- Apply privacy and security by design, minimize personal data, and define purpose, access, retention, and deletion before collecting it.
- Maintain a strict GBP 0 development budget. Treat Google Gemini and OpenRouter as provider candidates only; verify current free-tier, privacy, and terms before integration. Do not use paid fallbacks or automatic billing.
- Develop incrementally in reviewable, explicitly approved steps. Keep the implementation maintainable and accessible, and avoid duplicate logic and unnecessary infrastructure.
- Keep the frontend responsive and accessible. Use the approved dark product identity; keep technical architecture diagrams light and readable.

## 4. High-level system architecture

The following diagram shows the intended system boundary. It is a target design: frontend, services, orchestration, agents, browser automation, integrations, and CI/CD are not all implemented. GitHub Actions is a delivery-time system, not a runtime component.

```mermaid
flowchart LR
    User[Job seeker]

    subgraph UI[User interface]
        Next[Next.js App Router<br/>TypeScript and Tailwind]
        Manual[Manual feature workspaces]
        Copilot[Copilot interaction]
        Manual --> Next
        Copilot --> Next
    end

    subgraph API[Backend and security boundary]
        FastAPI[FastAPI REST API<br/>authentication, authorization, validation]
        Shared[Shared application services]
        Approval[Application approval service]
        FastAPI --> Shared
        FastAPI --> Approval
    end

    subgraph Orchestration[Agent orchestration]
        LG[LangGraph central orchestrator]
        Agents[Exactly ten specialist agents]
        LG --> Agents
    end

    subgraph Automation[Browser automation]
        PW[Playwright controlled workflow]
    end

    subgraph Data[Persistence]
        SQL[(Microsoft SQL Server)]
    end

    subgraph External[External providers and integrations]
        AI[Provider adapter<br/>Gemini/OpenRouter candidates]
        Employers[Supported employer sites/APIs]
        Mail[Email delivery adapter<br/>provider undecided]
    end

    subgraph Delivery[Delivery-time systems]
        Actions[GitHub Actions<br/>planned CI/CD]
        Hosting[Hosting provider undecided]
    end

    User --> Next
    Next -->|HTTPS REST requests| FastAPI
    Shared -->|authorized agent task| LG
    LG -->|structured state and validated result| Shared
    Shared --> SQL
    Approval --> SQL
    Shared --> PW
    PW --> Employers
    LG --> AI
    FastAPI --> Mail
    Actions -. tests and controlled release .-> Hosting
```

The logical trust direction is user interface → FastAPI → authorized services. Browser checks, agent output, and external content are untrusted inputs. FastAPI performs authorization and validates any action that changes user data or submits an application. SQL Server is the only application database; do not add SQLite or PostgreSQL for development or tests.

## 5. Frontend architecture

### Target design

The planned frontend uses Next.js App Router, TypeScript, and Tailwind CSS. Shared layouts provide consistent navigation and accessible responsive behavior. The public route plan is `/`, `/features`, `/how-it-works`, `/about`, `/pricing`, `/login`, and `/signup`. Authenticated product routes are to be planned separately. Internal navigation uses Next.js `Link`; direct route access and browser history should work.

Authenticated areas are expected to include a Copilot workspace, direct Manual feature workspaces, task progress, results and sources, authentication interfaces, and application review/approval screens. Forms and workspaces need clear loading, empty, error, cancellation, and uncertain-outcome states. The UI must communicate evidence and uncertainty and must not imply that a planned feature is available when it is not.

The frontend may guide a user and display action state, but it is not trusted to enforce permissions, ownership, approval validity, or consequential actions. These are checked by FastAPI on every relevant request.

### Visual identity and accessibility

- Primary background: `#080808`; primary text: `#FFFFFF`; secondary text: accessible grey such as `#A3A3A3`.
- Deep Cosmos `#46583D` is reserved for button hover feedback. Deep Sage `#4B5D46` is reserved for button active/click feedback. Green is not a static accent, background, or decoration.
- Use professional, minimalist typography, matte surfaces, restrained shadows, clear spacing, and responsive layouts. Do not use neon, glow, colourful gradients, or colored shadows.
- Support keyboard use, visible focus, semantic labels, screen readers, accessible contrast, reduced motion, and usable mobile layouts.
- Use appropriately licensed assets and meaningful alt text. Do not copy WorkID branding or assets.
- Architecture diagrams in this document use a light presentation for readability; that does not change the dark product interface.

## 6. Backend architecture

### Target responsibility

Python and FastAPI provide a REST API. FastAPI owns authentication and authorization decisions, resolves the authenticated `user_id`, checks ownership on every user-owned resource, validates input and agent output, applies business rules, and enforces application approvals. SQLAlchemy with `pyodbc` and Microsoft's ODBC Driver connects only to Microsoft SQL Server. Request-scoped database sessions are provided by the existing `get_db_session` dependency.

Planned backend responsibilities include authentication/session boundaries; candidate and vacancy services; orchestration entry points; workflow status; application review and approval; browser automation control; external integration adapters; rate limits; sanitized errors; and minimal audit events. These are architecture responsibilities, not claims that such modules currently exist. Do not infer routes or modules from this design.

### Verified current backend

Inspected `backend/main.py`, `backend/app/core/config.py`, `backend/app/db/connection.py`, `backend/app/auth/`, `backend/migrations/`, `backend/tests/`, and `backend/requirements.txt`. Current routes are `GET /`, `GET /health`, `GET /health/database`, `POST /api/v1/auth/register`, and `POST /api/v1/auth/email/verify`. Registration and verification use repository/service abstractions and an email sender interface whose current implementation is unconfigured. The authentication models are `user_accounts` and `auth_verification_challenges`; the migration is guarded against `master`.

The local settings point to `tcp:127.0.0.1,1434`, ODBC Driver 18, Windows Authentication, and a default database setting of `master`. Recorded SQL Server pre-login verification failed, so the migration has not been applied. Do not apply it to `master`. `/health/database` runs a read-only `SELECT 1` through the shared session dependency; a successful health route does not prove that users are authenticated or authorized.

Authentication implementation is partial: login, sessions/cookies, authorization dependencies for user-owned features, password reset, account deletion, OAuth, MFA, rate limiting, production review, and actual email delivery are not implemented. Existing authentication design specifications are proposals. They describe a possible same-origin Next.js BFF with FastAPI as the sole session authority, local password plus Google/Microsoft OIDC options, optional TOTP, recovery, and revocable server-side sessions; unresolved items and approval requirements remain in those documents. No identity vendor has been selected.

### API behavior and controls

Use typed request/response schemas, explicit route-level authentication policies, tenant-filtered repository access, and generic public errors. Do not return stack traces, secrets, provider payloads, or SQL errors. Rate-limit authentication, expensive workflows, and consequential actions. Treat imported job descriptions, URLs, documents, browser content, and model output as untrusted. Do not fetch user-provided URLs without explicit scope and source/network review.

## 7. Copilot and Manual operating modes

**Copilot mode** is a natural-language interaction. The intended flow interprets a request, asks for missing information, routes an appropriate task through LangGraph, calls shared application services, reports progress, and presents sourced, validated results. Conversation history is retained only for a defined purpose and under user-facing privacy and retention rules. Copilot cannot bypass an approval gate.

**Manual mode** gives direct access to individual product features without requiring Copilot. It uses the same FastAPI endpoints, authorization, business rules, validation, services, database, and audit/retention policies.

```mermaid
flowchart TB
    User[User]
    subgraph UI[Next.js interface]
        C[Copilot mode]
        M[Manual mode]
    end
    API[FastAPI authentication and authorization]
    Services[Shared application services]
    DB[(SQL Server)]
    LG[LangGraph workflows]
    C --> API
    M --> API
    API --> Services
    Services --> DB
    Services -->|agent-supported request| LG
    LG -->|validated result| Services
    User --> C
    User --> M
```

Copilot is an interaction and coordination interface, not an eleventh agent and not a replacement for LangGraph. Services are reusable application logic, not agents. A Manual feature may invoke an agent-supported workflow through the same service boundary, but must not create a second implementation of that business logic.

## 8. Ten specialist agents

These are the only planned agents. They are not implemented. Inputs below are minimum conceptual context; each workflow must minimize fields and enforce user ownership. Outputs must carry evidence/source references and uncertainty where relevant. An agent does not receive permission to perform consequential actions simply because it was selected.

| Agent | Purpose and responsibilities | Typical inputs | Expected outputs | Dependencies and shared services | Human approval |
|---|---|---|---|---|---|
| Career Strategist | Clarify career direction, goals, options, and planning steps without restricting profession. | User-stated goals, preferences, and selected profile evidence. | Options, questions, and editable plan with assumptions stated. | Candidate profile, skills recommendations, validated provider adapter. | User chooses goals; no external action. |
| Candidate Profile Analyst | Organize candidate evidence and identify missing or conflicting profile information. | User profile and selected CV versions/evidence. | Structured evidence inventory, gaps, and clarification requests. | Candidate profile and CV services. | User confirms edits or personal facts. |
| CV and LinkedIn Agent | Suggest evidence-based CV and profile improvements; do not invent experience. | Exact selected CV version, target role/context, user-provided facts. | Proposed edits with source evidence and uncertainty. | CV service, profile service, document processing. | User reviews and saves/publishes any changes. |
| Company Research Agent | Summarize employer facts with sources and dates. | Employer identity and permitted source material. | Sourced findings, dates, and unknowns. | Company research service, approved source/API/browser boundary. | User approves any external action; source terms govern collection. |
| Job Discovery Agent | Find and normalize relevant vacancies against dynamic user preferences. | User preferences and approved vacancy sources. | Dated vacancy records with source/provenance. | Job discovery service, source integrations. | User selects vacancies; no application submission. |
| Job Matching Agent | Compare an exact vacancy snapshot with exact profile/CV evidence. | Immutable vacancy version and selected profile/CV version. | Bounded score/confidence where defined, evidence, gaps, caveats. | Matching service, skill analysis, versioned records. | User interprets the assessment; never fabricate evidence. |
| Application Preparation Agent | Prepare application materials and answers from candidate evidence and vacancy requirements. | Exact vacancy version, CV/profile evidence, user instructions. | Draft documents/answers with evidence and unresolved questions. | Application preparation and CV services. | User reviews all content; separate submission approval remains mandatory. |
| Application Tracking Agent | Help track application stages, dates, and follow-ups. | User-owned application record and user updates. | Status suggestions, reminders, and history entries. | Application tracking service. | User confirms external communications or status changes as needed. |
| Interview Coach | Prepare for a specific interview using known role/employer facts and user evidence. | Interview details, exact vacancy, user-selected evidence. | Practice questions, answer outlines, preparation checklist. | Interview preparation and company research services. | User owns answers and any communication. |
| Offer Evaluation Agent | Help compare user-recorded offer terms and trade-offs. | User-entered offer terms and preferences. | Transparent comparison, questions, and trade-offs. | Offer evaluation service; later-release offer records. | User alone decides; no negotiation or acceptance without explicit approval. |

The orchestrator selects among these ten roles and can invoke none, one, or a sequence as workflow needs require. Shared services and Playwright are capabilities, not agents.

## 9. LangGraph orchestration

LangGraph is the planned central coordinator for agent workflows. A workflow should receive an explicit, typed state containing only the authorized task context and references to versioned records. The coordinator can route conditionally to the existing ten roles, record task progress, validate structured outputs, and return results through shared services. It must not accept arbitrary model text as executable policy or SQL.

Define retry boundaries around idempotent reads and transient provider failures. Do not blindly retry browser submissions or other non-idempotent actions. Use explicit timeouts, bounded retries, cancellation, and sanitized failure codes. A human-in-the-loop interruption can pause a preparation or review workflow and resume only with a valid server-side state and current authorization; it cannot itself satisfy application approval.

Provider clients sit behind a provider-independent interface. Validate schema, evidence references, ranges, provenance, and safety constraints before returning a result. Exhausted free quota or unavailable free service stops the workflow with a clear state; never fall back to a paid model or imitate hosted reasoning locally.

LangGraph does not replace FastAPI authentication, authorization, tenant checks, rate limits, approvals, or business rules. No specific graph implementation or new module is prescribed here.

```mermaid
flowchart LR
    Request[Authorized task request] --> API[FastAPI validation and ownership]
    API --> Service[Shared application service]
    Service --> LG[LangGraph orchestrator]
    LG --> Route{Required specialist?}
    subgraph Specialists[Exactly ten specialist agents]
        CS[Career Strategist]
        CPA[Candidate Profile Analyst]
        CV[CV and LinkedIn Agent]
        CR[Company Research Agent]
        JD[Job Discovery Agent]
        JM[Job Matching Agent]
        AP[Application Preparation Agent]
        AT[Application Tracking Agent]
        IC[Interview Coach]
        OE[Offer Evaluation Agent]
    end
    Route -->|career goals| CS
    Route -->|candidate evidence| CPA
    Route -->|CV and profile| CV
    Route -->|employer facts| CR
    Route -->|vacancy search| JD
    Route -->|fit analysis| JM
    Route -->|application draft| AP
    Route -->|application status| AT
    Route -->|interview preparation| IC
    Route -->|offer comparison| OE
    CS --> Validate[Validate structured result and evidence]
    CPA --> Validate
    CV --> Validate
    CR --> Validate
    JD --> Validate
    JM --> Validate
    AP --> Validate
    AT --> Validate
    IC --> Validate
    OE --> Validate
    Validate --> Service
    Service --> Result[Result and progress to user]
    Validate -->|failure or invalid output| Stop[Sanitized failure; no consequential action]
```

This is workflow logic, not a claim that any graph exists in the repository.

## 10. Shared application services

Services encapsulate validated business rules and data access. Both Copilot workflows and Manual features call the same service boundary. They are not agents and do not make identity or permission decisions independently of FastAPI.

| Planned service | Responsibility |
|---|---|
| Candidate profile | User-owned profile/preferences and evidence references. |
| CV | Document metadata, immutable versions, extraction and review state. |
| Job discovery | Source adapters, normalization, freshness and provenance. |
| Job matching | Version-specific comparison and explainable evidence. |
| Company research | Employer/source facts with source and retrieval date. |
| Application preparation | Draft documents and answer sets tied to exact inputs. |
| Application automation | Controlled interaction with supported sites through Playwright. |
| Application tracking | User-owned application status, dates, and follow-ups. |
| Interview preparation | Interview records and preparation plans. |
| Skills recommendations | Evidence-based gaps, recommendations, and progress. |
| Approval | Immutable application version/hash, approval identity/time, validation and invalidation. |
| Audit | Minimal security/action events only when a demonstrated operational need and retention rule exist. |

Service calls receive authenticated context from FastAPI, validate ownership, and return typed outcomes. Keep user-visible text and source provenance separate from workflow control state. Persist only demonstrated product or operational need; do not store raw prompts, full CV content, provider payloads, or model output by default.

## 11. Browser automation architecture

Playwright is the primary planned browser automation technology. It may navigate supported application sites, interact with supported form fields, enter user-approved information, upload documents explicitly selected by the user, validate supported fields, capture completion state, and report unsupported or blocked workflows. It operates only as a controlled backend workflow through the application automation service.

Prefer official employer APIs and supported integrations where available. Respect website terms, rate limits, access restrictions, and security controls. Never bypass CAPTCHAs, bot detection, or other protections. Stop and ask the user for help when a workflow is unsupported, blocked, or uncertain. Protect browser authentication state and uploaded documents; credentials, cookies, tokens, and browser state must not enter source control or unnecessary logs.

Playwright is a tool, not an eleventh agent or workflow orchestrator. It cannot authorize itself to submit. The FastAPI approval service validates current approval immediately before any supported external submission.

## 12. Mandatory application approval architecture

Preparation and submission are distinct. The target workflow is:

1. Discover a vacancy and preserve its source and exact snapshot.
2. Match that snapshot against the chosen profile/CV versions.
3. Prepare a draft application tied to exact input versions.
4. Obtain permission to access and complete the supported site workflow.
5. Fill only supported fields and upload only user-selected documents.
6. Validate the complete application and show employer, vacancy, CV/cover-letter versions, answers, and attachments to the user.
7. Create an immutable application version and canonical content hash over the material submitted content and selected document-version identifiers.
8. Obtain explicit, separate approval for that one employer, vacancy, and exact application version/hash. Store the approving user, application identity, version/hash, timestamp, and expiry/revocation state as needed.
9. Immediately before submission, FastAPI verifies authenticated ownership, approval state, target employer/vacancy, and equality of the exact current submission version/hash with the approved version/hash. Frontend state is not a security control.
10. Any material change creates a new version/hash and invalidates the approval. Review and approval must be repeated. Approval for one application cannot authorize another.
11. Allow cancellation before submission. Avoid duplicate submissions: if the outcome is uncertain, report uncertainty and reconcile before retrying. Record the minimum necessary result event.

Agents, Copilot, and Playwright cannot bypass the backend gate. User consent to AI processing or browser access is not submission approval. This workflow is planned, not implemented.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Next.js review UI
    participant API as FastAPI approval boundary
    participant Svc as Application service
    participant PW as Playwright
    participant Site as Supported employer site
    User->>UI: Select vacancy and documents
    UI->>API: Request supported preparation
    API->>Svc: Authorize, validate, prepare exact application
    Svc->>PW: Fill supported fields; do not submit
    PW->>Site: Complete draft fields and selected uploads
    Site-->>PW: Draft/validation state
    PW-->>Svc: Completed application snapshot
    Svc-->>API: Immutable version and canonical content hash
    API-->>UI: Full application for review
    UI-->>User: Show employer, vacancy, versions, answers, documents
    User->>UI: Explicitly approve this exact version/hash
    UI->>API: Record application-specific approval
    API->>Svc: Submit request with approval reference
    Svc->>API: Revalidate owner, target, approval and current hash
    alt Approval missing, invalid, expired, or hash changed
        API-->>UI: Reject; require review and new approval
    else Approval is valid for exact content
        API->>PW: Authorize one submission attempt
        PW->>Site: Submit
        Site-->>PW: Result or uncertain outcome
        PW-->>API: Sanitized result state
        API-->>UI: Submitted, failed, or uncertain; no blind retry
    end
```

## 13. SQL Server and data architecture

Microsoft SQL Server is the sole application database. The existing backend uses SQLAlchemy, `pyodbc`, and ODBC Driver 18. No production or dedicated Rolestep development database has been verified; the current configured database default is `master`, and the migration runner explicitly refuses to create Rolestep authentication tables there.

The proposal in `docs/database/DATABASE_SCHEMA_DESIGN.md` describes 28 conceptual tables spanning accounts, profiles, preferences, privacy/deletion, immutable CV and vacancy versions, saved jobs, skills, matching evidence, applications, interviews, learning, conditional agent workflow/audit records, and later offer evaluation. It is a proposal, not live schema. The current migration contains only `user_accounts` and `auth_verification_challenges`; it is unapplied. These objects must not be described as existing in SQL Server.

The proposal's main design constraints are:

- User-owned records carry `user_id`; composite foreign keys protect same-user parent/child references.
- CV, cover-letter, and vacancy versions are immutable. Matches and applications refer to exact versions, not mutable current pointers.
- Saved vacancies are separate from application records. A saved listing binds to an exact vacancy version.
- Account deletion is explicit and ordered; deletion requests are detached before account erasure where necessary. Avoid broad cascades.
- Workflow/agent-step and audit persistence is conditional on demonstrated need, purpose, access, and retention.
- Candidate document content, prompts, provider payloads, and raw model output are not stored by default. Define justified storage, encryption, and retention before adding them.

Authentication schema specifications remain proposed. Actual auth models/migration cover an account and one-time email verification challenge, but database application and live connection are blocked. OAuth identity mapping, server-side sessions, MFA/recovery records, user profile tables, and product data tables remain unimplemented/unapplied.

## 14. Authentication and authorization architecture

FastAPI is the sole authentication and authorization authority. Every protected API request resolves the user from a trusted backend session and checks account status, verified-email policy, role/permission if applicable, and tenant ownership. The browser or BFF must never supply a trusted `user_id`, role, verification state, or MFA state.

**Implemented in code:** account registration and email-verification routes, password hashing, a single-use verification challenge whose verifier is stored as a hash, account/challenge SQLAlchemy models, a guarded SQL Server migration, provider-neutral email interface, generic API errors, and fake-backed tests. The current sender is deliberately unconfigured. The sprint report records 14 passing tests and a clean dependency check; acceptance remains incomplete because SQL Server pre-login verification failed, the migration is unapplied, and real email delivery is absent.

**Proposed or pending:** login, secure revocable server-side sessions and cookies, session revocation, password reset, user ownership middleware/dependencies, Google and Microsoft OAuth where supported by the reviewed specifications, optional TOTP and recovery codes, email delivery selection, account deletion, rate limits, and production security review. The authentication specification recommends evaluating a same-origin Next.js BFF that forwards to FastAPI; this remains subject to approval and deployment topology. No auth provider or email service is selected. Email normalization policy, password/rate-limit/session values, OAuth registrations, key management, and data retention remain unresolved; see the authentication architecture evaluation and implementation specification.

Do not introduce a new identity provider without approval. Keep passwords, session tokens, OAuth tokens, recovery codes, TOTP secrets, and API keys out of browser storage, source control, and logs. Use maintained cryptographic libraries and review threat models before public exposure.

## 15. AI provider architecture and evaluation

Google Gemini API and OpenRouter API remain **candidate providers**, not selected providers. Keep the integration provider-independent so evaluation or a future approved selection does not couple agent logic to one SDK. No provider integration exists today.

Before any integration, evaluate specific models and account plans for: genuinely free availability within GBP 0; quotas and rate limits; card requirements; billing and overage behavior; quality for distinct agent tasks; structured-output reliability; latency and availability; data retention/training terms; privacy policy and UK GDPR implications; API-key security; and suitability for minimal CV/job data. Recheck official terms at implementation time; do not publish stale quota or price claims. The final provider choice is pending.

Keep keys on the backend in environment/secret management. Send the minimum necessary personal data only after transparent user information and any required consent. Ordinary tests use mocks and never make live provider requests. If a free quota is unavailable or exhausted, stop clearly; never use paid fallback, automatic billing, or local imitation of hosted agent reasoning.

## 16. GitHub Actions CI/CD architecture

GitHub Actions is the planned delivery system. Repository inspection found no workflow files; CI/CD is not configured. It is not a runtime part of the application or agent architecture.

Future CI should run relevant checks on pull requests and pushes with least privilege and useful path filters:

| Area | Planned checks |
|---|---|
| Frontend | Dependency installation, lint, TypeScript validation, automated tests, and production build. |
| Backend | Dependency validation, lint, unit/API tests, and SQL Server integration tests or appropriate mocks. |
| Browser workflows | Playwright end-to-end tests for review, approval, rejection, and proof that submission cannot occur without valid approval. |
| Security | Dependency vulnerability checks, secret scanning, least-privilege `GITHUB_TOKEN`, and reviewed third-party actions pinned to versions or SHAs. |

CI must not send real email, call live AI providers, or submit applications. Future development, staging, and production environments must be isolated. Protect production environments and credentials, require appropriate approval, deploy tested builds, and document rollback/recovery. Review SQL Server migrations against non-production and plan backup/recovery before production changes. GitHub-hosted runners may not be able to reach a private SQL Server; choose connectivity only after deployment topology is decided.

```mermaid
flowchart LR
    Change[Pull request or push] --> Gate[GitHub Actions checks]
    Gate --> Frontend[Frontend lint, types, tests, build]
    Gate --> Backend[Backend dependency, lint, unit and API checks]
    Gate --> Browser[Playwright workflow and approval tests]
    Gate --> Security[Dependency and secret scans]
    Frontend --> Result{Checks pass?}
    Backend --> Result
    Browser --> Result
    Security --> Result
    Result -->|No| Report[Report failure; no release]
    Result -->|Yes, non-production| Stage[Protected staging deployment, when configured]
    Stage --> Review[Health checks and release review]
    Review -->|Approved and production configured| Prod[Protected production deployment]
    Review -->|Not approved or not configured| Hold[Hold; hosting remains undecided]
```

Hosting remains undecided. No workflow YAML, repository secret, or deployment was created or configured by this documentation task.

## 17. Security and UK GDPR architecture

Design and implementation should address UK GDPR and Data Protection Act 2018 principles: lawfulness, fairness and transparency; purpose limitation; data minimisation; accuracy; storage limitation; integrity and confidentiality; and accountability. This architecture document does not establish legal compliance. Select a lawful basis per purpose; consent is not the only possible basis.

Planned controls include backend authentication/authorization and ownership checks; secure password/session/token handling; input and output validation; upload type/size validation and protected storage; transport security; rate limiting; secrets management; careful error handling; least-privilege access; and privacy-preserving audit. Users should have appropriate access, correction, export, retention, and deletion mechanisms. Define retention for CVs, application material, workflow records, browser state, and backups; deletion requests may require detaching a minimal request receipt before erasure.

Treat job content, imported pages, user URLs, uploaded files, and model output as untrusted. Assess provider data terms and transfer safeguards before sending personal data. Browser automation must not expose unrelated profile data or retain session state longer than required. Keep logs free of CV contents, passwords, tokens, cookies, and unnecessary personal data. Conduct suitable security and privacy review before public deployment.

## 18. External integrations and future UiPath evaluation

External integrations sit behind explicit backend adapters with documented source, permissions, data minimization, timeouts, error handling, quota/cost behavior, and retention. Prefer supported official APIs where available. Google Gemini and OpenRouter are AI provider candidates only; email provider is undecided; employer/source integrations are not selected.

UiPath Maestro is optional and deferred. Evaluate it only if a demonstrated enterprise process-orchestration requirement cannot be met by LangGraph, FastAPI, and the planned Playwright boundary. It is not part of the initial runtime by default and may not add cost inconsistent with GBP 0.

## 19. Deployment and hosting strategy

Hosting is undecided. Do not assume Vercel, Azure, AWS, GitHub Pages, or another provider. Select a topology only after reviewing cost within GBP 0, Next.js and FastAPI support, SQL Server connectivity/licensing, data residency and processing, secrets management, and operational requirements.

Any future deployment needs separate development/staging/production configuration; HTTPS; protected server-side secrets; supported database connectivity; logging and monitoring with privacy controls; SQL Server backup and recovery; migration controls; and a tested CI/CD path. Keep production isolated and protected. No application component is production-ready by virtue of this proposal.

## 20. Observability and operational reliability

Planned operational requirements include structured application logs, correlation/request IDs, health checks, sanitized error codes, task and agent-step status when useful, workflow failure reporting, browser automation outcome states, approval/submission audit events, database health, provider usage/quota accounting, and error monitoring. Persist agent/task/audit history only where user value or operational need is demonstrated; minimize and define retention before persistence.

Never log CV content, passwords, tokens, cookies, API keys, raw provider payloads, or unnecessary personal data. Distinguish submitted, failed, cancelled, and uncertain browser outcomes. Do not retry non-idempotent submission when the previous outcome is uncertain. Current health endpoints are `GET /health` and `GET /health/database`; broader observability is planned.

## 21. Architecture risks and mitigations

| Risk | Mitigation | Status |
|---|---|---|
| Agent fabricates facts or evidence | Require source/evidence references, validate output, show uncertainty, and keep user review. | Pending implementation and testing |
| Job match is inaccurate or overconfident | Bind to exact vacancy/CV versions, use bounded scores and explainable evidence, avoid presenting as a decision. | Proposed in schema; workflow testing pending |
| Application answers are inaccurate | Generate only from candidate evidence; identify missing facts and require review. | Pending |
| Unauthorized application submission | FastAPI checks user ownership and exact approved application version/hash immediately before one submission attempt. | Required; not implemented |
| Duplicate application submission | Use idempotency/reconciliation where supported; never blindly retry uncertain outcomes. | Pending design and testing |
| Employer site layout changes | Restrict supported workflows, validate fields/state, fail safely, ask user for help. | Pending |
| CAPTCHA or anti-bot restrictions | Never bypass; stop and use supported alternative/manual user flow. | Required; automation absent |
| Browser state or session exposure | Isolate and minimize browser state, protect credentials/cookies, redact logs, expire data. | Pending |
| Provider outage or changed terms | Provider abstraction, current review, clear stop state, no paid fallback. | Pending; providers unselected |
| Free quota exhausted | Track usage and stop before paid use; disable automatic billing. | Pending |
| SQL Server unreachable | Dedicated supported SQL Server environment, connectivity checks, migration rehearsal. | Blocked locally by recorded pre-login failure |
| Authentication vulnerability | Mature libraries, rate limits, revocable sessions, threat modeling, security testing. | Partial foundation; review incomplete |
| CV/document disclosure | Minimize collection and provider transfer, access isolation, safe upload/storage/retention. | Pending product implementation |
| Hosting cost exceeds £0 | Verify free eligibility/limits before selection, no auto-upgrade, stop if no viable zero-cost choice. | Hosting undecided |
| CI/CD deployment failure | Tested artifacts, protected environments, health checks, rollback/recovery plan. | Workflows absent |
| Migration damages data | Reviewed non-production rehearsal, backup/recovery, controlled deployment, no unreviewed destructive changes. | Pending |
| Privacy/legal obligations unmet | Purpose/lawful-basis map, notices, retention/deletion controls, appropriate expert review. | No compliance claim; review pending |

## 22. Implementation roadmap and dependencies

These are recommendations, not commitments or delivery dates. Order may change after blockers and dependencies are reviewed; each phase needs its own explicit scope and approval.

| Phase | Proposed outcome | Key dependencies/blockers |
|---|---|---|
| 1. Repository and architecture foundation | Maintain instructions, architecture, and reviewed product boundaries. | Current documentation review. |
| 2. Backend and database foundations | Stable FastAPI, dedicated SQL Server test/development database, reviewed migrations. | Restore SQL Server connectivity; never use `master` for app schema. |
| 3. Authentication and user ownership | Complete registration, delivery, login/session, authorization, ownership, recovery decisions. | Sprint 1 acceptance; email choice; security review and unresolved auth values. |
| 4. Frontend foundation and design system | Next.js routes, accessible shell, shared API integration. | Authentication boundary, visual/accessibility validation. |
| 5. Candidate profile and CV management | User-controlled profile and versioned CV records. | Storage, privacy, deletion, upload security. |
| 6. Job discovery and matching | Source-attributed listings, saved jobs, exact-version matching. | Source terms/API decisions; SQL Server schema implementation. |
| 7. Ten-agent LangGraph workflows | Implement specialist workflows incrementally behind services. | Provider evaluation, structured state, tests and consent. |
| 8. Copilot and Manual integration | Shared services exposed through both interaction modes. | Frontend, services, authorization, workflow reporting. |
| 9. Application preparation | Draft materials tied to source evidence and exact versions. | CV/job versioning and user review UX. |
| 10. Playwright browser automation | Supported, controlled form completion without submission bypass. | Site support/terms, browser security, safe outcomes. |
| 11. Application review and approval gate | Immutable application versions/hashes and backend-enforced approval. | Authenticated user ownership, canonicalization, idempotency and security tests. |
| 12. Application tracking | User-controlled stage history and follow-up records. | Application persistence and retention rules. |
| 13. GitHub Actions CI | Automated frontend/backend/security and approval tests. | Code exists; SQL Server runner strategy. |
| 14. Hosting and staging | Select and validate a zero-cost-compatible topology and staging environment. | Hosting, database connectivity, privacy and cost decision. |
| 15. Production readiness and controlled deployment | Operationally reviewed release and rollback controls. | Security, privacy, accessibility, reliability, cost and legal reviews. |
| 16. Cross-cutting validation | Security, privacy, accessibility, performance, and recovery validation. | Applies throughout; final acceptance evidence needed. |

Do not promise completion in a fixed period. Stop or re-plan if a required service cannot meet the zero-budget or privacy constraints.

## 23. Current implementation status

Statuses below are based on inspected files and recorded reports as of 2 December 2026. “Implemented” refers only to the stated narrow component, not production readiness.

| Component | Status | Evidence | Remaining work / dependencies |
|---|---|---|---|
| Next.js frontend | Not present | No frontend project/package files or routes found in repository inspection. | Build only in an approved step; design system and routes remain planned. |
| FastAPI backend | Partially implemented | `backend/main.py`; root, health, database health and auth routes. | Product APIs, complete auth, services and production hardening. |
| SQL Server connectivity | Partially implemented | SQLAlchemy/pyodbc config and session dependency in `backend/app/db/connection.py`. | Recorded pre-login failure at `tcp:127.0.0.1,1434`; dedicated database unavailable/unchecked. |
| Authentication | Partially implemented | Registration and email verification code/models/tests. | Email sender unconfigured; login, sessions, authorization, recovery, OAuth, MFA and security review absent. |
| Database migrations | Partially implemented | Guarded auth foundation migration exists. | Not applied; no Rolestep database objects created per Sprint 1 report. |
| Proposed product schema | Planned | `docs/database/DATABASE_SCHEMA_DESIGN.md`. | Design only; no product schema models/migrations or database objects. |
| Ten specialist agents | Planned | Ten roles in `AGENTS.md` and README. | No agent implementations. |
| LangGraph workflows | Planned | Dependency is listed; no workflow/agent modules found. | Agent design, provider boundary, tests and explicit approval. |
| Copilot mode | Not present | No UI or workflow entry point found. | Frontend and shared-service integration. |
| Manual mode | Not present | No feature UI found. | Frontend and shared services. |
| Shared product services | Not present | No career-domain service modules found. | Implement feature by feature after data/auth foundations. |
| Playwright automation | Not present | No automation modules or workflow found; dependency not installed for app. | Supported sites, terms review, safety, approval and tests. |
| Application approval workflow | Not present | No application entity/service/approval route found. | Immutable version/hash, backend check, review UX and failure recovery. |
| Gemini/OpenRouter integration | Not present | No provider client/configuration found. | Both remain candidates; evaluate current free terms/privacy and seek scoped approval. |
| GitHub Actions CI | Not present | No `.github/workflows` files found. | Implement only after approval; select safe runner/database strategy. |
| Hosting | Deferred | No host configuration or selected provider. | Decide cost, privacy, SQL Server connectivity, and operational fit. |
| Production deployment | Not present | No deployment configuration found. | Requires hosting decision, CI, security/recovery readiness. |

**Evidence note:** the authentication architecture evaluation is a research snapshot that predates the current registration implementation and says no authentication functionality existed at that time. Current code and the later Sprint 1 report are used above for implementation status. The Sprint 1 report records 14 passing fake-backed tests and clean dependency health; tests were not rerun for this documentation task.

## 24. Glossary and repository references

| Term | Meaning |
|---|---|
| Agent | A specialized, bounded reasoning role; exactly ten are planned for Rolestep. |
| Orchestrator | The workflow coordinator that routes work and manages explicit state; LangGraph is planned for this role. |
| LangGraph | The planned framework for stateful orchestration of specialist-agent workflows. |
| Copilot | Natural-language product interaction and coordination mode; not an agent. |
| Manual mode | Direct access to product features through the same backend services. |
| Shared application service | Reusable backend business logic used by Copilot workflows and Manual features. |
| Browser automation | Controlled software interaction with supported web pages; Playwright is planned. |
| Playwright | The planned browser automation library; not an agent orchestrator. |
| Human-in-the-loop | A workflow pause for user review, input, or decision before continuing. |
| Application approval | Explicit user approval bound to one employer, vacancy, and immutable application version/hash. |
| CI/CD | Continuous integration and controlled delivery/deployment; GitHub Actions is planned. |
| SQL Server | Microsoft's relational database; the only permitted Rolestep application database. |
| UK GDPR | UK General Data Protection Regulation principles and requirements relevant to personal-data processing. |

Repository references:

- [`AGENTS.md`](../../AGENTS.md) — authoritative project instructions.
- [`README.md`](../../README.md) — product overview, current environment, and milestone summary.
- [`docs/architecture/AUTHENTICATION_ARCHITECTURE_EVALUATION.md`](AUTHENTICATION_ARCHITECTURE_EVALUATION.md) — authentication options research and unresolved decisions.
- [`docs/architecture/AUTHENTICATION_IMPLEMENTATION_SPECIFICATION.md`](AUTHENTICATION_IMPLEMENTATION_SPECIFICATION.md) — proposed authentication flow and implementation requirements.
- [`docs/database/DATABASE_SCHEMA_DESIGN.md`](../database/DATABASE_SCHEMA_DESIGN.md) — proposed SQL Server entities, ownership, versioning, and retention design.
- [`docs/sprints/SPRINT_1_AUTHENTICATION_FOUNDATION.md`](../sprints/SPRINT_1_AUTHENTICATION_FOUNDATION.md) — implementation scope, verification, blockers, and acceptance status.

No external reference URLs are introduced here. Existing external links, if any, remain in the referenced source documents.
