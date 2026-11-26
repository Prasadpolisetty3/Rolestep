# Rolestep

Rolestep is a profession-independent career and job-search platform for people at every career stage. The long-term product aims to help job seekers discover opportunities, understand role fit, prepare applications, track progress, practise for interviews, and evaluate offers.

## Current milestone

**Sprint 1: Authentication foundation** is implemented in the FastAPI backend. It includes registration request handling, email verification, SQL Server persistence, and backend tests. Email delivery is disabled until a provider is configured. The SQL Server migration is included but has not been applied.

This repository does not yet contain the Next.js frontend or AI agent workflows. No jobs are fabricated and the system does not submit applications.

## Technology direction

- Frontend (planned): Next.js App Router, TypeScript and Tailwind CSS.
- Backend: Python 3.14, FastAPI and REST API.
- Data store: Microsoft SQL Server only.
- ORM/connectivity: SQLAlchemy 2.x and pyodbc using Microsoft ODBC Driver 18.
- Authentication: Argon2id password hashing and short-lived, single-use email verification challenges.
- Planned AI providers: Google Gemini and OpenRouter free tiers, subject to current quota, privacy and cost verification.
- Planned orchestration: LangGraph with a central orchestrator and ten specialist roles, described in AGENTS.md.

## Project layout

- backend/ — FastAPI application, configuration, database integration, authentication, migration runner and tests.
- docs/architecture/ — authentication architecture and implementation specification.
- docs/database/ — proposed SQL Server schema design.
- docs/sprints/ — Sprint 1 scope, decisions and verification record.
- AGENTS.md — permanent product, architecture, privacy, design and development rules.

## Local development (Windows)

Use Windows with Codex Desktop and keep the repository, Python environment, caches and generated files on D: drive.

### Prerequisites

- Python 3.14 (64-bit).
- Microsoft SQL Server (Developer or Express) and Microsoft ODBC Driver 18 for SQL Server.
- Git.

### Backend setup

From D:\ROLESTEP-v1 in PowerShell, activate the existing virtual environment and install the project requirements:

    .\backend.venv\Scripts\Activate.ps1
    python -m pip install -r backend\requirements.txt
    Copy-Item backend\.env.example backend\.env

Set local SQL Server values in backend/.env. Keep secrets out of Git. Email verification is disabled until a server-side email provider is configured; registration may respond with service unavailable in this state.

Start the API on port 5184:

    python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 5184 --reload

Basic endpoints are /, /health, and /health/database. Interactive API documentation is available at /docs while the server runs.

### Database migration

The initial authentication migration is backend/migrations/versions/0001_auth_foundation.sql. The runner at backend/migrations/apply_auth_foundation.py refuses to apply changes while connected to SQL Server master. Configure and verify a dedicated application database before running it. Review the migration and confirm the target before applying it.

No database objects were created when preparing this repository. The migration has not been applied because the configured SQL Server endpoint could not be verified.

### Verification

Activate the virtual environment, then run:

    python -m unittest discover -s backend/tests -v
    python -m pip check

Tests use controlled database/session substitutes and do not call live AI APIs or send email. See docs/sprints/SPRINT_1_AUTHENTICATION_FOUNDATION.md for the recorded verification.

## Privacy, safety and budget

- The development budget is strictly GBP 0. Do not add paid services, pay-as-you-go features or automatic billing.
- Keep API keys and credentials server-side in environment variables. Never commit .env files or secrets.
- Do not send CVs or other personal data to an AI provider until current provider terms, free-tier quotas and user consent have been reviewed.
- Isolate candidate information by account, collect only what each feature needs and support account data deletion.
- Validate AI output and show evidence and uncertainty. Never invent qualifications, vacancies or employer facts.
- External submissions, including job applications, require explicit user approval.

## Design principles

The approved interface direction uses black and neutral monochrome, accessible contrast, restrained motion and responsive layouts. WorkID is a composition reference only; do not copy its branding or assets. Consult AGENTS.md before implementing UI or adding design dependencies.

## Agile working agreement

Develop one approved step at a time. Inspect current code and documentation first, keep changes small and understandable, update relevant documentation, run the required checks, and report results and verification steps. Do not start a later step without approval.

## License and status

This project is in active development. A project license has not been selected; do not assume the source is licensed for reuse.
