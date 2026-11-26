# Rolestep Permanent Development Instructions

These instructions apply to this repository and every subdirectory. Follow the user's latest task-specific instructions, while preserving the product, security, budget, and step-by-step requirements below.

## 1. Product vision

- Product identifier: **ROLSTEP**. Display name: **Rolestep**.
- Rolestep is a profession-independent, AI-powered career and job-seeking platform. Its planned capabilities include employment discovery, job suitability analysis, application preparation, recruitment management, interview preparation, and offer evaluation.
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

## 3. Mandatory technical direction

- Frontend: Next.js App Router, TypeScript, and Tailwind CSS.
- Backend: Python, FastAPI, and a REST API architecture.
- Database: Microsoft SQL Server only.
- ORM/connectivity: SQLAlchemy with `pyodbc` and Microsoft's ODBC Driver for SQL Server.
- Do not use SQLite or PostgreSQL, including as a development or test database. Use a SQL Server test database or mocks where appropriate.
- For local development, consider SQL Server Express or Developer only after checking current licensing and installation requirements. Do not install SQL Server during a documentation-only step.
- Additional planned tools are Git, GitHub, VS Code, Playwright for future browser automation, and appropriate Python document-processing libraries. Do not install these automatically.
- Keep code beginner-friendly, maintainable, and proportionate to the current approved step.

## 4. AI and multi-agent architecture

- Approved providers are Google Gemini API and OpenRouter API, using models and account plans verified to be free at the time of use.
- The future agent system uses **LangGraph** with a central orchestrator and specialised agents. Agents share only appropriate candidate and application context through explicit structured workflow state and messages.
- Planned specialist roles:
  1. Career Strategist.
  2. Candidate Profile Analyst.
  3. CV and LinkedIn Agent.
  4. Company Research Agent.
  5. Job Discovery Agent.
  6. Job Matching Agent.
  7. Application Preparation Agent.
  8. Application Tracking Agent.
  9. Interview Coach.
  10. Offer Evaluation Agent.
- Agents must work with dynamic user preferences and must not impose profession restrictions or hardcoded job categories.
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
- Primary text and headings: `#F5F5F5`.
- Secondary grey text and captions: `#A3A3A3`.
- Dark charcoal surfaces: `#202020` and `#292929`.
- Neutral borders: `#383838` and `#505050`.
- Dark olive green: `#414A2D`, reserved **only** for temporary click animations and interaction feedback. Never use olive as a permanent accent, background, or static element color.
- Black is dominant, but balance the interface so it is not overwhelmingly dark or visually empty. Prefer matte surfaces, subtle transparency, restrained glass effects, natural soft shadows, thin neutral borders, clean spacing, elegant typography, and accessible contrast.
- Prohibit neon, glow or colored shadows, colorful gradients, purple/blue/red/orange or other accent colors, cyberpunk/game aesthetics, excessive blur, and excessive animation.
- Avoid generic AI-generated layouts. Prioritize responsive, accessible, professional SaaS quality.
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
- Protect candidate documents and personal information. Treat job descriptions, imported content, URLs, and model output as untrusted.
- Require explicit user approval before external submissions or other consequential actions. Never submit an application without candidate approval.
- Do not fetch or scrape user-provided URLs unless explicitly requested and the source terms and network safety have been reviewed.
- Do not make live AI API requests in ordinary automated tests. Use mocks for provider behavior.

## 9. Development environment and verification

- Develop for Windows using Codex Desktop. Prefer PowerShell-safe commands and Windows paths.
- All Rolestep development belongs on the D: drive because C: drive space is critically low. Keep the project, dependencies, virtual environments, model/tool caches where configurable, generated artifacts, and development data on D:. Avoid writing project or cache data to C:; inspect cache locations before setup and request direction if a required tool cannot be kept off C:.
- Document setup, configuration, database migration, and testing instructions when implementation begins. Document required runtime and driver versions when known.
- Verify only what the current step requires. Report exact checks and honest outcomes. Never imply that application code, APIs, database, or agents exist during this Step 2 milestone.
- Keep Python caches, virtual environments, Node dependencies/build output, environment files, secrets, IDE temporary files, logs, generated artifacts, and SQL Server database/backup files out of Git. Do not ignore source code or important documentation.

## Step 2 boundary

Step 2 consists only of repository initialization and the root `AGENTS.md`, `README.md`, and `.gitignore`. Do not create frontend code, backend code, database tables, AI agents, routes, integrations, or a landing page, and do not install dependencies. Stop after Step 2 verification and wait for the user's approval before Step 3.
