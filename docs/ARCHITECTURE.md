# JANADHIKAR — System Architecture & Technical Specification

> **Tagline:** Your Rights. Your Solutions.
> **Identity:** Independent, non-governmental citizen-assistance platform for Indian citizens across all 28 States and 8 Union Territories.

---

## A. Final Product Requirements Document (PRD)

### 1. Problem Statement & Mission
Indian citizens struggle to access public services due to fragmented portals, complex scheme eligibility, unclear document checklists, opaque rejection reasons, and English-heavy bureaucratic language. **JanAdhikar** unifies verified government knowledge, structured problem diagnosis, multilingual AI RAG guidance, and guided application/grievance drafting into one accessible, privacy-first digital platform.

### 2. Core Guardrails & Non-Goals
- **Not a Government Entity:** No national emblems, no misleading `.gov.in` claims, and persistent independence disclosures.
- **Zero Fabrication:** Never invent scheme criteria, official URLs, application statuses, or unverified state procedures. Clearly distinguish **National (All-India)** verified data from **State-Specific** verified data.
- **Privacy by Design (DPDP Act 2023):** Guest-first core usage (no mandatory login for AI, schemes, diagnosis, or document generation). Never collect or request Aadhaar numbers, OTPs, bank passwords, or UPI PINs.
- **Separation of Duties:** Authors/Content Editors cannot approve or publish their own high-impact knowledge articles or schemes.

### 3. Functional Scope
1. **Public Website (21 Core Pages + Dynamic Subpages):** Home, About, Mission, AI Assistant, Explore Schemes (+ detail), Problem Categories (+ interactive diagnosis), Education Assistance, Farmer Assistance, Healthcare Navigation, Employment Assistance, Civic Issue Navigator, Legal Aid Navigator, Document Generator, State & District Directory (+ state views), Knowledge & Sources, Help & FAQ, Contact, Privacy Policy, Terms & Conditions, Disclaimer, Accessibility Statement.
2. **AI Citizen Assistant (RAG + Rules):** Understands natural-language queries in English & Hindi, detects language/intent/problem/jurisdiction, retrieves verified chunks, runs structured rules, distinguishes citizen-fixable vs. bank/dept vs. govt-side delays, cites official sources with verification dates, abstains when evidence is missing, and offers document drafting.
3. **Government Scheme Discovery:** Full-text + filtered directory (Central/State, State/UT, District applicability, Category, Target Beneficiary).
4. **Problem Diagnosis Engine:** Interactive decision workflows for Pension delays, PM-KISAN issues, Scholarship rejections, DBT/NPCI bank validation, Missing documents, Ration card/ONORC, Application rejection, Status confusion, and Civic complaints.
5. **Application & Document Generator:** Bilingual (EN/HI) guided templates with live editing, required document checklists, print-ready layout, PDF export, and local-first execution.
6. **Optional User Dashboard:** Saved conversations, case progress tracker with timeline events, generated document history, language/state preferences, DPDP consent controls, JSON data export, and account deletion.
7. **Role-Based Admin Dashboard:** 7 roles (`super_admin`, `state_admin`, `researcher`, `content_editor`, `reviewer`, `approver`, `support_admin`), multi-stage content verification workflow (`draft` → `in_review` → `approved` → `published`), feedback & inaccuracy report triage, audit logs, and user/coverage management.

---

## B. Technical Architecture

- **Pattern:** Modular Monolith (clear bounded modules, avoiding premature microservices overhead).
- **Frontend:** Next.js (App Router), React, TypeScript, Tailwind CSS v4, Lucide Icons, Playwright/Vitest for verification.
- **Backend:** Python 3.14, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic migrations, Passlib/Argon2 or PBKDF2-SHA256 + PyJWT (HS256/RS256), SlowAPI / token-bucket rate limiting.
- **Database:** PostgreSQL 16 + `pgvector` extension (with portable SQLAlchemy types and automatic SQLite + cosine-vector fallback for zero-dependency local dev/CI).
- **Cache & Queues:** Redis 7 (with in-memory TTL fallback when `REDIS_URL` is absent).
- **AI Layer:** Provider-independent abstraction (`LLMProvider` & `EmbeddingProvider`) supporting Google Gemini, OpenAI-compatible APIs, and a strict Grounded Deterministic RAG + Rules fallback when external keys are not present.
- **Deployment:** Docker Compose (`frontend`, `backend`, `postgres` with pgvector, `redis`) + Vercel (frontend) + Render/Railway/Fly.io (backend) + Neon/Supabase (managed PostgreSQL + pgvector) + Upstash (managed Redis).

---

## C. Complete Website Sitemap

### Indexable Public Routes (`sitemap.xml`)
- `/` — Home
- `/about` — About JanAdhikar
- `/mission` — Our Mission
- `/assistant` — AI Citizen Assistant (entry page; individual conversation IDs are `noindex`)
- `/schemes` & `/schemes/[slug]` — Explore Government Schemes & Individual Scheme Detail Pages
- `/problems` & `/problems/[slug]` — Problem Categories & Guided Diagnosis Workflows
- `/modules/education` — Education Assistance
- `/modules/farmers` — Farmer Assistance
- `/modules/healthcare` — Healthcare Navigation
- `/modules/employment` — Employment Assistance
- `/modules/civic` — Civic Issue Navigator
- `/modules/legal-aid` — Legal Aid Navigator
- `/documents` — Application & Document Generator
- `/directory` & `/directory/[code]` — State and District Directory (All 28 States + 8 UTs)
- `/sources` — Knowledge and Sources
- `/faq` — Help and FAQ
- `/contact` — Contact
- `/privacy` — Privacy Policy
- `/terms` — Terms and Conditions
- `/disclaimer` — Disclaimer
- `/accessibility` — Accessibility Statement

### Non-Indexable / Auth-Gated Routes (`robots.txt` Disallow + `noindex`)
- `/login`, `/register`
- `/dashboard` (User profile, saved cases, documents, privacy export/delete)
- `/admin` (RBAC Admin & Verification Console)
- `/api/*`

---

## D. Database Entity Relationship Design (27 Tables)

All primary keys use `UUID`. Timestamps use timezone-aware `UTC` datetimes.

1. **`users`**: `id`, `email` (unique), `full_name`, `password_hash`, `role` (enum of 7 admin roles + `citizen`), `is_active`, `created_at`, `updated_at`
2. **`user_preferences`**: `id`, `user_id` (FK unique), `preferred_language` (`en`/`hi`), `state_id` (FK nullable), `district_id` (FK nullable), `accessibility_mode`, `updated_at`
3. **`states`**: `id`, `code` (unique e.g. `UP`, `MH`, `DL`), `name_en`, `name_hi`, `type` (`state`/`union_territory`), `capital`, `official_portal_url`, `verification_status`, `last_verified_at`
4. **`districts`**: `id`, `state_id` (FK), `name_en`, `name_hi`, `lgd_code` (nullable), `helpline_info`
5. **`categories`**: `id`, `slug` (unique), `name_en`, `name_hi`, `description_en`, `description_hi`, `icon_name`, `sort_order`
6. **`official_sources`**: `id`, `publisher_name`, `domain`, `base_url`, `source_type` (`central_ministry`/`state_dept`/`statutory_body`), `reliability_tier`, `last_checked_at`
7. **`schemes`**: `id`, `slug` (unique), `category_id` (FK), `scheme_type` (`central`/`state`/`joint`), `responsible_department`, `official_application_url`, `official_source_id` (FK), `information_status` (`verified`/`partially_verified`/`under_review`/`outdated`), `last_verified_at`, `created_at`, `updated_at`
8. **`scheme_versions`**: `id`, `scheme_id` (FK), `version_number`, `title_en`, `title_hi`, `summary_en`, `summary_hi`, `benefits_en`, `benefits_hi`, `application_process_en`, `application_process_hi`, `status` (`draft`/`in_review`/`approved`/`published`), `author_id` (FK), `reviewer_id` (FK nullable), `approver_id` (FK nullable), `published_at`
9. **`scheme_scopes`**: `id`, `scheme_id` (FK), `is_national` (bool), `state_id` (FK nullable), `district_id` (FK nullable), `coverage_notes`
10. **`eligibility_rules`**: `id`, `scheme_id` (FK), `rule_key`, `rule_label_en`, `rule_label_hi`, `operator` (`eq`/`lte`/`gte`/`in`/`bool`), `rule_value` (JSON), `is_mandatory`
11. **`required_documents`**: `id`, `scheme_id` (FK), `document_name_en`, `document_name_hi`, `issuing_authority`, `notes_en`, `notes_hi`, `is_mandatory`
12. **`knowledge_articles`**: `id`, `slug` (unique), `title_en`, `title_hi`, `jurisdiction_level` (`national`/`state`), `state_id` (FK nullable), `category_id` (FK), `official_source_id` (FK), `evidence_url`, `language`, `status` (`draft`/`in_review`/`approved`/`published`), `version`, `author_id` (FK), `reviewer_id` (FK nullable), `approver_id` (FK nullable), `verified_at`, `review_due_at`, `created_at`, `updated_at`
13. **`knowledge_chunks`**: `id`, `article_id` (FK), `scheme_id` (FK nullable), `chunk_index`, `content_en`, `content_hi`, `embedding_json` / `embedding_vector` (pgvector 384/768-dim), `metadata_json`, `verified_at`
14. **`verification_records`**: `id`, `entity_type` (`scheme`/`article`/`template`), `entity_id`, `action` (`submitted`/`reviewed`/`approved`/`published`/`rejected`), `actor_id` (FK), `notes`, `evidence_reference`, `created_at`
15. **`problem_types`**: `id`, `slug` (unique), `category_id` (FK), `title_en`, `title_hi`, `description_en`, `description_hi`, `severity_default`
16. **`diagnostic_rules`**: `id`, `problem_type_id` (FK), `step_order`, `question_en`, `question_hi`, `options_json` (branching diagnosis mapping to `citizen_fixable` | `bank_or_dept` | `govt_delay` | `official_intervention`), `guidance_en`, `guidance_hi`, `requires_office_visit` (bool), `official_source_id` (FK)
17. **`templates`**: `id`, `slug` (unique), `template_type`, `category_id` (FK), `is_active`, `created_at`
18. **`template_versions`**: `id`, `template_id` (FK), `version_number`, `title_en`, `title_hi`, `body_en`, `body_hi`, `fields_schema_json`, `required_docs_json`, `status`, `last_verified_at`
19. **`cases`**: `id`, `user_id` (FK), `problem_type_id` (FK nullable), `scheme_id` (FK nullable), `state_id` (FK nullable), `title`, `summary`, `status` (`open`/`in_progress`/`waiting_govt`/`resolved`/`closed`), `priority`, `created_at`, `updated_at`
20. **`case_events`**: `id`, `case_id` (FK), `event_type`, `description`, `event_date`, `created_at`
21. **`conversations`**: `id`, `user_id` (FK nullable), `session_token_hash`, `language`, `state_id` (FK nullable), `title`, `created_at`, `updated_at`
22. **`messages`**: `id`, `conversation_id` (FK), `sender` (`citizen`/`assistant`), `content`, `detected_intent`, `detected_category`, `citations_json`, `confidence_score`, `abstained` (bool), `created_at`
23. **`generated_documents`**: `id`, `user_id` (FK nullable), `template_id` (FK), `language`, `rendered_title`, `rendered_content`, `metadata_json`, `created_at`
24. **`feedback`**: `id`, `message_id` (FK nullable), `user_id` (FK nullable), `rating` (`helpful`/`not_helpful`), `comment`, `created_at`
25. **`consent_records`**: `id`, `user_id` (FK), `consent_type` (`dpdp_account`/`ai_history`/`case_storage`), `granted` (bool), `policy_version`, `ip_hash`, `granted_at`
26. **`audit_logs`**: `id`, `actor_id` (FK nullable), `action`, `resource_type`, `resource_id`, `details_json`, `ip_hash`, `created_at`
27. **`content_reports`**: `id`, `entity_type`, `entity_id`, `reporter_email` (optional), `reason`, `details`, `status` (`open`/`investigating`/`resolved`/`dismissed`), `resolved_by` (FK nullable), `created_at`

---

## E. API Architecture (`/api/v1`)

- **Auth:** `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `POST /auth/refresh`
- **Users:** `GET /users/me`, `PATCH /users/me/preferences`, `GET /users/me/export`, `DELETE /users/me`
- **Directory & Categories:** `GET /states`, `GET /states/{code}`, `GET /categories`, `GET /sources`
- **Schemes:** `GET /schemes`, `GET /schemes/{id}`, `GET /schemes/{id}/eligibility`, `GET /schemes/{id}/documents`, `GET /schemes/{id}/sources`
- **Problems & Diagnosis:** `GET /problems`, `GET /problems/{slug}`
- **Documents:** `GET /templates`, `POST /documents/render`
- **AI:** `POST /ai/chat`, `POST /ai/classify`, `POST /ai/diagnose`, `POST /ai/eligibility-check`, `POST /ai/explain`, `POST /ai/draft`, `POST /ai/feedback`
- **Cases:** `POST /cases`, `GET /cases`, `GET /cases/{id}`, `PATCH /cases/{id}`, `POST /cases/{id}/events`, `DELETE /cases/{id}`
- **Reports & Contact:** `POST /reports`, `POST /contact`
- **Admin (RBAC):** `POST /admin/knowledge`, `PATCH /admin/knowledge/{id}`, `POST /admin/knowledge/{id}/submit-review`, `POST /admin/knowledge/{id}/approve`, `POST /admin/knowledge/{id}/publish`, `GET /admin/reviews`, `GET /admin/audit-logs`, `GET /admin/reports`, `PATCH /admin/reports/{id}`, `GET /admin/users`, `PATCH /admin/users/{id}/role`, `GET /admin/analytics`

---

## F. AI / RAG Architecture

```
Citizen Query
  → Input Sanitization & Sensitive-Data Guard (block OTP / UPI PIN / Aadhaar / Bank Password)
  → Prompt-Injection Classifier & Rate Limiter
  → Language Detection (English / Hindi / Hinglish)
  → Intent & Problem Classification
  → Jurisdiction Detection (All-India vs. State/UT)
  → Hybrid Knowledge Retrieval (Semantic Vector Cosine + Keyword BM25 over verified chunks)
  → Structured Rules Engine (Eligibility & Diagnosis 4-way split)
  → Provider-Independent LLM / Grounded Synthesizer
  → Safety & Citation Validator (require verified source URL + verification date; abstain if below threshold)
  → Structured Actionable Response
```

---

## G. UI/UX Design System

- **Colors:** Primary Deep Forest Green `#166534`, Secondary Dark Navy `#10243A`, Accent Emerald `#16A34A`, Background `#F8FAFC`, Surface `#FFFFFF`, Text `#172033`, Muted `#64748B`.
- **Fonts:** `Inter` + `Noto Sans Devanagari`.
- **Accessibility:** WCAG 2.1 AA contrast, semantic landmarks, `skip-to-content`, keyboard focus rings, >=44px touch targets, `prefers-reduced-motion`, ARIA live regions for AI chat & diagnosis steps.

---

## H. Security & Privacy Plan (DPDP Act 2023)

- PBKDF2-SHA256 / Argon2 password hashing, short-lived JWT access tokens + rotating refresh tokens, HTTPOnly/SameSite cookie support + Bearer auth.
- RBAC with explicit **author != approver** enforcement on `approve` and `publish`.
- Strict PII/Sensitive input filter rejecting 12-digit Aadhaar patterns, OTPs, UPI PINs, and bank credentials before storage or LLM dispatch.
- Security Headers middleware: CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`.
- Rate limiting on `/ai/*` and `/auth/*`.

---

## I. Development Roadmap

1. **Phase 1:** Backend foundation, 27-table SQLAlchemy schema, Alembic migrations, State/District & Auth modules.
2. **Phase 2:** Verified seed corpus (Central + State schemes, 9 problem workflows, bilingual document templates, official sources).
3. **Phase 3:** AI/RAG pipeline, provider abstraction, safety/injection/PII guards, diagnostic & eligibility rules engine.
4. **Phase 4:** Next.js 15/16 App Router frontend, design system, all 21+ public pages, bilingual toggle, AI assistant, Document generator, User dashboard, RBAC Admin console.
5. **Phase 5:** Automated test suite (backend unit/integration/security/AI safety + frontend checks + real browser visual inspection).
6. **Phase 6:** Docker Compose, production configs, SEO (`robots.txt`, `sitemap.xml`, JSON-LD), deployment & Google Search Console guide.

---

## J. Deployment Strategy

- **Frontend:** Vercel (free/pro tier) with Next.js SSR/SSG, automatic HTTPS, CDN edge caching.
- **Backend:** Render / Railway / Fly.io running FastAPI via Gunicorn + Uvicorn workers inside Docker.
- **Database:** Neon or Supabase PostgreSQL 16 with `pgvector` enabled.
- **Cache:** Upstash Redis.
- **Local / Self-Hosted:** Root `docker-compose.yml` orchestrating all 4 services.
