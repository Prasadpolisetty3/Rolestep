# Rolestep

**Project identifier:** ROLSTEP
**Product display name:** Rolestep

Rolestep is planned as a profession-independent, AI-powered career and job-seeking platform. It will help people discover employment opportunities, evaluate job suitability, prepare applications, manage recruitment activities, prepare for interviews, and assess offers. It is intended for job seekers across professions, industries, countries, experience and education levels, career stages, and employment preferences. Users supply their own preferences; the product must not hardcode occupational categories.

## Product objectives

- Support the job search and career lifecycle in one accessible platform.
- Planned capabilities, none of which should be assumed operational, include candidate profiles; CV analysis, creation, and improvement; LinkedIn improvement; cover letters; job discovery and job-description analysis; evidence-based matching; skills-gap analysis; employer research; application preparation and tracking; supported browser-based completion; interview preparation; career strategy; learning recommendations; and offer evaluation.
- Planned workflows include flexible user preferences; dated, source-attributed vacancies; saved opportunities kept separate from applications; and matching a specific vacancy snapshot against a specific CV version.
- Use multiple specialist AI agents under a central orchestrator to provide structured, reviewable assistance.
- Keep candidate evidence, job information, sources, and model-generated analysis distinguishable.
- Give the candidate control over career preferences and consequential actions.
- Maintain a secure, reliable, and maintainable path from local Windows development toward a future public SaaS application.

## Planned technology

| Area | Direction | Status |
|---|---|---|
| Frontend | Next.js App Router, TypeScript, and Tailwind CSS | Planned; no frontend application has been created |
| Backend | Python, FastAPI, REST API | FastAPI foundation and authentication sprint implementation exist |
| Database | Microsoft SQL Server only | SQLAlchemy connection support exists; application migration is not applied |
| ORM and connectivity | SQLAlchemy, `pyodbc`, Microsoft ODBC Driver for SQL Server | Implemented in backend; live SQL Server verification is blocked |
| Agent orchestration | LangGraph central orchestrator and specialist agents | Planned; no agents or workflows are implemented |
| AI providers | Google Gemini API and OpenRouter API are candidates, subject to current cost and privacy review | Planned; no provider integration is implemented |
| Development | Windows, Codex Desktop, Git, GitHub, and VS Code | Windows/D: development environment is set up; repository is on GitHub |
| Browser automation and document tools | Playwright and appropriate Python document-processing libraries | Planned; do not install until a step requires them |
| CI/CD | GitHub Actions | Planned; no workflows are configured |

All Rolestep development, project files, dependencies, configurable tool/model caches, and generated artifacts must be kept on the D: drive because C: drive space is critically low. The project root is `D:\ROLESTEP-v1`.

SQL Server Express or Developer may be considered for local development after checking licensing and installation requirements. SQLite and PostgreSQL are not permitted. These constraints apply to the current and planned application; the milestone table below distinguishes existing implementation from future work.

The current backend environment uses Python 3.14.8 in `D:\Python314` and the virtual environment at `D:\ROLESTEP-v1\backend.venv`. The backend dependency versions are pinned in [`backend/requirements.txt`](backend/requirements.txt). The local server uses port 5184. The C: and D: cache redirection and runtime setup are environment configuration; a fresh checkout still needs its own D:-based virtual environment and local `backend/.env`.

## Project layout

- `backend/` — FastAPI application, configuration, SQL Server connection, authentication foundation, migration runner, and tests.
- `docs/architecture/` — authentication specifications and proposed system architecture.
- `docs/database/` — proposed SQL Server schema.
- `docs/sprints/` — implementation scope, verification, decisions, and blockers.
- `AGENTS.md` — permanent product and development instructions.

## AI architecture overview

The planned system has a central LangGraph orchestrator that coordinates the following ten specialist agents using explicit structured state and only the candidate/application context needed for each workflow. Their names and responsibilities remain unchanged:

| Agent | Planned responsibility |
|---|---|
| Career Strategist | Help the user clarify career direction and goals. |
| Candidate Profile Analyst | Organize candidate evidence and identify profile gaps. |
| CV and LinkedIn Agent | Suggest evidence-based CV and profile improvements. |
| Company Research Agent | Summarize employer information with sources. |
| Job Discovery Agent | Find and normalize relevant vacancies using user preferences. |
| Job Matching Agent | Compare an immutable vacancy snapshot with an immutable CV version and show evidence. |
| Application Preparation Agent | Prepare application material for the user's review. |
| Application Tracking Agent | Help track application stages and follow-ups. |
| Interview Coach | Prepare the user for a specific interview. |
| Offer Evaluation Agent | Help compare user-recorded offer terms and trade-offs. |

These agents are planned only. They are not currently implemented or running.

LangGraph is intended to coordinate agent workflows; Playwright is intended to automate supported browser interactions; FastAPI remains responsible for security, permissions, approvals, and business rules; and SQL Server is the only application database. GitHub Actions is planned for delivery-time checks and controlled releases, not application runtime. UiPath Maestro remains optional and deferred for evaluation only if a demonstrated enterprise need warrants it.

Google Gemini API and OpenRouter API remain candidate providers; neither has been selected or integrated. Before any integration, verify the specific model's current free-tier availability, quota, card and billing requirements, data terms, and privacy policy. Keep credentials server-side, minimize personal data sent externally, and obtain any required user consent. Tests must use mocks. If free access is unavailable or exhausted, stop the workflow; do not enable paid fallback or automatic billing.

No AI agents or provider integrations are currently implemented.

## Copilot and Manual modes

Rolestep is planned to offer two ways to use its career features:

- **Copilot mode:** users describe a career task in natural language. Copilot is intended to coordinate relevant specialists through LangGraph and report progress and results.
- **Manual mode:** users access individual features directly, without using Copilot.

Both modes are planned to use the same Next.js interface, FastAPI security and business rules, shared application services, and SQL Server database. Copilot is an interaction and coordination mode, not an eleventh agent. Neither mode is implemented as a user-facing product today. See the [system architecture](docs/architecture/ROLESTEP_SYSTEM_ARCHITECTURE.md) for the proposed workflow.

## Application preparation and approval

Supported browser-based application completion is planned. The intended workflow prepares and validates an application, presents the complete content and selected documents for review, then waits for explicit approval for that exact application. FastAPI must verify approval for the immutable application version or content hash immediately before submission. Any material change requires another review and approval. Playwright must not bypass CAPTCHA, bot detection, or website security controls. Browser automation and application submission are not implemented.

## Database choice

Microsoft SQL Server is the sole application database. SQLAlchemy connects through `pyodbc` and Microsoft's ODBC Driver 18 for SQL Server using Windows Authentication for the current local setup. The configured endpoint is `tcp:127.0.0.1,1434`; the default database setting remains `master`, which must not be used to apply the Rolestep migration. The connection module and `/health/database` route exist, but the configured endpoint failed during the recorded SQL Server pre-login check. The Sprint 1 migration is present and guarded against `master`, but has not been applied and no Rolestep database tables have been created.

The proposed schema, including the current-release and later-release entities, tenant-ownership rules, versioning, and deletion approach, is documented in [`docs/database/DATABASE_SCHEMA_DESIGN.md`](docs/database/DATABASE_SCHEMA_DESIGN.md). It is a design proposal, not a live database schema. Do not claim UK GDPR compliance from the design alone.

## Security and privacy

The intended design follows data minimisation, purpose limitation, accuracy, storage limitation, confidentiality, and accountability principles under UK GDPR and the Data Protection Act 2018. FastAPI must enforce authentication, authorization, and user-data ownership. CVs and other documents, credentials, and browser session data require appropriate protection, retention, and deletion controls. Consent to AI processing does not authorize an external application submission; submission requires separate, exact-application approval. Documentation alone does not establish legal compliance or production readiness.

## CI/CD and deployment

GitHub Actions is the planned platform for frontend linting, TypeScript checks, tests and builds; backend dependency and test checks; Playwright end-to-end and approval-gate tests; and dependency/security checks. No GitHub Actions workflow is currently configured. Future staging and production releases must use protected environments and approval controls. Hosting remains undecided; do not assume a provider or production readiness.

## Design identity

The approved direction is premium, modern, professional, and minimalist:

- Dominant matte black background: `#080808`.
- Primary text: white `#FFFFFF`; secondary text: accessible grey with readable contrast.
- Button hover feedback: Deep Cosmos `#46583D`; button active/click feedback: Deep Sage `#4B5D46`. These greens are restricted to the specified temporary button interactions and must not become static accents or backgrounds.
- Use light, subtle, high-quality background imagery with natural lighting and neutral tones. Add a dark overlay or transparency only when needed to keep text readable. Use relevant imagery on the landing page and selected product sections; keep forms, tables, and dashboard information clear of busy imagery.
- Avoid neon lighting, glow effects, gradients, colored shadows, cyberpunk or gaming styling, excessive blur, and excessive motion.
- Favor balanced dark surfaces, restrained transparency, accessible contrast, clean spacing, elegant typography, responsive layouts, and clear keyboard-friendly interaction states. Avoid generic templates and repetitive dashboard layouts.
- Use the [WorkID landing page](https://kage.design/designs/workid-landing-page) as inspiration for visual quality and composition only. Do not copy its proprietary branding, text, or assets.
- Optimize imagery, verify licensing and usage rights, and provide meaningful alt text for informative images. Do not use informative imagery as a substitute for text.

### Generated image asset

A light professional workspace background image has been generated for Rolestep. It is a design asset awaiting frontend integration; it is not currently part of the application, and its final repository location has not been decided. Before integration, review its visual fit, contrast treatment, optimization, and any applicable usage terms.

The approved landing-page concept is planned to have minimal navigation; a career-focused hero; product dashboard mockup; primary and secondary calls to action; feature cards with monochrome 3D visuals; a how-it-works section; final call to action; and a professional footer. The page has not been implemented.

### Approved optional design resources

- [Impeccable](https://github.com/pbakaus/impeccable)
- [Anime.js](https://github.com/juliangarnier/anime)
- [3D Icons](https://github.com/3dicons)
- [Motion](https://github.com/motiondivision/motion)
- [Awesome DESIGN.md](https://github.com/VoltAgent/awesome-design-md)
- [UIverse](https://uiverse.io/)
- [Unslop](https://github.com/heydamir/unslop)

These are references, not an installation list. Inspect resources and check licenses and attribution before use. Prefer Motion for React animation when appropriate; choose Anime.js only for specialized work it serves better. Keep assets original or properly licensed and protect accessibility and performance.

## Planned multi-page navigation

The future Next.js App Router site is planned with separate routes:

- `/` home
- `/features` product features
- `/how-it-works` how Rolestep works
- `/about` about Rolestep
- `/pricing` pricing information
- `/login` user login
- `/signup` user registration

Each route must work directly and through navigation. Use Next.js `Link` for internal links, share navigation and footer, show the active item, provide responsive mobile navigation, and support browser back/forward. The logo returns to home. Do not use fake links or replace these routes with one long scrolling page. Authenticated dashboard routes will be planned separately. No frontend routes have been implemented.

## Zero-budget principle

Development budget is strictly **GBP 0**. Do not introduce paid services, subscriptions, dependencies, or hidden costs. Verify free tiers, quotas, card requirements, overage behavior, licenses, and privacy terms before proposing a service. Free-tier terms and limits can change, so do not promise permanent free capacity. Never enable paid fallback or automatic billing.

## Development methodology

Rolestep is built one step at a time using small, reviewable Agile increments. Each step has one objective, implements only its approved scope, receives the relevant checks, documents decisions and results in beginner-friendly language, and then pauses for the user's approval before the next step. Keep code maintainable and document setup, configuration, database migration, and testing instructions when implementation begins. Obtain explicit user approval before external submissions or other consequential actions. Never commit secrets.

Personal data must be minimized, used only for documented purposes, protected by account-level access controls, and covered by defined retention and deletion procedures. Record consent where consent is the chosen lawful basis; do not present consent as the only possible lawful basis. Review Gemini/OpenRouter data terms and obtain appropriate user permission before sending CV or profile information externally. No claim of UK GDPR compliance or production readiness is made.

## Milestone status

| Status | Milestone |
|---|---|
| **Implemented** | Git foundation, D:-based Windows development setup, FastAPI baseline/configuration, SQLAlchemy SQL Server connection support, database health endpoint, and design documentation. |
| **Partially implemented** | Sprint 1 registration/email-verification code, guarded SQL Server migration, and fake-backed tests. Acceptance is incomplete: the migration is unapplied, SQL Server verification is blocked, and email delivery is unconfigured. |
| **Planned** | Next.js frontend, login/sessions, recovery, OAuth, MFA, career features, all ten agent workflows, provider integration, CI/CD, and deployment. |

See the [Sprint 1 report](docs/sprints/SPRINT_1_AUTHENTICATION_FOUNDATION.md), [authentication architecture evaluation](docs/architecture/AUTHENTICATION_ARCHITECTURE_EVALUATION.md), and [authentication implementation specification](docs/architecture/AUTHENTICATION_IMPLEMENTATION_SPECIFICATION.md) for details and open decisions.

Only explicitly approved milestones may be started. Review the Sprint 1 blockers before choosing the next implementation step.

## Current development status

| Component | Status | Current evidence or blocker |
|---|---|---|
| FastAPI backend | Partially implemented | Root, health, database health, registration, and email-verification routes exist. |
| SQL Server connection | Blocked | SQLAlchemy/pyodbc support exists; the recorded pre-login check to `tcp:127.0.0.1,1434` failed. |
| Registration | Partially implemented | Argon2id password hashing and registration code exist; email delivery is unconfigured and the endpoint returns HTTP 503. |
| Email verification | Partially implemented | Single-use verification code exists; migration is unapplied and no live email sender is configured. |
| Login and sessions | Planned | Not implemented. |
| Database migration | Partially implemented | Guarded authentication migration exists but has not been applied; no Rolestep database objects were created. |
| Next.js frontend | Not present | No frontend application or routes exist. |
| Ten specialist agents | Planned | Names and responsibilities are documented; no agents are implemented. |
| LangGraph | Planned | Dependency is present; no agent workflows are implemented. |
| Copilot and Manual modes | Planned | No user-facing product UI or feature services exist. |
| Playwright automation | Planned | No browser automation is implemented. |
| Application approval | Planned | No application-specific approval workflow is implemented. |
| AI providers | Planned | Gemini and OpenRouter are candidates; no integration exists. |
| GitHub Actions | Planned | No workflow files are configured. |
| Hosting | Deferred | Provider and deployment topology remain undecided. |
| Production deployment | Not present | No deployment configuration exists. |

The Sprint 1 report records 14 passing fake-backed tests and a clean dependency check; they were not rerun for this README update. The implementation is not production-ready.

For this Windows environment, use Python 3.14.8 at `D:\Python314\python.exe`, the existing virtual environment at `D:\ROLESTEP-v1\backend.venv`, Git, and ODBC Driver 18. Keep the virtual environment, caches, and generated files on D:. In a fresh checkout at `D:\ROLESTEP-v1`, create the virtual environment if needed and install the pinned backend requirements:

```powershell
D:\Python314\python.exe -m venv D:\ROLESTEP-v1\backend.venv
.\backend.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env
```

The virtual environment command is only needed if it does not already exist. The copy creates the ignored local environment file; set local values there without committing it. The settings currently default to API host `127.0.0.1`, port `5184`, Windows Authentication, ODBC Driver 18, and SQL Server endpoint `tcp:127.0.0.1,1434`. Select and verify a dedicated development database before applying the migration; the runner rejects `master`.

The guarded authentication migration is `backend/migrations/versions/0001_auth_foundation.sql`, applied through `backend/migrations/apply_auth_foundation.py`. Review the target and select a verified dedicated database before running it. The runner does not create a database and refuses to run against `master`; the migration is currently unapplied.

From `D:\ROLESTEP-v1\backend`, run the checks and start the API:

```powershell
..\backend.venv\Scripts\python.exe -m unittest discover -s tests -v
..\backend.venv\Scripts\python.exe -m pip check
..\backend.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 5184 --reload
```

While Uvicorn is running, inspect `/`, `/health`, `/health/database`, `/docs`, `POST /api/v1/auth/register`, and `POST /api/v1/auth/email/verify`. The database health endpoint needs SQL Server connectivity; registration needs a configured email sender and a database; automated auth tests use fake repositories and email delivery. See the [Sprint 1 report](docs/sprints/SPRINT_1_AUTHENTICATION_FOUNDATION.md) for full verification results and limitations.

The generated light professional workspace image is awaiting frontend integration; no final asset location is selected. Frontend installation and startup instructions will be added when a frontend exists.

## Project documentation

- [Permanent development instructions](AGENTS.md)
- [System architecture](docs/architecture/ROLESTEP_SYSTEM_ARCHITECTURE.md)
- [Authentication architecture evaluation](docs/architecture/AUTHENTICATION_ARCHITECTURE_EVALUATION.md)
- [Authentication implementation specification](docs/architecture/AUTHENTICATION_IMPLEMENTATION_SPECIFICATION.md)
- [Database schema design](docs/database/DATABASE_SCHEMA_DESIGN.md)
- [Sprint 1 authentication foundation report](docs/sprints/SPRINT_1_AUTHENTICATION_FOUNDATION.md)

## License

A project license has not been selected. Do not assume this source is licensed for reuse.
