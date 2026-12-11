# JANADHIKAR — BASELINE AUDIT & PHASED IMPLEMENTATION PLAN

**Date:** 2026-12-11  
**Branch:** `feat/civic-design-system-audit` (Production `main` at `b4e7a4b` untouched)  
**Live Website:** https://janadhikar-web.onrender.com/  
**Live API:** https://janadhikar-api.onrender.com/health  
**Founder Attribution:** JanAdhikar — Founded and Created by Ishuraj Gupta  

---

## 1. Executive Summary & Platform Positioning

JanAdhikar is an existing, functioning Indian citizen-assistance platform built with **Next.js 15 (`output: "export"`, React 19, Tailwind CSS)** and **Python FastAPI + SQLAlchemy 2.x + PostgreSQL (`pgvector`)**. It operates strictly as an **independent citizen assistance platform** (not a government department or portal) across **28 States and 8 Union Territories**, providing bilingual (`en`/`hi`) scheme discovery, guided problem diagnosis, grounded RAG AI assistance, formal draft generation, and DPDP-aligned citizen case tracking.

This Phase 1 Baseline Audit establishes the verified state of the codebase, live infrastructure, security posture, and gaps against the **Master Antigravity Prompt (Sections 1–26)** prior to any further feature expansion.

---

## 2. Verified Repository & Application Architecture

### 2.1 Frontend (`frontend/`)
- **Framework & Build:** `next` (`15.5.29` installed), `react` (`19.0.0` range), `tailwindcss` (`3.4.17` range), `lucide-react` (`^0.469.0`), TypeScript (`^5.7.2`), `postcss` override `^8.5.23`.
- **Static Export (`99` routes):**
  - Core & Public: `/`, `/schemes`, `/schemes/[slug]` (SSG), `/problems`, `/problems/[slug]` (SSG), `/documents`, `/assistant`, `/directory`, `/directory/[code]` (36 States & UTs SSG), `/sources`, `/about`, `/mission`, `/contact`, `/faq`, `/privacy`, `/terms`, `/disclaimer`, `/accessibility`.
  - Thematic Modules: `/modules/civic`, `/modules/education`, `/modules/employment`, `/modules/farmers`, `/modules/healthcare`, `/modules/legal-aid`.
  - Auth & Dashboards: `/login`, `/register`, `/forgot-password`, `/auth/google/callback`, `/dashboard`, `/admin`.
  - Metadata & PWA: `/manifest.webmanifest`, `/robots.txt`, `/sitemap.xml`.
- **Shared Components (`frontend/src/components/`):** `Navbar.tsx`, `Footer.tsx`, `JanAdhikarLogo.tsx`, `SearchCommandModal.tsx`, `Breadcrumbs.tsx`, `SkeletonCards.tsx`, `ServiceModuleView.tsx`, and `auth/` (`CaptchaBox.tsx`, `CountryPhoneInput.tsx`, `GoogleSignInButton.tsx`, `OtpVerificationCard.tsx`, `PasswordInput.tsx`).

### 2.2 Backend (`backend/`)
- **Routers (`7` modules):**
  - `auth.py` (`27` routes): CAPTCHA, registration + Email/SMS OTP, email/phone login + OTP, Google OAuth 2.0/OIDC (`PKCE S256`, `state`, `nonce`), recovery, refresh rotation, reauthentication, logout/logout-all, and Admin TOTP MFA (`enroll`, `verify-enroll`, `challenge`, `recovery-codes/regenerate`).
  - `admin.py` (`23` routes): Knowledge workflow (`create`, `patch`, `submit-review`, `approve`, `publish`), reviews, audit logs, content reports, user role management, MFA reset (`super_admin`), analytics, scheme CRUD/publish/archive, and `scheme-sync` queue/cron.
  - `ai.py` (`7` routes): `/chat`, `/classify`, `/diagnose`, `/eligibility-check`, `/explain`, `/draft`, `/feedback`.
  - `users.py` (`11` routes): `/me`, session listing/revocation, password change, contact email/phone change, preferences, DPDP JSON export, account deletion.
  - `public.py` (`9` routes): `/states`, `/states/{code}`, `/categories`, `/sources`, `/problems`, `/templates`, `/reports`, `/contact`.
  - `cases.py` (`4`+ routes): Citizen case CRUD & timeline events.
  - `schemes.py` (`4`+ routes): Scheme listing, detail, eligibility, documents, sources.
- **Database Models (`33` SQLAlchemy tables in `backend/app/models/models.py`):**
  - Identity & Auth: `users`, `otp_challenges`, `user_sessions`, `security_events`, `user_preferences`, `consent_records`, `admin_mfa_configs`.
  - Welfare & Knowledge: `states`, `districts`, `categories`, `official_sources`, `schemes`, `scheme_versions`, `scheme_scopes`, `eligibility_rules`, `required_documents`, `knowledge_articles`, `knowledge_chunks`, `verification_records`, `problem_types`, `diagnostic_rules`, `templates`, `template_versions`.
  - Citizen Activity & Ops: `cases`, `case_events`, `conversations`, `messages`, `generated_documents`, `feedback`, `audit_logs`, `content_reports`, `contact_inquiries`, `scheme_sync_candidates`.
- **Alembic Migrations:** `001_initial_schema.py`, `002_high_security_auth.py` (Note: `admin_mfa_configs` is currently auto-created on boot via `Base.metadata.create_all(bind=engine)` in `main.py`).

### 2.3 CI/CD & Hosting
- **Render Blueprint (`render.yaml`):**
  - `janadhikar-api` (`srv-dc574vs9v7es739eqnp0`): Docker (`python:3.12-slim`), Gunicorn (`2` Uvicorn workers). Live on `413413b`.
  - `janadhikar-web` (`srv-dc5gg115efls73femrig`): Static site (`npm ci && npm run build`, `./out`), security headers + `/api/v1/*` rewrite. Live on `b4e7a4b`.
  - `janadhikar-db`: PostgreSQL 18.7 (`pgvector 0.8.7`) on Render **Free** plan (`$0/mo`, expires **December 28, 2026**, no PITR).
- **GitHub Actions (`.github/workflows/`):** `ci.yml` (`pip-audit`, `pytest -v`, `npm ci`, `npm audit --omit=dev`, `tsc`, `next build`), `keep-api-warm.yml`, `weekly-source-sync.yml`.

---

## 3. Stage 1 Requirements Assessment

| Requirement Area | Stage 1 Status | Evidence / Basis |
|---|---|---|
| Core Platform Identity, Non-Govt Notice & Founder Attribution | **EXISTING AND VERIFIED** | `Navbar.tsx`, `Footer.tsx`, `about/page.tsx`, `layout.tsx` |
| Argon2id, OTP, CSRF, Refresh Rotation, RBAC, IDOR Isolation | **EXISTING AND VERIFIED** | `backend/tests/` (`30 passed` in `pytest -v`) |
| Single-Use CAPTCHA + Fail-Closed Prod & Redis Outage Guards | **EXISTING AND VERIFIED** | `captcha.py`, `rate_limit.py`, `test_zero_trust_security.py` |
| Admin TOTP MFA (Code + Replay Protection + Recovery Codes) | **EXISTING AND VERIFIED** | `mfa.py`, `auth.py`, `admin.py`, `dashboard/page.tsx`, `test_admin_totp_mfa_end_to_end` |
| Live SendGrid Inbox & Google `accounts.google.com` Browser Auth | **EXISTING BUT UNVERIFIED** | Env vars `SET` on Render; live login/inbox blocked by external auth/email boundaries |
| Design System & Multi-Viewport Responsiveness (`360px`–`1440px`) | **EXISTING AND VERIFIED** | Verified on `feat/civic-design-system-audit` (`04e18f4`, `45` route×viewport checks, `0` overflow) |
| Document Generator Optional Placeholder Rendering | **EXISTING AND VERIFIED** | Fixed in `a3dc074` (`ai.py` + `test_document_drafting_blocks_sensitive_fields`) |
| Grounded RAG AI, PII/Prompt-Injection Block & Citations | **EXISTING AND VERIFIED** | `rag_engine.py`, `test_ai_rag_citations_hindi_and_abstention`, `test_ai_safety_blocks_pii_and_prompt_injection` |
| Basic Official Source Sync (PIB RSS + URL Check + Review Queue) | **EXISTING AND VERIFIED** | `source_sync.py`, `weekly-source-sync.yml`, `test_official_source_sync_pending_review_queue` |
| India-Wide Government Intelligence Hub (Sec 25: 28 States + 8 UTs crawlers, News feed, Change diffing, Discontinuation lifecycle, 10 docs) | **NEEDS IMPROVEMENT / PARTIAL** | Only PIB RSS + scheme URL health check + `SchemeSyncCandidate` queue exist today; no dedicated News table/pages, state-by-state source monitors, or field-level diff engine yet |
| Render PostgreSQL Persistence (`janadhikar-db` Basic Upgrade) | **DEFERRED — APPROVAL REQUIRED** | Free plan expires **Dec 28, 2026** (internal deadline **Dec 21, 2026**); local PG `18.7` backup verified (`SHA-256` recorded) |
| Managed Redis (`REDIS_URL`) & Prod `ADMIN_MFA_REQUIRED=true` | **DEFERRED — APPROVAL REQUIRED** | Both `NOT SET` on `janadhikar-api` |
| Production Deployment of Branch `feat/civic-design-system-audit` | **DEFERRED — APPROVAL REQUIRED** | Commits `04e18f4` & `a3dc074` awaiting merge/deploy approval |
| Native Mobile App (`android/` / `ios/`) | **MISSING** | PWA `manifest.ts` exists; no native wrapper project |

---

## 4. Phased Implementation Plan (Aligned with Section 26)

- **Phase 1 (Complete):** Repository & application audit delivered in `docs/JANADHIKAR_BASELINE_AUDIT.md`.
- **Phase 2 (Verified Locally; Prod Deferred):** Dependency audits (`0` CVEs), `pytest` (`30/30`), Admin TOTP MFA + Redis fail-closed state implemented on branch/code; awaiting approval for Render DB Basic upgrade, `REDIS_URL`, and `ADMIN_MFA_REQUIRED=true`.
- **Phase 3 & 4 (Complete on `feat/civic-design-system-audit`):** Design tokens, `360px`–`1440px` layout polish, `Ctrl+K` Quick Search, Breadcrumbs, Helplines, Debounced Filters, and P1 Document Generator optional-placeholder fix (`04e18f4`, `a3dc074`).
- **Phase 5 (Next — AI Reliability & Evidence):** Add explicit `last_verified_at` / stale-record warning badges across scheme & AI citation cards and refine field-level source attribution UI.
- **Phase 6 (Next — Government Intelligence Hub, Staged Read-Only):**
  1. Stage 6A: Produce `SCHEME_DATA_MODEL.md`, `GOVERNMENT_SOURCE_REGISTRY.md`, and `SCHEME_VERIFICATION_POLICY.md` covering official central + 28-State/8-UT sources (SSRF/robots.txt compliant).
  2. Stage 6B: Extend `OfficialSource` + `GovernmentNews` + `SchemeVersion` diff detection in isolated dev/staging (`LEVEL 1/2/3` verification policy; never auto-publish high-impact changes).
  3. Stage 6C: Expose `/news` citizen page + Admin Intelligence Queue UI.
- **Phase 7–9 (Approval-Gated):** Render PostgreSQL Basic upgrade (before Dec 21, 2026), Managed Redis provisioning, Admin MFA activation, full staging/live regression, and controlled rollout to `main`.
