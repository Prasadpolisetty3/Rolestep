# Rolestep Database Schema Design

**Status:** Proposal for review; not implemented
**Database:** Microsoft SQL Server 2022
**Scope:** Initial relational design for job search and career management

This document proposes a minimum useful schema for the product vision recorded in `README.md` and `AGENTS.md`. It is not a migration or authorization to create database objects. Names use lowercase `snake_case` for compatibility with SQLAlchemy conventions.

The proposal contains **28 tables**. The release labels below are a proposed scope review, not an approved build plan. `Essential initial release` means the minimum persistence for account-controlled job discovery, saved vacancies, CV evidence, and explainable matching. `Later release` means a valuable feature whose tables can wait until that workflow is approved. `Conditional` means do not add persistence unless a demonstrated user, recovery, security, or operational need exists.

| Proposed release | Tables |
|---|---|
| Essential initial release (16) | `user_accounts`, `user_profiles`, `user_preferences`, `user_privacy_events`, `account_deletion_requests`, `resume_documents`, `resume_versions`, `skills`, `user_skills`, `job_sources`, `job_listings`, `job_listing_versions`, `saved_jobs`, `match_results`, `match_evidence`, `match_skill_gaps` |
| Later release (9) | `cover_letters`, `cover_letter_versions`, `job_applications`, `application_status_events`, `interviews`, `interview_prep_plans`, `interview_prep_items`, `learning_recommendations`, `job_offers` |
| Conditional (3) | `agent_workflows`, `agent_steps`, `audit_events` |

This classification should be revisited against the approved MVP acceptance criteria. In particular, match tables are essential only if matching is included in the first release; workflow/step/audit history is intentionally excluded from the baseline unless its value is demonstrated.

## 1. Architecture overview

The planned Next.js App Router frontend calls the Python/FastAPI REST API. The API authenticates the user, validates and authorizes each request, and accesses SQL Server through the existing SQLAlchemy 2.x engine, `pyodbc`, ODBC Driver 18, and request-scoped `get_db_session` dependency. SQL Server remains the sole application database.

For an AI-assisted workflow, FastAPI supplies only the minimum authorized context to the central LangGraph orchestrator. The orchestrator calls the existing specialist roles, validates and labels their outputs, and returns results to the API. Durable product records (for example, a user's selected CV version, a saved match, or an application status) belong in SQL Server. Raw prompts, full provider responses, and temporary working context should normally remain in process memory only and be discarded after a workflow. Persist limited workflow status and operational metadata only when needed for recovery, support, or quota accounting.

Every request must be scoped to the authenticated `user_id`; a client-supplied user ID is never proof of access. Repository queries should use SQLAlchemy parameters and include the ownership predicate. SQL Server row-level security may be evaluated later, but it is not a substitute for API authorization. The current backend has no account/authentication system or ORM models; this proposal does not add them.

### Ten planned agents and their data responsibilities

The names below preserve the existing architecture and are not proposed as separate database services or tables.

| Existing agent | Main responsibility | Relevant records |
|---|---|---|
| Career Strategist | Help the user clarify career direction and goals | `user_profiles`, `user_preferences`, `user_skills`, `learning_recommendations` |
| Candidate Profile Analyst | Organize candidate evidence and identify profile gaps | `resume_versions`, `user_skills`, `match_skill_gaps` |
| CV and LinkedIn Agent | Suggest evidence-based CV/profile improvements | `resume_versions`, `cover_letter_versions` where a user explicitly asks for drafting context |
| Company Research Agent | Summarize employer information with sources | `job_listing_versions` source/employer snapshots; research results should be transient unless a later feature defines a durable record |
| Job Discovery Agent | Find and normalize relevant vacancies | `job_sources`, `job_listings`, `job_listing_versions`, `user_preferences`, `saved_jobs` |
| Job Matching Agent | Compare one immutable vacancy snapshot with one immutable CV version | `match_results`, `match_evidence`, `match_skill_gaps`, `user_skills` |
| Application Preparation Agent | Prepare application material for user review | `job_applications`, `cover_letters`, `cover_letter_versions`, `resume_versions` |
| Application Tracking Agent | Help track stages and follow-ups | `job_applications`, `application_status_events` |
| Interview Coach | Prepare for a specific interview | `interviews`, `interview_prep_plans`, `interview_prep_items` |
| Offer Evaluation Agent | Help compare user-recorded offer terms and trade-offs | `job_offers`, `job_applications`, and the exact `job_listing_versions` |

`agent_workflows` and `agent_steps` are conditional operational records, not agent definitions or a required part of the initial schema. If later approved, `agent_steps.agent_key` must use exactly the stable keys in its table definition; those keys map one-to-one to the ten names above and do not create, merge, or rename agents.

## 2. Entity relationship overview

```mermaid
erDiagram
    user_accounts ||--o| user_profiles : has
    user_accounts ||--o{ user_preferences : sets
    user_accounts ||--o{ user_privacy_events : records
    user_accounts ||--o{ account_deletion_requests : requests
    user_accounts ||--o{ resume_documents : owns
    resume_documents ||--|{ resume_versions : versions
    resume_documents ||--o| resume_versions : current_version
    user_accounts ||--o{ user_skills : records
    skills ||--o{ user_skills : describes
    job_sources ||--o{ job_listings : publishes
    job_listings ||--|{ job_listing_versions : snapshots
    job_listings ||--o| job_listing_versions : current_version
    user_accounts ||--o{ saved_jobs : saves
    job_listings ||--o{ saved_jobs : bookmarked
    job_listing_versions ||--o{ saved_jobs : saved_snapshot
    user_accounts ||--o{ match_results : receives
    job_listing_versions ||--o{ match_results : matched_snapshot
    resume_versions ||--o{ match_results : evaluates
    match_results ||--o{ match_evidence : explains
    match_results ||--o{ match_skill_gaps : identifies
    skills ||--o{ match_skill_gaps : names
    user_accounts ||--o{ cover_letters : owns
    job_listing_versions ||--o{ cover_letters : target_snapshot
    cover_letters ||--|{ cover_letter_versions : versions
    cover_letters ||--o| cover_letter_versions : current_version
    user_accounts ||--o{ job_applications : submits
    job_listing_versions ||--o{ job_applications : applied_snapshot
    match_results ||--o{ job_applications : preparation_basis
    resume_versions ||--o{ job_applications : submitted_cv
    cover_letter_versions ||--o{ job_applications : submitted_letter
    job_applications ||--o{ job_offers : may_receive
    job_applications ||--o{ application_status_events : tracks
    job_applications ||--o{ interviews : includes
    interviews ||--o{ interview_prep_plans : prepares
    interview_prep_plans ||--o{ interview_prep_items : contains
    user_accounts ||--o{ learning_recommendations : receives
    match_skill_gaps ||--o{ learning_recommendations : addresses
    user_accounts ||--o{ agent_workflows : starts_if_enabled
    agent_workflows ||--o{ agent_steps : contains
    user_accounts ||--o{ audit_events : acts
```

All one-to-many relationships have a required foreign key on the child unless marked optional in the table definitions. `user_profiles` is one-to-zero-or-one per account. Account deletion requests may outlive the account and therefore keep a nullable user reference.

## 3. Conventions and shared rules

- **Keys:** use `uniqueidentifier` primary keys with a server-side `NEWSEQUENTIALID()` default for high-volume GUID entities; use `bigint IDENTITY(1,1)` for simple catalogue/event keys. Generate GUIDs in SQLAlchemy or SQL Server consistently per table. `user_accounts.user_id` is the ownership root.
- **Time:** use `datetime2(3)` UTC timestamps. Store a user-selected timezone as an IANA timezone string (`nvarchar(100)`); do not infer it from a location. Use `date` for date-only values.
- **Text:** use `nvarchar` for user-facing/unicode text. Use `nvarchar(max)` only for necessary document text or structured JSON. Validate and cap lengths in FastAPI.
- **JSON:** where used, use `nvarchar(max)` plus `CHECK (ISJSON(column)=1)` and Pydantic validation. JSON is for flexible preferences or explainability payloads, not for replacing relational ownership, status, or frequently queried fields.
- **Money:** use `decimal(19,4)` with an explicit ISO currency code (`char(3)`); do not assume GBP.
- **Tenant ownership:** every user-owned row carries `user_id`. Where one user-owned record references another, add a composite `UNIQUE(user_id, resource_id)` key on the parent and a composite foreign key `(user_id, resource_id)` on the child. This prevents cross-user references at the database boundary. All repository reads/writes also filter by authenticated `user_id`.
- **Version selection:** logical CV, cover-letter, and vacancy rows have a nullable current-version pointer. The pointer is set only after a version row exists and is changed atomically with version creation. CV matches, saved vacancies, and applications store the exact version IDs they used; they never resolve through the mutable current pointer when read later. Version rows are immutable snapshots; a new revision creates a new row.
- **Deletes:** use `NO ACTION` for important history and links unless an explicitly reviewed purge plan handles dependencies. Do not rely on broad cascading deletes. Deactivate before purge; process deletion transactionally and record only the minimum deletion receipt.
- **Optimistic concurrency:** add `rowversion` to mutable account/profile/application rows where simultaneous edits are possible.
- Proposed check constraints/enums are illustrative values to validate in implementation review; they are not SQL to execute now.

## 4. Proposed tables and columns

Notation: **PK** primary key; **FK** foreign key; **UQ** unique; **NN** not null; **NULL** nullable. Unless stated otherwise, columns are `NN`. Foreign keys to `user_accounts.user_id` provide tenant ownership. Referenced IDs in user-owned tables should use the composite tenant foreign-key rule above.

### 4.1 `user_accounts` — authentication identity and lifecycle

One account per person. Passwords are never stored in recoverable form. If a third-party identity provider is later chosen, store provider subject identifiers in a separately reviewed identity table rather than provider credentials.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `user_id` | `uniqueidentifier` | PK, NN | Account identifier |
| `email_normalized` | `nvarchar(320)` | UQ, NN | Normalized sign-in/contact identifier |
| `password_hash` | `nvarchar(255)` | NULL | Strong adaptive hash only, if local password authentication is approved |
| `account_status` | `nvarchar(20)` | NN | `pending`, `active`, `suspended`, or `closed` |
| `email_verified_at` | `datetime2(3)` | NULL | Verification time |
| `created_at` | `datetime2(3)` | NN | Creation time |
| `updated_at` | `datetime2(3)` | NN | Last account change |
| `last_login_at` | `datetime2(3)` | NULL | Operational timestamp |
| `closed_at` | `datetime2(3)` | NULL | Deactivation timestamp |
| `row_version` | `rowversion` | NN | Concurrency token |

**Indexes/constraints:** unique index on normalized email; check `account_status`; check that local-password accounts have a hash only after the authentication model is decided. Email is personal data; `password_hash` is highly sensitive authentication material. Do not store passwords, reset tokens, API keys, or provider secrets here.

### 4.2 `user_profiles` — user-editable career profile

One-to-zero-or-one per account. Keep the profile deliberately broad and profession-independent.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `user_id` | `uniqueidentifier` | PK, FK → `user_accounts` | Shared primary/foreign key |
| `display_name` | `nvarchar(120)` | NULL | Name shown in the product |
| `headline` | `nvarchar(240)` | NULL | User-written career headline |
| `summary` | `nvarchar(max)` | NULL | User-authored profile summary |
| `country_code` | `nvarchar(10)` | NULL | User-supplied country/region code; not a fixed occupational taxonomy |
| `location_text` | `nvarchar(200)` | NULL | User-supplied location or remote preference |
| `timezone_name` | `nvarchar(100)` | NULL | IANA timezone, if supplied |
| `created_at` | `datetime2(3)` | NN | Creation time |
| `updated_at` | `datetime2(3)` | NN | Last edit |
| `row_version` | `rowversion` | NN | Concurrency token |

**Indexes:** PK is sufficient initially; add search indexes only after a product requirement. Name, location, and summary are personal data.

### 4.3 `user_preferences` — flexible job-search settings

One row per preference key, so new preference types do not require schema migrations or fixed job categories.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `preference_id` | `bigint IDENTITY(1,1)` | PK, NN | Row identifier |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `preference_key` | `nvarchar(100)` | NN | Stable key, e.g. `target_titles` or `work_modes` |
| `value_json` | `nvarchar(max)` | NN | Validated JSON value |
| `created_at` | `datetime2(3)` | NN | Creation time |
| `updated_at` | `datetime2(3)` | NN | Last edit |

**Constraints/indexes:** unique `(user_id, preference_key)`; `ISJSON(value_json)=1`; index `(user_id, preference_key)`. Values can reveal career intent, salary expectations, location, or work eligibility and are personal data.

### 4.4 `user_privacy_events` — notice, consent, and withdrawal history

Append-only history for consent where consent is the chosen legal basis and for recording privacy notices. Do not mislabel necessary service processing as consent. The controller's processing-purpose register and legal review determine the applicable lawful basis.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `privacy_event_id` | `uniqueidentifier` | PK, NN | Event identifier |
| `user_id` | `uniqueidentifier` | FK, NN | Account concerned |
| `purpose_code` | `nvarchar(80)` | NN | Specific processing purpose |
| `event_type` | `nvarchar(30)` | NN | `notice_acknowledged`, `consent_granted`, or `consent_withdrawn` |
| `legal_basis_code` | `nvarchar(40)` | NN | Recorded basis for the purpose (for example consent or contract), subject to legal review |
| `notice_version` | `nvarchar(40)` | NN | Version of notice/purpose text shown |
| `occurred_at` | `datetime2(3)` | NN | UTC event time |
| `capture_method` | `nvarchar(40)` | NULL | UI/API process identifier, not free-form tracking data |

**Indexes/constraints:** index `(user_id, purpose_code, occurred_at DESC)`; check event types. Avoid storing full IP address, page telemetry, or copies of the notice text in each event. The event is personal data while linked to an account.

### 4.5 `account_deletion_requests` — erasure request workflow

Keep only an operational receipt and status; do not copy email, CV text, or request body into this table.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `deletion_request_id` | `uniqueidentifier` | PK, NN | Receipt identifier |
| `user_id` | `uniqueidentifier` | FK, NULL | Set null after account erasure so the receipt does not retain the account identity |
| `requested_at` | `datetime2(3)` | NN | Request time |
| `status` | `nvarchar(20)` | NN | `requested`, `in_progress`, `completed`, or `rejected` |
| `detached_at` | `datetime2(3)` | NULL | Time the user link was removed before account deletion |
| `completed_at` | `datetime2(3)` | NULL | Completion time |
| `completion_code` | `nvarchar(40)` | NULL | Non-identifying outcome code |

**Indexes:** `(status, requested_at)` for the limited operations queue. The request/user link is personal data until erased. Before erasing the account, in the same controlled deletion transaction, set `user_id=NULL` and `detached_at` to the UTC detachment time, then delete the account and its other approved data. The FK uses `NO ACTION`; detachment is explicit and verified, not an automatic cascade. Retain only the detached receipt/status for a documented, reviewed operational/legal period.

### 4.6 `resume_documents` — logical CV/resume records

Groups a user's versions without requiring file bytes inside SQL Server.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `resume_id` | `uniqueidentifier` | PK, NN | Logical document identifier |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `current_version_id` | `uniqueidentifier` | FK, NULL | Explicit selected version; composite FK below |
| `display_name` | `nvarchar(160)` | NN | User label |
| `is_archived` | `bit` | NN | User archive state |
| `created_at` | `datetime2(3)` | NN | Creation time |
| `updated_at` | `datetime2(3)` | NN | Last change |

**Indexes/constraints:** `(user_id, is_archived, updated_at DESC)`; unique `(user_id, resume_id)`; composite FK `(user_id, resume_id, current_version_id)` to `resume_versions(user_id, resume_id, resume_version_id)`, whose parent columns are unique. SQL Server permits the nullable pointer to remain unset while the first version is created. Set it to the chosen version in the same transaction after that version exists. Labels can be personal; linked versions contain highly sensitive employment/profile data.

### 4.7 `resume_versions` — immutable CV version metadata and parsed content

One row per uploaded or explicitly saved revision. File storage is outside the relational database; its provider/location is an unresolved decision. `storage_key` must be an opaque private object identifier, never a public URL. Encrypt documents at rest and in transit. `extracted_text` is optional and sensitive; keep it only if a product feature needs it.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `resume_version_id` | `uniqueidentifier` | PK, NN | Version identifier |
| `resume_id` | `uniqueidentifier` | FK, NN | Logical CV |
| `user_id` | `uniqueidentifier` | FK, NN | Owner, also enforces composite tenant FK |
| `version_number` | `int` | NN | Monotonically increasing per logical document |
| `storage_key` | `nvarchar(500)` | NULL | Opaque private file-storage reference |
| `original_file_name` | `nvarchar(255)` | NULL | Display/audit metadata; sanitize before display |
| `media_type` | `nvarchar(100)` | NULL | Validated MIME type |
| `file_size_bytes` | `bigint` | NULL | Upload size |
| `content_sha256` | `char(64)` | NULL | Integrity/deduplication hash, not proof of authenticity |
| `extracted_text` | `nvarchar(max)` | NULL | Parsed text only where needed; highly sensitive |
| `created_at` | `datetime2(3)` | NN | Upload/save time |
| `retention_until` | `datetime2(3)` | NULL | Optional scheduled purge date |

**Constraints/indexes:** unique `(resume_id, version_number)`; unique `(user_id, resume_version_id)` and `(user_id, resume_id, resume_version_id)`; composite FK `(user_id, resume_id)` to `resume_documents`. Index `(user_id, created_at DESC)`. Restrict file types/size in API; scan uploads; do not put raw binary data or publicly accessible links in this table. Once inserted, a version's content and metadata are immutable; corrections create a new version. Matches always reference the exact version, not `current_version_id`.

### 4.8 `skills` — small shared skill vocabulary

User-generated/imported vocabulary, not a hardcoded list of professions. Store only normalized names needed for matching; merge/alias policy is deferred.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `skill_id` | `bigint IDENTITY(1,1)` | PK, NN | Skill identifier |
| `display_name` | `nvarchar(160)` | NN | Human-readable skill |
| `normalized_name` | `nvarchar(160)` | UQ, NN | Case/spacing-normalized comparison value |
| `created_at` | `datetime2(3)` | NN | First recorded |

**Indexes:** unique index on `normalized_name`; review normalization/collation before implementation. A skill label alone is not special-category data, but its association with a named user is personal data.

### 4.9 `user_skills` — user skill statements and evidence

Associates a user-provided or extracted skill with its provenance. Do not treat model inference as a verified qualification.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `user_skill_id` | `uniqueidentifier` | PK, NN | Association identifier |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `skill_id` | `bigint` | FK, NN | Shared skill label |
| `source_type` | `nvarchar(30)` | NN | `user_entered` or `resume_extracted` |
| `resume_version_id` | `uniqueidentifier` | FK, NULL | Required only for `resume_extracted` evidence |
| `user_confirmed_at` | `datetime2(3)` | NULL | User confirmation; does not create a duplicate row |
| `proficiency_label` | `nvarchar(40)` | NULL | User-controlled/free-scale descriptor; avoid implying validated proficiency |
| `years_experience` | `decimal(5,2)` | NULL | Optional user estimate |
| `evidence_note` | `nvarchar(1000)` | NULL | Minimal user-confirmed evidence note |
| `created_at` | `datetime2(3)` | NN | Record time |
| `updated_at` | `datetime2(3)` | NN | Last change |

**Constraints/indexes:** FK `skill_id` to `skills`; composite FK `(user_id, resume_version_id)` to `resume_versions`; check that `user_entered` has null `resume_version_id` and `resume_extracted` has a non-null version. Unique manual skill per user: filtered unique `(user_id, skill_id)` where `source_type='user_entered'`; unique extracted skill per source version: filtered unique `(user_id, skill_id, resume_version_id)` where `source_type='resume_extracted'`. A user confirming an extracted skill sets `user_confirmed_at` on that same row. Add `(user_id, skill_id)` for lookup. Evidence notes and version links can contain sensitive career details.

### 4.10 `job_sources` — provenance for vacancy sources

One row per approved source/provider integration. This does not itself authorize scraping or bypass source terms.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `job_source_id` | `int IDENTITY(1,1)` | PK, NN | Source identifier |
| `source_key` | `nvarchar(80)` | UQ, NN | Stable internal identifier |
| `display_name` | `nvarchar(160)` | NN | Source label displayed to user |
| `source_home_url` | `nvarchar(2048)` | NULL | Source homepage |
| `terms_url` | `nvarchar(2048)` | NULL | Terms reference |
| `is_enabled` | `bit` | NN | Operational availability |
| `created_at` | `datetime2(3)` | NN | Registry time |

**Indexes:** unique `source_key`; no user personal data expected. Review source licensing, terms, attribution, and lawful access per integration.

### 4.11 `job_listings` — logical sourced vacancy identity

Stable source/listing identity only. Mutable vacancy content and status live in immutable `job_listing_versions` rows. The current pointer is for discovery display; saved jobs, matches, and applications keep an exact version reference.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `job_listing_id` | `uniqueidentifier` | PK, NN | Internal listing identifier |
| `job_source_id` | `int` | FK, NN | Source provenance |
| `source_job_key` | `nvarchar(300)` | NULL | Source's stable listing ID, if provided |
| `current_version_id` | `uniqueidentifier` | FK, NULL | Explicit current snapshot pointer; composite FK below |
| `created_at` | `datetime2(3)` | NN | First-seen time |

**Constraints/indexes:** filtered unique `(job_source_id, source_job_key)` when `source_job_key IS NOT NULL`; FK to shared `job_sources`; composite current-version FK `(job_listing_id, current_version_id)` to the unique key `job_listing_versions(job_listing_id, job_listing_version_id)`. The nullable pointer supports initial insert; set it only after a version is created. Source identity is shared data, not a user's saved-job state.

### 4.12 `job_listing_versions` — immutable vacancy snapshots

Each refresh that changes source content creates a new snapshot; unchanged content may reuse the current version when its fingerprint and source policy permit. Existing versions are never overwritten. Display `job_listings.current_version_id` for discovery, while any saved or evaluated record retains its own version ID.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `job_listing_version_id` | `uniqueidentifier` | PK, NN | Snapshot identifier |
| `job_listing_id` | `uniqueidentifier` | FK, NN | Logical source listing |
| `version_number` | `int` | NN | Increasing per logical listing |
| `source_url` | `nvarchar(2048)` | NN | Original vacancy URL |
| `employer_name_snapshot` | `nvarchar(240)` | NULL | Employer as represented by source |
| `job_title` | `nvarchar(300)` | NN | Source title at retrieval |
| `location_text` | `nvarchar(300)` | NULL | Source location at retrieval |
| `work_mode` | `nvarchar(40)` | NULL | Source-reported work mode |
| `description_text` | `nvarchar(max)` | NN | Source description snapshot; untrusted third-party content |
| `currency_code` | `char(3)` | NULL | ISO currency where disclosed |
| `salary_min` | `decimal(19,4)` | NULL | Source-reported lower bound |
| `salary_max` | `decimal(19,4)` | NULL | Source-reported upper bound |
| `salary_period` | `nvarchar(20)` | NULL | `hour`, `day`, `week`, `month`, `year`, `contract`, or `unknown` |
| `posted_at` | `datetime2(3)` | NULL | Source-reported posting time |
| `expires_at` | `datetime2(3)` | NULL | Source-reported expiry time |
| `retrieved_at` | `datetime2(3)` | NN | Snapshot retrieval time |
| `content_sha256` | `char(64)` | NULL | Change-detection fingerprint |
| `listing_status` | `nvarchar(20)` | NN | `open`, `expired`, `removed`, or `unknown` |

**Constraints/indexes:** unique `(job_listing_id, version_number)` and `(job_listing_id, job_listing_version_id)`; FK `job_listing_id` to `job_listings`; checks salary minimum is not greater than maximum, `currency_code` is present when a salary amount exists, `salary_period` is present and one of the listed values when any salary amount exists (use `unknown` when source omits frequency), and status is allowed. Index `(job_listing_id, retrieved_at DESC)` and `(listing_status, retrieved_at DESC)`. `contract` means a whole fixed-term contract amount, not an annualized rate. Do not annualize or compare salaries across different/missing periods without explicit, transparent normalization. Never execute `source_url` or treat listing text as instructions.

### 4.13 `saved_jobs` — user's saved vacancy snapshot

Bookmarks are independent of application records. Saving a vacancy does not claim that the user applied; starting an application is a later, explicit action. The saved row captures the version the user chose, while the logical listing can still point to a newer current version.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `saved_job_id` | `uniqueidentifier` | PK, NN | Bookmark identifier |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `job_listing_id` | `uniqueidentifier` | FK, NN | Logical listing |
| `job_listing_version_id` | `uniqueidentifier` | FK, NN | Exact snapshot saved |
| `saved_at` | `datetime2(3)` | NN | Save time |
| `user_notes` | `nvarchar(1000)` | NULL | Optional user note |

**Constraints/indexes:** unique `(user_id, job_listing_id)`; composite FK `(job_listing_id, job_listing_version_id)` to `job_listing_versions`; FK `user_id` to account and `job_listing_id` to logical listing; index `(user_id, saved_at DESC)`. At save time, use the current version ID then store it unchanged; update only on an explicit user refresh/re-save action. Delete the bookmark when the user unsaves it; do not delete the shared vacancy or its versions. Notes and saved-job interests are personal data.

### 4.14 `match_results` — versioned job-to-candidate analysis

One row per analysis run. Preserve which vacancy and CV version were compared so later edits do not silently rewrite prior results. A score is advisory, not an employment prediction or hiring decision.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `match_result_id` | `uniqueidentifier` | PK, NN | Result identifier |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `job_listing_id` | `uniqueidentifier` | FK, NN | Compared listing |
| `job_listing_version_id` | `uniqueidentifier` | FK, NN | Exact immutable vacancy snapshot analyzed |
| `resume_version_id` | `uniqueidentifier` | FK, NN | Candidate version analyzed |
| `score` | `decimal(5,2)` | NULL | Optional 0.00–100.00 comparative score; never a hiring probability |
| `confidence` | `decimal(5,4)` | NULL | Optional 0.0000–1.0000 estimate of output reliability; not calibrated unless validated |
| `summary` | `nvarchar(2000)` | NULL | Concise generated explanation |
| `explanation_json` | `nvarchar(max)` | NULL | Structured evidence/reasoning references validated by API |
| `model_provider` | `nvarchar(40)` | NULL | Provider label only, never secret/key |
| `model_name` | `nvarchar(160)` | NULL | Model identifier |
| `created_at` | `datetime2(3)` | NN | Analysis time |

**Constraints/indexes:** unique `(user_id, match_result_id)` for tenant-safe child references; FK `job_listing_id` to logical listing and composite `(job_listing_id, job_listing_version_id)` to `job_listing_versions`; composite `(user_id, resume_version_id)` to `resume_versions`; FK `user_id` to `user_accounts`; checks `score IS NULL OR (score >= 0.00 AND score <= 100.00)`, `confidence IS NULL OR (confidence >= 0.0000 AND confidence <= 1.0000)`, and valid JSON when non-null. Indexes `(user_id, created_at DESC)` and `(user_id, job_listing_version_id, created_at DESC)`. Nullable values mean not computed/not available, not zero. A score is relative to a documented matching rubric; confidence is model uncertainty only and must not be presented as a calibrated probability without validation. Summary/explanation may reveal CV details and must be treated as sensitive personal data. The immutable foreign keys prevent newer job/CV versions from changing prior results.

### 4.15 `match_evidence` — explanation items for a match

Separates specific supporting/limiting evidence from a single opaque score. Store only excerpts necessary to make a result reviewable; prefer references to source fields/skills over duplicating CV content.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `match_evidence_id` | `uniqueidentifier` | PK, NN | Evidence item identifier |
| `match_result_id` | `uniqueidentifier` | FK, NN | Parent result |
| `user_id` | `uniqueidentifier` | FK, NN | Tenant owner |
| `evidence_type` | `nvarchar(30)` | NN | `strength`, `gap`, `requirement`, or `uncertainty` |
| `candidate_reference` | `nvarchar(300)` | NULL | Resume section/skill reference, not a public URL |
| `job_reference` | `nvarchar(300)` | NULL | Requirement heading/source reference |
| `candidate_excerpt` | `nvarchar(1000)` | NULL | Minimal supporting text, if needed |
| `job_excerpt` | `nvarchar(1000)` | NULL | Minimal matching job text, if needed |
| `explanation` | `nvarchar(1000)` | NN | Short reason and uncertainty |

**Indexes:** `(user_id, match_result_id)`; composite FK `(user_id, match_result_id)`. Candidate excerpts are highly sensitive and should be avoided where references suffice.

### 4.16 `match_skill_gaps` — identified skill-gap analysis

One item per skill within a match result. It records analysis, not a definitive claim that a candidate lacks a skill.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `match_skill_gap_id` | `uniqueidentifier` | PK, NN | Gap identifier |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `match_result_id` | `uniqueidentifier` | FK, NN | Relevant comparison |
| `skill_id` | `bigint` | FK, NULL | Matched vocabulary item when available |
| `skill_label_snapshot` | `nvarchar(160)` | NN | Label at analysis time |
| `gap_status` | `nvarchar(30)` | NN | `not_evidenced`, `partially_evidenced`, or `needs_user_review` |
| `importance` | `nvarchar(20)` | NULL | Model/user assessment with explicit semantics to define |
| `explanation` | `nvarchar(1000)` | NULL | Evidence-based reason |
| `created_at` | `datetime2(3)` | NN | Analysis time |

**Indexes/constraints:** unique `(user_id, match_skill_gap_id)` for tenant-safe recommendation references; `(user_id, match_result_id)`; composite FK to match and optional shared FK to skill; check status values. Text is derived personal data and may reveal inferred career capabilities.

### 4.17 `cover_letters` — logical cover letter records

Groups editable versions for a particular target vacancy, or a general-purpose letter if no job is linked.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `cover_letter_id` | `uniqueidentifier` | PK, NN | Logical letter identifier |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `job_listing_id` | `uniqueidentifier` | FK, NULL | Logical target vacancy when specific |
| `job_listing_version_id` | `uniqueidentifier` | FK, NULL | Exact vacancy snapshot used for this letter |
| `current_version_id` | `uniqueidentifier` | FK, NULL | Explicit selected letter revision; composite FK below |
| `title` | `nvarchar(160)` | NN | User label |
| `created_at` | `datetime2(3)` | NN | Creation time |
| `updated_at` | `datetime2(3)` | NN | Last edit |

**Indexes/constraints:** `(user_id, updated_at DESC)`; unique `(user_id, cover_letter_id)`; composite FK `(user_id, cover_letter_id, current_version_id)` to `cover_letter_versions(user_id, cover_letter_id, cover_letter_version_id)`. The pointer is nullable until the first version is inserted and then updated in that transaction. If a vacancy is linked, both logical and version IDs must be set and must agree with the immutable version; otherwise both are null. Clear the pointer only through a reviewed deletion workflow. Title and link to a job are personal application data.

### 4.18 `cover_letter_versions` — immutable letter revisions

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `cover_letter_version_id` | `uniqueidentifier` | PK, NN | Revision identifier |
| `cover_letter_id` | `uniqueidentifier` | FK, NN | Parent letter |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `version_number` | `int` | NN | Revision sequence |
| `body_text` | `nvarchar(max)` | NN | User-approved draft text |
| `origin` | `nvarchar(20)` | NN | `user_written` or `ai_draft` |
| `created_at` | `datetime2(3)` | NN | Creation time |

**Constraints/indexes:** unique `(cover_letter_id, version_number)`; unique `(user_id, cover_letter_version_id)` and `(user_id, cover_letter_id, cover_letter_version_id)`; composite FK `(user_id, cover_letter_id)` to `cover_letters`; index `(user_id, created_at DESC)`. Existing revision content is immutable; update the parent `current_version_id` only after saving a new revision. Applications reference the exact version. Text may contain extensive personal data. Persist AI drafts only when the user chooses to save them.

### 4.19 `job_applications` — user's application record

One application record per user/job submission attempt; repeated applications to the same vacancy can remain distinct when intentional.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `job_application_id` | `uniqueidentifier` | PK, NN | Application identifier |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `job_listing_id` | `uniqueidentifier` | FK, NN | Logical target vacancy |
| `job_listing_version_id` | `uniqueidentifier` | FK, NN | Exact vacancy snapshot applied to |
| `match_result_id` | `uniqueidentifier` | FK, NULL | Match used for preparation |
| `resume_version_id` | `uniqueidentifier` | FK, NULL | CV version used |
| `cover_letter_version_id` | `uniqueidentifier` | FK, NULL | Letter version used |
| `status` | `nvarchar(30)` | NN | `preparing`, `applied`, `interviewing`, `offered`, `rejected`, `withdrawn`, or `closed` |
| `applied_at` | `datetime2(3)` | NULL | User-reported submission time |
| `follow_up_at` | `datetime2(3)` | NULL | Optional reminder time |
| `user_notes` | `nvarchar(2000)` | NULL | User notes |
| `created_at` | `datetime2(3)` | NN | Creation time |
| `updated_at` | `datetime2(3)` | NN | Last change |
| `row_version` | `rowversion` | NN | Concurrency token |

**Indexes/constraints:** unique `(user_id, job_application_id)` for tenant-safe child references; `(user_id, status, updated_at DESC)`; `(user_id, follow_up_at)` filtered where non-null; FKs to logical listing plus composite `(job_listing_id, job_listing_version_id)` to the exact snapshot; composite FKs `(user_id, match_result_id)`, `(user_id, resume_version_id)`, and `(user_id, cover_letter_version_id)` to their exact user-owned records; user FK. A matching application status check excludes `saved`; bookmarks belong only in `saved_jobs`. No external application is submitted by storing a row. No newer listing/CV/letter version can silently change the linked application materials. Notes and linked CV/letter are sensitive employment data.

### 4.20 `application_status_events` — application stage history

Append-only status changes for an application.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `application_status_event_id` | `bigint IDENTITY(1,1)` | PK, NN | Event identifier |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `job_application_id` | `uniqueidentifier` | FK, NN | Application |
| `old_status` | `nvarchar(30)` | NULL | Previous state (null for first event) |
| `new_status` | `nvarchar(30)` | NN | New state |
| `occurred_at` | `datetime2(3)` | NN | UTC time |
| `note` | `nvarchar(1000)` | NULL | Optional minimal user note |

**Indexes:** `(user_id, job_application_id, occurred_at)`; composite FK `(user_id, job_application_id)` to `job_applications(user_id, job_application_id)`. Notes can be personal; no raw recruiter communications by default.

### 4.21 `interviews` — scheduled or completed interview events

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `interview_id` | `uniqueidentifier` | PK, NN | Interview identifier |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `job_application_id` | `uniqueidentifier` | FK, NN | Related application |
| `stage_label` | `nvarchar(120)` | NULL | User/source-reported stage |
| `scheduled_at` | `datetime2(3)` | NULL | UTC interview time |
| `timezone_name` | `nvarchar(100)` | NULL | User-facing timezone |
| `format` | `nvarchar(30)` | NULL | User/source-reported format |
| `status` | `nvarchar(20)` | NN | `scheduled`, `completed`, `cancelled`, or `unknown` |
| `user_notes` | `nvarchar(2000)` | NULL | User notes |
| `created_at` | `datetime2(3)` | NN | Creation time |

**Indexes/constraints:** unique `(user_id, interview_id)` for tenant-safe prep-plan references; `(user_id, scheduled_at)`; composite FK `(user_id, job_application_id)` to `job_applications`; status check. Time, interview details, and notes are personal.

### 4.22 `interview_prep_plans` — saved preparation sessions

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `interview_prep_plan_id` | `uniqueidentifier` | PK, NN | Plan identifier |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `interview_id` | `uniqueidentifier` | FK, NN | Target interview |
| `resume_version_id` | `uniqueidentifier` | FK, NULL | Candidate evidence version used |
| `created_at` | `datetime2(3)` | NN | Generation/save time |
| `updated_at` | `datetime2(3)` | NN | Last user edit |

**Indexes/constraints:** unique `(user_id, interview_prep_plan_id)` for tenant-safe child references; `(user_id, interview_id, created_at DESC)`; composite FK `(user_id, interview_id)` to `interviews` and optional composite FK `(user_id, resume_version_id)` to `resume_versions`. The linked version and child items contain sensitive candidate data.

### 4.23 `interview_prep_items` — questions, practice prompts, and user answers

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `interview_prep_item_id` | `uniqueidentifier` | PK, NN | Item identifier |
| `interview_prep_plan_id` | `uniqueidentifier` | FK, NN | Parent plan |
| `user_id` | `uniqueidentifier` | FK, NN | Tenant owner |
| `item_type` | `nvarchar(30)` | NN | `question`, `practice_prompt`, or `user_question` |
| `prompt_text` | `nvarchar(2000)` | NN | Prompt/question |
| `suggested_answer` | `nvarchar(max)` | NULL | Draft answer for review |
| `user_answer` | `nvarchar(max)` | NULL | User's practice response |
| `sort_order` | `int` | NN | Display order |
| `created_at` | `datetime2(3)` | NN | Creation time |

**Indexes:** `(user_id, interview_prep_plan_id, sort_order)`; composite FK `(user_id, interview_prep_plan_id)` to `interview_prep_plans(user_id, interview_prep_plan_id)`. Answers can disclose sensitive personal information; save only by user choice.

### 4.24 `learning_recommendations` — suggested learning and progress

One row represents a recommendation plus its user-controlled progress, avoiding a separate event table until detailed learning history is needed.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `learning_recommendation_id` | `uniqueidentifier` | PK, NN | Recommendation identifier |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `match_skill_gap_id` | `uniqueidentifier` | FK, NULL | Gap motivating the recommendation |
| `title` | `nvarchar(240)` | NN | Recommendation title |
| `description` | `nvarchar(2000)` | NULL | Reason and intended learning outcome |
| `resource_url` | `nvarchar(2048)` | NULL | Optional external resource |
| `provider_name` | `nvarchar(160)` | NULL | Resource publisher, if known |
| `status` | `nvarchar(20)` | NN | `saved`, `in_progress`, `completed`, or `dismissed` |
| `progress_percent` | `decimal(5,2)` | NN | User-reported progress, default 0 |
| `started_at` | `datetime2(3)` | NULL | Start time |
| `completed_at` | `datetime2(3)` | NULL | Completion time |
| `created_at` | `datetime2(3)` | NN | Recommendation time |
| `updated_at` | `datetime2(3)` | NN | Last progress change |

**Indexes/constraints:** `(user_id, status, updated_at DESC)`; check progress 0–100 and status values; composite FK `(user_id, match_skill_gap_id)` to `match_skill_gaps(user_id, match_skill_gap_id)` when non-null. User career development is personal data. External URLs remain untrusted and are not fetched automatically.

### 4.25 `agent_workflows` — central-orchestrator workflow lifecycle (conditional)

Do not create this table by default. If recovery, user-visible history, or quota accounting demonstrates a need that cannot be met with short-lived external observability, use one row per user-requested LangGraph workflow; it is not a substitute for application state.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `agent_workflow_id` | `uniqueidentifier` | PK, NN | Workflow identifier |
| `user_id` | `uniqueidentifier` | FK, NN | Requesting user |
| `workflow_type` | `nvarchar(80)` | NN | Approved workflow capability key |
| `status` | `nvarchar(20)` | NN | `queued`, `running`, `succeeded`, `failed`, or `cancelled` |
| `correlation_id` | `uniqueidentifier` | UQ, NN | Operational trace correlation, not a secret |
| `started_at` | `datetime2(3)` | NULL | Start time |
| `finished_at` | `datetime2(3)` | NULL | End time |
| `failure_code` | `nvarchar(80)` | NULL | Sanitized stable error code |
| `created_at` | `datetime2(3)` | NN | Request time |

**Indexes/constraints:** unique `(user_id, agent_workflow_id)` for tenant-safe step references; `(user_id, created_at DESC)` and `(status, created_at)` for recovery queue if the table is justified. Do not store prompts, CV text, provider request bodies, raw model output, access tokens, or API keys here. Workflow type/status still reveal product usage and are personal data.

### 4.26 `agent_steps` — specialist execution metadata (conditional)

Do not create this table by default. If measured recovery, auditability, or user-visible workflow history demonstrates a need, one row may record each specialist invocation within a workflow. Keep a database `CHECK` constraint with exactly the ten stable agent keys below; do not store a mutable agent roster here.

| Stable `agent_key` | Existing agent name |
|---|---|
| `career_strategist` | Career Strategist |
| `candidate_profile_analyst` | Candidate Profile Analyst |
| `cv_and_linkedin_agent` | CV and LinkedIn Agent |
| `company_research_agent` | Company Research Agent |
| `job_discovery_agent` | Job Discovery Agent |
| `job_matching_agent` | Job Matching Agent |
| `application_preparation_agent` | Application Preparation Agent |
| `application_tracking_agent` | Application Tracking Agent |
| `interview_coach` | Interview Coach |
| `offer_evaluation_agent` | Offer Evaluation Agent |

These values are stable storage identifiers that map one-to-one to the existing roles in `AGENTS.md`; changing them requires a reviewed data migration and does not change the architecture.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `agent_step_id` | `uniqueidentifier` | PK, NN | Invocation identifier |
| `agent_workflow_id` | `uniqueidentifier` | FK, NN | Parent workflow |
| `user_id` | `uniqueidentifier` | FK, NN | Tenant owner |
| `agent_key` | `nvarchar(60)` | NN | One of the ten existing specialist names in stable key form |
| `sequence_number` | `int` | NN | Order in workflow |
| `status` | `nvarchar(20)` | NN | `queued`, `running`, `succeeded`, `failed`, `skipped`, or `cancelled` |
| `provider_name` | `nvarchar(40)` | NULL | Gemini/OpenRouter label only |
| `model_name` | `nvarchar(160)` | NULL | Model identifier |
| `input_token_count` | `int` | NULL | Usage accounting, if provider returns it |
| `output_token_count` | `int` | NULL | Usage accounting |
| `started_at` | `datetime2(3)` | NULL | Start time |
| `finished_at` | `datetime2(3)` | NULL | End time |
| `failure_code` | `nvarchar(80)` | NULL | Sanitized error classification |

**Constraints/indexes:** unique `(agent_workflow_id, sequence_number)`; index `(user_id, agent_workflow_id)`; FK `user_id` to account and composite FK `(user_id, agent_workflow_id)` to the workflow unique key; checks status/token counts and exact allowed `agent_key` values listed above. Usage data is operational and linked to a user. Never persist provider credentials, prompt text, raw model output, or user document content.

### 4.27 `audit_events` — minimal security/accountability events (conditional)

Do not create this table by default. If a documented security/accountability need remains after platform logging and access controls are designed, keep only a restricted append-only record of security-relevant actions, not a general clickstream.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `audit_event_id` | `bigint IDENTITY(1,1)` | PK, NN | Event sequence |
| `user_id` | `uniqueidentifier` | FK, NULL | Actor/account when available; nullable for pre-auth/system events |
| `event_type` | `nvarchar(80)` | NN | Controlled event name |
| `occurred_at` | `datetime2(3)` | NN | UTC time |
| `correlation_id` | `uniqueidentifier` | NULL | Request tracing identifier |
| `result_code` | `nvarchar(30)` | NULL | Minimal success/failure category |
| `subject_type` | `nvarchar(60)` | NULL | Resource kind, not its content |

**Indexes:** `(occurred_at)` and `(user_id, occurred_at DESC)`; restrict read access and apply short, risk-based retention. The proposal has no subject identifier: it does not need a hash or HMAC to meet its current purpose. Exclude CV text, email, IP address, full user-agent, request/response bodies, secrets, and free-form notes by default. Event data linked to a user remains personal data.

### 4.28 `job_offers` — user-recorded offer snapshots

Supports the Offer Evaluation Agent with terms the user explicitly records. Each row is one received offer or revised offer snapshot; preserve earlier rows when terms change rather than overwriting a past evaluation's inputs.

| Column | SQL Server type | Null/key | Purpose |
|---|---|---|---|
| `job_offer_id` | `uniqueidentifier` | PK, NN | Offer snapshot identifier |
| `user_id` | `uniqueidentifier` | FK, NN | Owner |
| `job_application_id` | `uniqueidentifier` | FK, NN | Related application |
| `revision_number` | `int` | NN | Increasing revision per application |
| `base_salary` | `decimal(19,4)` | NULL | User-reported base pay |
| `currency_code` | `char(3)` | NULL | ISO currency; required when base salary is supplied |
| `pay_period` | `nvarchar(20)` | NULL | `hour`, `day`, `week`, `month`, `year`, `contract`, or `unknown` |
| `bonus_summary` | `nvarchar(1000)` | NULL | User-provided summary, not guaranteed value |
| `benefits_json` | `nvarchar(max)` | NULL | Optional validated benefit terms, minimized |
| `equity_summary` | `nvarchar(1000)` | NULL | Optional user-entered equity summary |
| `other_terms_summary` | `nvarchar(2000)` | NULL | Only the details needed for comparison; do not store full contracts by default |
| `received_at` | `datetime2(3)` | NULL | User-reported receipt time |
| `respond_by` | `datetime2(3)` | NULL | User-reported deadline |
| `decision_status` | `nvarchar(20)` | NN | `under_review`, `accepted`, `declined`, `withdrawn`, or `expired` |
| `created_at` | `datetime2(3)` | NN | Record time |

**Constraints/indexes:** unique `(job_application_id, revision_number)`; composite FK `(user_id, job_application_id)` to `job_applications(user_id, job_application_id)`; index `(user_id, received_at DESC)`; check `ISJSON(benefits_json)=1` when non-null and allowed status. When `base_salary` is present, `currency_code` and `pay_period` are required; if the user/source does not state frequency, use `unknown`, never infer it. Do not compare unlike currencies or periods without transparent, explicit normalization. Offer terms are highly sensitive financial/employment data. Only the user supplies the terms; model output is advisory, and the model must not accept/reject an offer.

## 5. Relationships and cardinality

- An account has zero or one profile and many preferences, privacy events, CVs, skills, workflows, applications, and audit events.
- A logical CV has immutable versions and an explicit `current_version_id`. A user skill may cite an optional exact version as provenance.
- A source has many logical listings, each with immutable vacancy versions and an explicit current-version pointer. A saved job is a per-user bookmark and captures the exact version selected at save time; it is separate from an application.
- A match result is tied to exactly one user, exact job listing version, and exact CV version; it has zero or many evidence items and skill gaps. A later source refresh or CV upload creates a new version and cannot alter an existing match.
- A cover letter has immutable revisions and an explicit `current_version_id`; it may target an exact vacancy version. An application references exact match, CV, and letter versions where supplied.
- An application has many status events and interview events. Each interview may have saved prep plans/items.
- An application may have zero or more user-recorded offer snapshots for negotiation/revision history.
- A skill gap can motivate zero or many learning recommendations. Learning progress is user-owned state on the recommendation.
- If operational need is demonstrated, a workflow belongs to one user and has ordered specialist steps; it may finish without every specialist running. Agent persistence is not required for agent architecture.
- Composite ownership foreign keys are required for every reference between user-owned rows. Shared skill, job-source, logical job, and job-version rows are not owned by one user.

### 5.1 Relationship and tenant-ownership constraint matrix

Every parent key in this matrix must be a declared primary or unique key. `NO ACTION` is the proposed referential action unless specified; it prevents silent cascading loss. For user-owned parents, alternate unique keys are required exactly as listed so the composite foreign keys are valid. Direct `user_id → user_accounts.user_id` foreign keys establish account ownership; composite keys additionally prevent cross-account references.

| Child relationship | Child FK columns → parent PK/unique columns | Ownership/resource class | Proposed deletion behavior |
|---|---|---|---|
| `user_profiles` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner; shared PK/FK | `NO ACTION`; erase profile as part of explicit account purge |
| `user_preferences` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner | `NO ACTION`; explicit purge |
| `user_privacy_events` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner | `NO ACTION`; apply privacy-event retention/erasure policy explicitly |
| `account_deletion_requests` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner; nullable while linked | `NO ACTION`; set `user_id=NULL` and `detached_at` before account delete |
| `resume_documents` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner | `NO ACTION`; remove dependent content explicitly |
| `resume_versions` → `resume_documents` | `(user_id, resume_id)` → `(user_id, resume_id)` | Composite tenant FK; parent UQ required | `NO ACTION`; purge references before versions and document |
| `resume_documents.current_version_id` → `resume_versions` | `(user_id, resume_id, current_version_id)` → `(user_id, resume_id, resume_version_id)` | Composite pointer proves same user's version | `NO ACTION`; clear pointer before version purge |
| `user_skills` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner | `NO ACTION`; explicit purge |
| `user_skills` → `skills` | `(skill_id)` → `(skill_id)` | Shared catalogue | `NO ACTION`; retain shared skill while referenced |
| `user_skills` → `resume_versions` | `(user_id, resume_version_id)` → `(user_id, resume_version_id)` | Composite tenant FK; nullable for user-entered skill | `NO ACTION`; purge dependent skills before version |
| `job_listings` → `job_sources` | `(job_source_id)` → `(job_source_id)` | Shared source catalogue | `NO ACTION`; disable source rather than deleting referenced source |
| `job_listing_versions` → `job_listings` | `(job_listing_id)` → `(job_listing_id)` | Shared logical vacancy | `NO ACTION`; source retention policy controls purge |
| `job_listings.current_version_id` → `job_listing_versions` | `(job_listing_id, current_version_id)` → `(job_listing_id, job_listing_version_id)` | Composite pointer to same logical listing | `NO ACTION`; clear pointer before purging versions |
| `saved_jobs` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner | `NO ACTION`; delete bookmark on unsave/account purge |
| `saved_jobs` → `job_listings` | `(job_listing_id)` → `(job_listing_id)` | Shared logical vacancy | `NO ACTION`; do not delete listing when bookmark is removed |
| `saved_jobs` → `job_listing_versions` | `(job_listing_id, job_listing_version_id)` → `(job_listing_id, job_listing_version_id)` | Shared exact snapshot | `NO ACTION`; preserve while referenced or expire via reviewed source-retention process |
| `match_results` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner | `NO ACTION`; explicit purge |
| `match_results` → `job_listings` | `(job_listing_id)` → `(job_listing_id)` | Shared logical vacancy | `NO ACTION` |
| `match_results` → `job_listing_versions` | `(job_listing_id, job_listing_version_id)` → `(job_listing_id, job_listing_version_id)` | Shared exact snapshot | `NO ACTION`; retain exact evaluated snapshot for match history |
| `match_results` → `resume_versions` | `(user_id, resume_version_id)` → `(user_id, resume_version_id)` | Composite tenant FK; parent UQ required | `NO ACTION`; erase match before CV version |
| `match_evidence` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner | `NO ACTION`; explicit purge |
| `match_evidence` → `match_results` | `(user_id, match_result_id)` → `(user_id, match_result_id)` | Composite tenant FK; parent UQ required | `NO ACTION`; erase evidence before match |
| `match_skill_gaps` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner | `NO ACTION`; explicit purge |
| `match_skill_gaps` → `match_results` | `(user_id, match_result_id)` → `(user_id, match_result_id)` | Composite tenant FK; parent UQ required | `NO ACTION`; erase gaps before match |
| `match_skill_gaps` → `skills` | `(skill_id)` → `(skill_id)` | Shared catalogue; nullable when no catalogue match | `NO ACTION` |
| `cover_letters` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner | `NO ACTION`; explicit purge |
| `cover_letters` → `job_listings` | `(job_listing_id)` → `(job_listing_id)` | Shared logical vacancy; nullable for general letter | `NO ACTION` |
| `cover_letters` → `job_listing_versions` | `(job_listing_id, job_listing_version_id)` → `(job_listing_id, job_listing_version_id)` | Shared exact snapshot; nullable for general letter | `NO ACTION` |
| `cover_letters.current_version_id` → `cover_letter_versions` | `(user_id, cover_letter_id, current_version_id)` → `(user_id, cover_letter_id, cover_letter_version_id)` | Composite pointer proves same user's revision | `NO ACTION`; clear pointer before revision purge |
| `cover_letter_versions` → `cover_letters` | `(user_id, cover_letter_id)` → `(user_id, cover_letter_id)` | Composite tenant FK; parent UQ required | `NO ACTION`; purge revisions before logical letter |
| `job_applications` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner | `NO ACTION`; explicit purge |
| `job_applications` → `job_listings` | `(job_listing_id)` → `(job_listing_id)` | Shared logical vacancy | `NO ACTION` |
| `job_applications` → `job_listing_versions` | `(job_listing_id, job_listing_version_id)` → `(job_listing_id, job_listing_version_id)` | Shared exact snapshot | `NO ACTION`; preserve version used for application |
| `job_applications` → `match_results` | `(user_id, match_result_id)` → `(user_id, match_result_id)` | Composite tenant FK; nullable; parent UQ required | `NO ACTION`; purge application reference before match |
| `job_applications` → `resume_versions` | `(user_id, resume_version_id)` → `(user_id, resume_version_id)` | Composite tenant FK; nullable | `NO ACTION`; purge application reference before version |
| `job_applications` → `cover_letter_versions` | `(user_id, cover_letter_version_id)` → `(user_id, cover_letter_version_id)` | Composite tenant FK; nullable | `NO ACTION`; purge application reference before version |
| `application_status_events` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner | `NO ACTION`; explicit purge |
| `application_status_events` → `job_applications` | `(user_id, job_application_id)` → `(user_id, job_application_id)` | Composite tenant FK; parent UQ required | `NO ACTION`; purge events before application |
| `interviews` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner | `NO ACTION`; explicit purge |
| `interviews` → `job_applications` | `(user_id, job_application_id)` → `(user_id, job_application_id)` | Composite tenant FK; parent UQ required | `NO ACTION`; purge interview data before application |
| `interview_prep_plans` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner | `NO ACTION`; explicit purge |
| `interview_prep_plans` → `interviews` | `(user_id, interview_id)` → `(user_id, interview_id)` | Composite tenant FK; parent UQ required | `NO ACTION`; purge plans before interview |
| `interview_prep_plans` → `resume_versions` | `(user_id, resume_version_id)` → `(user_id, resume_version_id)` | Composite tenant FK; nullable | `NO ACTION`; purge plan reference before version |
| `interview_prep_items` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner | `NO ACTION`; explicit purge |
| `interview_prep_items` → `interview_prep_plans` | `(user_id, interview_prep_plan_id)` → `(user_id, interview_prep_plan_id)` | Composite tenant FK; parent UQ required | `NO ACTION`; purge items before plan |
| `learning_recommendations` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner | `NO ACTION`; explicit purge |
| `learning_recommendations` → `match_skill_gaps` | `(user_id, match_skill_gap_id)` → `(user_id, match_skill_gap_id)` | Composite tenant FK; nullable; parent UQ required | `NO ACTION`; purge recommendation before gap |
| `agent_workflows` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner; conditional table | `NO ACTION`; expire/purge by approved retention process |
| `agent_steps` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner; conditional table | `NO ACTION`; expire/purge by approved retention process |
| `agent_steps` → `agent_workflows` | `(user_id, agent_workflow_id)` → `(user_id, agent_workflow_id)` | Composite tenant FK; parent UQ required | `NO ACTION`; purge steps before workflow |
| `audit_events` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner; nullable; conditional table | `NO ACTION`; detach/minimize only under approved retention policy |
| `job_offers` → `user_accounts` | `(user_id)` → `(user_id)` | Same owner; later release | `NO ACTION`; explicit purge |
| `job_offers` → `job_applications` | `(user_id, job_application_id)` → `(user_id, job_application_id)` | Composite tenant FK; parent UQ required | `NO ACTION`; purge offer snapshots before application |

The current-version pointer constraints are intentionally nullable during first creation: insert the logical row with no pointer, insert its first immutable version, then set the pointer in the same transaction. For all account-owned rows, account deletion is a controlled purge sequence, not a cascade. The one planned nullable relationship used to preserve a deletion receipt is explicitly detached before account deletion as described in section 4.5 and section 8.

## 6. Indexing strategy

Start with primary keys, ownership filters, foreign keys, uniqueness, and the small set of user-facing sort/filter paths listed above. Add supporting indexes to foreign-key columns as SQL Server does not automatically create all FK indexes. Avoid indexing large document text, JSON, or free-form notes in the first release.

Candidate indexes to measure after representative queries exist:

1. `user_accounts(email_normalized)` unique for sign-in.
2. Each user-owned table on `(user_id, created_at/updated_at DESC)` for owner-scoped lists.
3. `job_listing_versions(listing_status, retrieved_at DESC)` and `(job_listing_id, retrieved_at DESC)`; consider full-text indexing of versioned job descriptions only after search requirements and resource cost are evaluated. Keep a unique source key on `job_listings` when supplied.
4. `match_results(user_id, job_listing_version_id, created_at DESC)` for a user's exact-snapshot match history.
5. `job_applications(user_id, status, updated_at DESC)` and filtered pending follow-up index.
6. `agent_workflows(status, created_at)` for queued/recovery work and `(user_id, created_at DESC)` for visible history.
7. `user_privacy_events(user_id, purpose_code, occurred_at DESC)` for current choice reconstruction.

Use actual query plans and realistic SQL Server data before adding more indexes. Keep indexes selective; each adds storage and write cost. For larger tables, evaluate time-based partitioning only when measured data volume and retention operations justify it.

## 7. Privacy, security, and UK GDPR considerations

This schema is a design aid, not a compliance guarantee or legal advice. The controller must determine purposes, lawful bases, retention, user rights, processor terms, transfer safeguards, and any required DPIA with qualified advice.

- **Minimisation/purpose limitation:** collect career details only for a user-requested feature. Do not collect sensitive demographic data to improve matching. Explain each external AI use and obtain an appropriate lawful basis/consent before transmitting CV or profile data.
- **Access isolation:** authorize every read/write on the server; scope repositories to `user_id`; use composite ownership FKs. Apply least-privilege SQL identities, parameterized ORM queries, encrypted connections, encrypted backups, secure secret storage outside database tables, and monitored access.
- **CV protection:** store file bytes in private encrypted file/object storage with access controls and malware scanning; retain only opaque references and required metadata in SQL Server. Avoid storing extracted full text unless essential; if retained, protect it as highly sensitive and purge it with its source/version.
- **AI data boundary:** send the smallest relevant excerpts, not a whole CV by default. Keep prompts/context in memory only; redact logs. Store generated outputs only when user saves a result or the workflow's documented retention purpose requires brief operational status. User-facing outputs must separate user evidence, vacancy source content, and model inference.
- **Authentication:** use an established password hashing algorithm if local auth is selected; never reversible encryption for passwords. Do not store reset codes or bearer tokens in plaintext. Secrets and API keys remain in environment/secret management, never SQL rows. Decide later whether a separate session table is needed based on the authentication approach.
- **Audit:** log only security-relevant event type, time, outcome, and correlation. No content bodies or unnecessary IP/device tracking. Restrict audit access, document purpose, and expire on a defined schedule.
- **Consent/lawful basis:** `user_privacy_events` is an append-only record of choices/notices and the basis the product has documented for a purpose. Consent must be freely given, specific, informed, unbundled, and withdrawable where relied upon. Other bases are not consent; map each purpose with legal review.
- **Data subject requests:** implement export, correction, restriction/objection where applicable, and erasure workflows before public launch. Deletion should cover SQL rows, private files, backups where feasible under the backup lifecycle, caches, derived outputs, and provider-retained data within applicable terms. Document exceptions and communicate completion.
- **Integrity:** separate human-provided facts from model-generated suggestions; never treat a model inference as verified skill, qualification, or hiring outcome. Validate all JSON and source URLs as untrusted data.

## 8. Data retention and deletion approach

No arbitrary universal retention period is proposed here; set concrete periods only after purpose, legal basis, business needs, provider terms, and backup capabilities are reviewed. A retention register should be defined before production.

Suggested policy shape for later approval:

| Data group | Proposed lifecycle |
|---|---|
| Accounts/profile/preferences | Retain while account is active; allow correction/export; delete or anonymize after a verified erasure request, subject to documented legal obligations |
| CV binaries and extracted text | Retain only while the user keeps the CV; purge on version deletion/account erasure; do not retain in backups beyond defined backup expiry |
| Job listing versions | Keep exact snapshots while saved jobs, matches, or application records reference them, subject to source terms; do not overwrite a version to refresh it |
| Match/gap/learning/offer output | Retain only when user saves it or active feature needs it; purge linked candidate-derived data on erasure |
| Applications/interviews/letters/offers | User-controlled career records while account is active; erase on request unless a specific legal retention exception applies |
| Agent workflow/step metadata | Do not persist by default; only if recovery/user history/quota needs are demonstrated. If approved, use a short maximum (proposed starting point: 30 days, subject to review); no raw prompts or outputs |
| Audit events | Do not add a database audit table by default. If a documented need justifies it, use short risk-based retention (proposed starting point: 90 days, subject to security/legal review) and exclude unnecessary identifiers/content |
| Deletion request receipt | Retain minimal detached completion receipt only for a documented period needed to evidence processing |
| Backups | Rotate and expire on a defined schedule; ensure deleted data ages out, and document restore-time re-deletion procedures |

Deletion implementation must be idempotent and auditable without preserving erased content. First restrict account access and mark the request in progress. In the same controlled transaction that performs account erasure, delete dependent user content/files/derived data in dependency order, scrub user references in any retained security records where policy permits, set the deletion request's `user_id` to `NULL` and `detached_at` to UTC, set its minimal completion status/code/time, verify it is detached, and only then delete `user_accounts`. The account FK uses `NO ACTION`, so erasure cannot silently cascade or leave a linked request. Roll back the transaction if detachment or deletion fails; do not retain email, CV contents, request text, or a reversible user identifier in the receipt. Define how the process handles provider data, logs, replicas, backups, and legal holds before implementation.

## 9. Store in SQL Server vs process temporarily

**Persist when useful and user-controlled:** account/profile/preferences; CV metadata and selected version; user-confirmed skills; source-attributed immutable vacancy snapshots; saved-job bookmarks; explicitly saved match evidence; and (in later releases) cover-letter revisions, application/interview/offer state, and learning progress. Privacy/deletion records support account/data rights. Workflow, step, and database audit rows are conditional and are not baseline persistence.

**Process temporarily by default:** full provider request/response payloads; prompts containing CV/profile material; raw model reasoning; temporary parsed document buffers; unsaved drafts; tokens/secrets; request headers; provider authentication material. Do not log these. If a feature later requires persistence, define the user benefit, precise fields, lawful basis, access control, expiry, and deletion behavior first.

## 10. Assumptions and unresolved decisions

1. Authentication method, email verification, recovery flow, session/token storage, and whether an external identity provider is used.
2. Production file/object-storage choice, encryption, malware scanning, file size/type policy, backup geography, and cost; the strict GBP 0 constraint may limit choices.
3. Whether extracted resume text is stored at all, and for how long; preferred design is transient parsing unless saved analysis needs references.
4. Approved vacancy sources, licensing/terms, refresh cadence, deduplication rules, and whether source snapshots may be retained.
5. Whether salary normalization/conversion is needed. Raw source and offer amounts retain an ISO currency and explicit `hour`/`day`/`week`/`month`/`year`/`contract`/`unknown` period; conversion rules remain unresolved and must never be implicit.
6. The rubric and validation/calibration of the defined 0–100 score and 0–1 confidence ranges, evidence format, and explanation retention; score is comparative, confidence is not a probability, and neither may be represented as hiring probability.
7. Consent and lawful basis by processing purpose; provider data-use/retention and international-transfer terms for Gemini/OpenRouter must be verified before integration.
8. Specific retention periods, account erasure service levels, legal holds, backup expiry, audit retention, and any statutory exceptions.
9. Whether offer revision rows should capture individual benefit/bonus changes in more detail, and the safe handling/retention of user-uploaded offer letters. The proposal stores brief summaries and normalized salary only.
10. Whether audit/agent history is visible to users and whether workflow resume/replay is needed. If not, avoid or shorten persistence.
11. Database collation, email normalization, UTC enforcement, SQL Server compatibility level, and whether row-level security is warranted.
12. Localization, accessibility, country/work-authorization data needs, and how these are handled without restricting professions or inventing legal advice.

## 11. Recommended implementation order by release phase

Each phase remains subject to explicit approval and its own acceptance criteria. Do not build later/conditional tables just because they appear in this proposal.

### Phase 0 — Resolve design and operational prerequisites

1. Review the schema, initial-release scope, authentication approach, source terms, private CV storage, privacy purposes/lawful bases, and retention register.
2. Define SQLAlchemy naming/type conventions, tenant-safe composite keys, immutable version rules, migration tooling, and a SQL Server-only test database strategy.
3. Design data export, erasure, detached deletion receipts, backup expiry, and recovery behavior before real accounts/data are introduced.

### Phase 1 — Essential initial-release persistence

4. Implement `user_accounts`, `user_profiles`, `user_preferences`, `user_privacy_events`, and `account_deletion_requests`; verify authorization and erasure with cross-account tests.
5. Implement `resume_documents`, immutable `resume_versions`, current-version pointers, `skills`, and `user_skills`; verify exact-version matching references and deletion ordering.
6. Implement `job_sources`, logical `job_listings`, immutable `job_listing_versions`, and `saved_jobs`; verify source freshness, exact saved snapshots, and that saving a vacancy never creates an application.
7. Implement `match_results`, `match_evidence`, and `match_skill_gaps` with bounded checks, evidence provenance, and exact job/CV version references; these three tables are included in the proposed essential initial-release set.

### Phase 2 — Later product workflows

8. Implement `cover_letters` and immutable `cover_letter_versions` with explicit current-version selection.
9. Implement `job_applications` and `application_status_events`; keep external submission behind explicit user approval.
10. Implement `interviews`, `interview_prep_plans`, and `interview_prep_items`.
11. Implement `learning_recommendations` and user-controlled progress.
12. Implement `job_offers` and reviewed offer comparison; keep decision-making with the user.

### Phase 3 — Conditional observability

13. Add `agent_workflows` and `agent_steps` only if measured recovery, user-visible workflow history, or provider-usage accounting needs justify the privacy/retention cost; persist no prompts or raw outputs.
14. Add `audit_events` only if a documented security/accountability purpose cannot be met by platform logs; keep it minimal, access-restricted, and short-lived.
15. Revalidate retention, data export/erasure, backup behavior, and source/provider terms before each public rollout.

## 12. Scope boundary

This document proposes entities and columns only. No SQL Server objects, SQLAlchemy models, migrations, seed data, API behavior, authentication, or agents were created or changed by this design. Changes require a separate implementation step and review of this proposal.
