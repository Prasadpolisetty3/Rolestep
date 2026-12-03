# Rolestep Permanent Development Instructions

These instructions apply to this repository and every subdirectory. Follow the user's latest task-specific instructions, while preserving the product, security, budget, and step-by-step requirements below.

## 1. Product vision

- Product identifier: **ROLSTEP**. Display name: **Rolestep**.
- Rolestep is a profession-independent, AI-powered career and job-seeking platform. Its planned capabilities include employment discovery, job suitability analysis, application preparation, recruitment management, interview preparation, and offer evaluation.
- Planned user features also include CV analysis, creation and improvement; cover letters; candidate profiles; job-description analysis; skill-gap analysis; employer research; learning recommendations; and career strategy. Browser-based application completion is planned only for supported sites and remains subject to the approval rules below.
- Support job seekers across professions, industries, countries, experience levels, education levels, career stages, and employment preferences.
- Do not hardcode or restrict job titles, job categories, industries, locations, or experience levels. Let users supply their career preferences dynamically.
- Never fabricate vacancies, candidate qualifications, work history, employer facts, hiring outcomes, or evidence.

## 2. Work one step at a time

- Implement only the current step or feature explicitly requested by the user.
- Never jump ahead, build future milestones, or add speculative application scaffolding without explicit user approval.
- Keep each step's objective clear. Inspect the current folder and applicable instructions before editing. Preserve existing files and Git history unless the user explicitly requests a reset.
- Complete and verify the current step, report the results in beginner-friendly language, and wait for user approval before moving to the next step.
- For Git tasks, preserve history and existing files unless a reset is explicitly requested. Do not make an initial commit unless the user explicitly authorizes it.
- Keep documentation accurate and updated. Do not claim a check, feature, or setup is complete unless the relevant file was inspected or the check was executed.
- For milestone reports, distinguish PASS, NEEDS UPDATE, and NOT IMPLEMENTED. State what was inspected and changed, show Git status, list missing requirements or errors, and include exact verification commands.
- Ask only for information required to proceed when it cannot be safely inferred. Do not interrupt routine reversible work already authorized.
- Before a future implementation, inspect the repository and relevant documents, understand the current behavior, identify the smallest change, state its intended scope, implement only the explicitly approved scope, run appropriate checks, update the relevant documentation, and review the diff. This inspection and review process does not create a second approval gate for ordinary work already explicitly authorized.
- Never commit, push, force-push, reset, or rewrite Git history unless the user explicitly authorizes the specific Git action. Never deploy or change repository settings without approval.

## 3. Mandatory technical direction

- Frontend: Next.js App Router, TypeScript, and Tailwind CSS.
- Backend: Python, FastAPI, and a REST API architecture.
- Database: Microsoft SQL Server only.
- ORM/connectivity: SQLAlchemy with `pyodbc` and Microsoft's ODBC Driver for SQL Server.
- Frontend responsibility: Next.js provides the user interface and client navigation; it must not be the authority for permissions or consequential actions.
- Backend responsibility: FastAPI exposes REST APIs and is the authority for authentication, authorization, permission checks, business rules, and shared application services. The current implementation only provides the baseline, database health check, registration, and email-verification foundation; login, sessions, and general authorization are not yet implemented.
- Agent orchestration: LangGraph is the primary orchestrator for the ten named specialist agents.
- Browser automation: Playwright is the primary planned browser automation technology. It is not an agent orchestrator and must only operate through controlled backend workflows.
- CI/CD: GitHub Actions is the planned tool for continuous integration and controlled future deployment. CI/CD is not currently configured.
- Optional future evaluation: UiPath Maestro may be evaluated only if a demonstrated enterprise process-orchestration need cannot be met by the existing architecture. It is not required for the initial implementation.
- Do not use SQLite or PostgreSQL, including as a development or test database. Use a SQL Server test database or mocks where appropriate.
- For local development, consider SQL Server Express or Developer only after checking current licensing and installation requirements. Do not install SQL Server during a documentation-only step.
- Additional planned tools are Git, GitHub, VS Code, and appropriate Python document-processing libraries. Do not install these automatically.
- Keep code beginner-friendly, maintainable, and proportionate to the current approved step.

## 4. AI and multi-agent architecture

- Google Gemini API and OpenRouter API are the currently identified provider candidates. Before integrating either provider, verify that the specific model and account plan remain genuinely usable within the GBP 0 budget, and review current quotas, card requirements, overage/billing behavior, data terms, privacy policies, and charges. Do not interpret this candidate list as approval to make live requests or transmit personal data; provider integration and any required user consent must be explicitly in scope.
- The future agent system uses **LangGraph** with a central orchestrator and specialised agents. Agents share only appropriate candidate and application context through explicit structured workflow state and messages.
- Planned specialist roles:
  1. Career Strategist — help users clarify career direction and goals.
  2. Candidate Profile Analyst — organize candidate evidence and identify profile gaps.
  3. CV and LinkedIn Agent — suggest evidence-based CV and profile improvements.
  4. Company Research Agent — summarize employer information with sources.
  5. Job Discovery Agent — find and normalize vacancies relevant to user preferences.
  6. Job Matching Agent — compare an exact vacancy snapshot with an exact CV version and present evidence.
  7. Application Preparation Agent — prepare application material for user review.
  8. Application Tracking Agent — help track application stages and follow-ups.
  9. Interview Coach — prepare users for a specific interview.
  10. Offer Evaluation Agent — help compare user-recorded offer terms and trade-offs.
- Preserve exactly these ten names and roles. Do not add, remove, merge, or rename agents without explicit approval. Copilot is an orchestration interface, not an eleventh agent. Playwright and shared services are capabilities, not specialist agents.
- Agents must work with dynamic user preferences and must not impose profession restrictions or hardcoded job categories.
- LangGraph coordinates agent workflows and explicit structured state; it does not replace FastAPI authorization or application business rules.
- Keep the provider boundary independent: centralize provider configuration, allow model selection, track usage and quotas, and permit provider fallback only when it is suitable, verified free, and consistent with the user's consent and data policies.
- Never expose provider keys in frontend code. Keep all credentials server-side in environment variables. Never commit keys or make live API requests during ordinary automated tests.
- Verify current official free-tier quotas, card requirements, data terms, privacy policies, and charges before any provider integration. Free quotas and terms can change. Never promise perpetual free access or fixed capacity.
- When free access or quota is unavailable, stop the agent workflow clearly. Never use a paid fallback, enable automatic billing, or imitate hosted agent reasoning locally.
- Minimize personal data sent externally. Review provider data policies and obtain informed consent before transmitting CV or other personal information. Do not send sensitive data unnecessarily.
- Never fabricate candidate qualifications or experience. Validate structured model output and keep evidence, uncertainty, and sources visible.
- No agent may submit an application without explicit candidate approval.

## 5. Budget and dependencies

- Strict development budget: **GBP 0**.
- Do not introduce paid services, subscriptions, models, hosted infrastructure, unnecessary dependencies, paid fallbacks, pay-as-you-go use, or automatic upgrades.
- Check that any proposed service has a genuinely usable free tier, including card requirements and overage behavior. Record relevant cost and privacy constraints before integration.
- Do not install the approved design resources or other dependencies en masse. Install only what an explicitly approved step requires and after checking licensing and cost.

## 6. Final design identity

The following identity supersedes earlier design directions:

- Primary background: `#080808`.
- Primary text and headings: `#FFFFFF`.
- Secondary text and captions: accessible grey, using `#A3A3A3` where suitable.
- Dark charcoal surfaces: `#202020` and `#292929`.
- Neutral borders: `#383838` and `#505050`.
- Button hover feedback: Deep Cosmos `#46583D`.
- Button active/click feedback: Deep Sage `#4B5D46`.
- Reserve Deep Cosmos and Deep Sage for the specified button hover and active/click interactions. Do not use green as a general accent, background, or large decorative color.
- Black is dominant, but balance the interface so it is not overwhelmingly dark or visually empty. Prefer matte surfaces, subtle transparency, restrained glass effects, natural soft shadows, thin neutral borders, clean spacing, elegant typography, and accessible contrast.
- Use a professional, modern, minimal, premium visual direction and an Apple/system-style sans-serif font stack.
- Prohibit neon, glow effects, colorful gradients, colored shadows, cyberpunk/game aesthetics, excessive blur, and unnecessary animation. Avoid generic AI dashboards, repetitive layouts, unsupported product claims, and fabricated customer reviews.
- Use relevant, high-quality imagery with natural lighting and neutral tones where appropriate. Use a restrained dark overlay or transparency only when needed for readable text. Avoid busy imagery behind forms, tables, and important dashboard data. Optimize images, verify usage rights and licences, and provide meaningful alt text for informative images.
- Architecture diagrams in technical documentation should use a light theme for readability; this does not change the dark application theme.
- Prioritize responsive layouts, accessible contrast, keyboard navigation, visible focus, meaningful labels, understandable loading and error states, and screen-reader compatibility.
- Primary inspiration: [WorkID landing page](https://kage.design/designs/workid-landing-page). Use its overall quality and composition as inspiration only. Never copy WorkID's branding, text, proprietary assets, or distinctive identity.
- The approved future landing page concept includes minimal navigation; a career-focused hero; product dashboard mockup; primary and secondary actions; feature cards with monochrome 3D imagery; how-it-works; final call to action; and professional footer. Do not build it until explicitly requested.

### Approved optional design references

- [Impeccable](https://github.com/pbakaus/impeccable): design and frontend quality guidance.
- [Anime.js](https://github.com/juliangarnier/anime): specialised animation sequences.
- [3D Icons](https://github.com/3dicons): potential monochrome 3D visual assets.
- [Motion](https://github.com/motiondivision/motion): React animation and interaction library. Prefer it as the primary animation library when appropriate.
- [Awesome DESIGN.md](https://github.com/VoltAgent/awesome-design-md): design-system references.
- [UIverse](https://uiverse.io/): UI component inspiration.
- [Unslop](https://github.com/heydamir/unslop): guidance to avoid generic AI-generated frontend output.
- Inspect any resource before integration. Check license and attribution requirements, adapt it to Rolestep, and consider performance and accessibility. Use Anime.js only when it offers a distinct benefit over Motion. Do not install every listed resource.

## 7. Multi-page navigation plan

The planned website uses Next.js App Router with these separate routes:

- `/` home
- `/features` product features
- `/how-it-works` how Rolestep works
- `/about` about Rolestep
- `/pricing` pricing information
- `/login` user login
- `/signup` user registration

When routes are implemented, each navigation item must work and use Next.js `Link` for internal navigation. The logo returns home. Direct route access, browser back/forward, a shared navigation bar and footer, active-route indication, and responsive mobile navigation are required. Do not make a single scrolling page stand in for these routes or add fake links. Authenticated dashboard routes are out of current scope and will be planned separately.

## 8. Security, privacy, and consequential actions

- Never commit `.env` files containing secrets. Provide `.env.example` with placeholders only. Use server-side environment variables for credentials.
- Validate user input and model output. Use safe SQLAlchemy queries, access controls, and secure authentication architecture when those steps are authorized.
- Enforce authentication, authorization, ownership checks, and permission checks on the FastAPI backend. Frontend-only controls are insufficient. Protect against SQL injection, cross-site scripting, cross-site request forgery, insecure direct object references, authentication bypass, brute-force attacks, and insecure file uploads using controls appropriate to each feature.
- Validate uploaded file type and size and protect CVs and personal documents at rest and in transit. Protect sessions, passwords, tokens, one-time codes, recovery codes, and browser state. Avoid logging sensitive personal information and apply appropriate API rate limits.
- Protect candidate documents and personal information. Treat job descriptions, imported content, URLs, and model output as untrusted.
- Require explicit user approval before external submissions or other consequential actions. Never submit an application without candidate approval.
- Do not fetch or scrape user-provided URLs unless explicitly requested and the source terms and network safety have been reviewed.
- Do not make live AI API requests in ordinary automated tests. Use mocks for provider behavior.
- Apply relevant UK GDPR and Data Protection Act 2018 principles, including lawfulness, fairness and transparency, purpose limitation, data minimisation, accuracy, storage limitation, integrity/confidentiality, and accountability. Establish an appropriate lawful basis for each purpose; consent is not the only possible lawful basis.
- Explain data collection and processing, define retention, and provide appropriate access, correction, export, and deletion mechanisms. Do not use another person's CV without appropriate permission and lawful basis. Documented controls do not alone establish legal compliance.
- Clearly separate consent to Copilot processing from approval to perform an external action. Consent to use Copilot never authorizes job application submission.

## 9. Development environment and verification

- Develop for Windows using Codex Desktop. Prefer PowerShell-safe commands and Windows paths.
- All Rolestep development belongs on the D: drive because C: drive space is critically low. Keep the project, dependencies, virtual environments, model/tool caches where configurable, generated artifacts, and development data on D:. Avoid writing project or cache data to C:; inspect cache locations before setup and request direction if a required tool cannot be kept off C:.
- Document setup, configuration, database migration, and testing instructions when implementation begins. Document required runtime and driver versions when known.
- Verify only what the current step requires. Report exact checks and honest outcomes. Distinguish planned, in-progress, implemented, tested, blocked, and deferred work. Never describe planned features as operational or claim production readiness or legal compliance without evidence.
- Keep Python caches, virtual environments, Node dependencies/build output, environment files, secrets, IDE temporary files, logs, generated artifacts, and SQL Server database/backup files out of Git. Do not ignore source code or important documentation.

## 10. Copilot and Manual operating modes

Rolestep is planned to provide two complementary modes:

- **Copilot mode:** users describe a career task in natural language. Copilot interprets the request, identifies appropriate existing specialist agents, coordinates them through LangGraph, calls shared application services, and presents progress and results. It asks for missing information where needed and maintains conversation history only under the applicable user choice, privacy, and retention rules.
- **Manual mode:** users can directly access individual product features such as CV/profile work, discovery, matching, research, preparation, tracking, interview preparation, and skills development without using Copilot.

Both modes must use the same FastAPI backend, authentication and authorization controls, shared application services, SQL Server database, validation, and business rules. Do not create separate business logic, permission systems, or databases for the two modes. Neither mode is currently implemented as a user-facing application.

Copilot is the product's user-facing interaction mode, not an additional agent or agent-orchestration framework. LangGraph performs agent workflow orchestration behind the shared backend. Do not introduce a separate AI provider or paid model to implement Copilot without a separate approved provider decision.

## 11. Shared application services and workflow records

Application services encapsulate reusable business logic; they are not agents. Planned service responsibilities include CV management, candidate profiles, job discovery and matching, company research, application preparation, browser-based application automation, tracking, interview preparation, and skills recommendations. Copilot workflows and Manual features call the same services. Agents must never bypass backend validation, ownership, or permissions.

Keep separate concepts for conversations, user requests, tasks, task steps, agent executions, approvals, results, and external actions. Do not treat every conversation as a task or assume consent to conversation processing authorizes a consequential action. Persist conversation or workflow information only where user value or operational need is demonstrated and after purpose, retention, access, and deletion rules are defined. Do not store raw prompts, CV content, provider payloads, tokens, or raw model output by default.

## 12. Browser automation and job applications

Playwright is the primary planned browser automation technology. It may navigate supported websites, enter user-approved information, and upload documents the user selected, but only within a controlled backend workflow. Prefer official employer APIs or supported integrations where available. Respect website terms, rate limits, access restrictions, and security controls. Never bypass CAPTCHAs, bot detection, or other access protections. Stop and request user assistance when a site is blocked, unsupported, or requires a restricted step. Protect browser authentication state and uploaded documents; never store passwords, cookies, or tokens in source control.

The future application workflow must keep preparation and submission distinct:

1. Job Discovery identifies a vacancy; Job Matching evaluates the specific vacancy snapshot against a specific candidate CV version; Application Preparation assembles the proposed application.
2. Obtain user permission to access and complete the supported website workflow. Upload only documents selected by the user.
3. Validate and present the complete application, including employer, job, CV, cover letter, and answers, for review.
4. Obtain a separate, explicit approval tied to that one employer, vacancy, and exact completed application. Bind the approval to an immutable application version or a cryptographic hash of the canonical submitted content, including the selected document versions and answers. FastAPI must verify the approval and that the exact approved version/hash still matches the submission immediately before submission; a frontend check is insufficient.
5. Any material change after approval must produce a new immutable version/hash and invalidate the prior approval. Present the changed application for review and approval again. Do not silently alter approved answers.
6. Let the user cancel before submission. Report failures accurately; when the outcome is uncertain, do not claim the application was submitted. Record relevant approval and submission events with data minimisation and retention controls.

Approval for one application never authorizes another. No agent, Copilot flow, or Playwright routine may submit without valid action-specific approval enforced by FastAPI.

## 13. GitHub Actions and controlled delivery

GitHub Actions is the planned CI/CD system; workflows are not currently configured. Hosting is undecided. Do not assume Vercel, Azure, AWS, GitHub Pages, or another provider, and do not introduce a hosting dependency without a separate approved decision.

Future CI should run appropriate checks on relevant pushes and pull requests. Use path filters and job dependencies when useful. Frontend checks may include dependency installation, lint, TypeScript, tests, and production builds. Backend checks may include dependency validation, lint, unit/API tests, and integration tests against SQL Server or mocks as appropriate. Once application flows exist, Playwright end-to-end tests should cover key workflows and confirm both approval and rejection paths, especially that submission cannot occur without valid approval. Add suitable dependency vulnerability and secret scanning; report useful test and build results. CI tests must not send real email, call live AI APIs, or submit applications.

Future deployment should support separate development, staging, and production environments. Production release must use tested builds, protected GitHub Environments or equivalent approval, protected credentials, deployment status, and a recovery/rollback plan. Do not deploy incomplete or untested changes.

For workflow security, use GitHub Secrets or environment secrets, least-privilege `GITHUB_TOKEN` permissions, and reviewed, verified third-party actions pinned to appropriate versions or commit SHAs. Never print secrets or include them in artifacts. Production credentials and environments must be protected.

Database changes must use reviewed, version-controlled SQL Server migrations, tested against non-production first. Plan backups and recovery; do not make destructive production changes without an approved migration and recovery plan. Never assume a GitHub-hosted runner can reach a private SQL Server instance. Design connectivity only after the hosting and database deployment environment are chosen.

This documentation task does not authorize workflow YAML, repository secrets/settings changes, environment configuration, hosting selection, or deployment. Wait for explicit approval before implementing CI/CD.

## 14. Documentation and current project state

Preserve existing documents and avoid duplicate files. Update the document relevant to each approved implementation step. Documentation may include `AGENTS.md`, `README.md`, architecture, agent responsibilities, API, database, security/privacy, testing, deployment, roadmap, and changelog material where it has a clear purpose. Record planned, in-progress, implemented, tested, blocked, and deferred status accurately; never invent progress or test results.

Repository evidence at the time of this instruction update shows a FastAPI baseline and registration/email-verification foundation, SQLAlchemy/pyodbc SQL Server connection support, a guarded authentication migration, a proposed database schema, and fake-backed authentication tests. The recorded Sprint 1 report says that the migration is unapplied, SQL Server pre-login verification failed, and a real email sender is not configured. Re-check the repository and current reports before relying on this status in a later task.

The Next.js frontend, Copilot UI, Manual feature UI, LangGraph agent workflows, Playwright automation, GitHub Actions workflows, hosting, and production deployment are not present in the inspected repository. Do not recreate existing backend files or assume planned systems are operational.

## 15. Scope boundaries and approvals

- Follow the user's explicit scope for each task. Do not implement future milestones, add speculative scaffolding, or make unrelated changes.
- A documentation-only task authorizes only the documents identified in that task; do not modify code, dependencies, integrations, workflows, hosting, or repository settings unless separately authorized.
- Treat a deployment, external submission, production database change, repository setting change, commit, and push as separately scoped actions. Obtain explicit user authorization before each action unless that exact action is already clearly authorized.
- After completing the approved scope, report the diff, verification, and any remaining blockers, then stop for review where the user requested it.
