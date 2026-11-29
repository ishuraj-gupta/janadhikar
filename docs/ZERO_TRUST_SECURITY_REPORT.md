# JanAdhikar — Zero-Trust Security Audit, Remediation & Verification Report

**Date:** 2026-11-29  
**Scope:** Full-stack codebase audit (`backend/`, `frontend/`, `render.yaml`, `.env.example`, `.github/workflows/`), local static bundle & HTTP proxy checks, and local automated security attack simulations (`pytest` against isolated SQLite databases).  
**Production Safety Notice:** Per instructions, no destructive tests were executed against production (`janadhikar-api`, `janadhikar-db`, `janadhikar-web`), and no automatic deployment (`git push`) was triggered.

---

## 1. Executive Summary & Deployment Verdict

JanAdhikar has been audited and hardened under Zero-Trust principles so that inspecting or modifying browser Developer Tools, HTML, JavaScript, `localStorage`/`sessionStorage`, cookies, or API request parameters cannot bypass server-side authentication, authorization, or cross-user data isolation.

- **Deployment Readiness Status:** **CONDITIONALLY SAFE** (Codebase & Automated Security Controls Ready; Operational Steps Pending Before Public Rollout)
  - **Code & Automated Verification:** Zero unresolved Critical or High-severity code/authorization vulnerabilities found in the audited endpoints and frontend build (`19/19` pytest suites passing, `92/92` static pages compiled, `0` source maps, `0` leaked backend secrets in `frontend/out`).
  - **Conditions Before Public Open Launch (External/Operational):**
    1. Deploy the newly hardened local commits (once reviewed and pushed to `origin/main`).
    2. Rotate/verify live Render `janadhikar-db` does **not** retain active demo users from initial `0.1` boot with the dev seed password (`JanAdhikar@2026!`)—any previously seeded `superadmin@janadhikar.org` / `editor@janadhikar.org` / `reviewer@janadhikar.org` / `approver@janadhikar.org` / `citizen@janadhikar.org` rows in production DB should be disabled or have their passwords rotated.
    3. Configure Email OTP (`EMAIL_PROVIDER` + key) and SMS OTP (`SMS_PROVIDER` + MSG91/Twilio credentials) in Render `janadhikar-api` Environment Variables (endpoints fail closed with `503` until configured).
    4. Publish the Google Auth Platform app from `Testing` to `Production` in Google Cloud Console (`healthy-zone-516118-b8`) once Branding links are completed.
    5. Upgrade `next` / `postcss` when moving to Next.js 16 (see `npm audit` findings below).

---

## 2. Architecture & Data-Flow Trust Map

| Layer | Technology & Location | Security Boundary & Data Handled |
| --- | --- | --- |
| **Static Frontend & Edge Proxy** | Next.js 15 (`output: "export"`, `frontend/`), Render Static CDN (`render.yaml`), `frontend/serve-static.mjs`, `frontend/vercel.json` | Public static HTML/JS only. Zero DB/OAuth/SMTP/SMS secrets. Same-origin `/api/v1/*` proxy forwards cookies (`HttpOnly`) & `X-CSRF-Token`. Stores only UI prefs (`ja_lang`, `ja_state`, `ja_contrast`) in `localStorage` and temporary `ja_google_rm` (`0`/`1`) in `sessionStorage` during OAuth redirect. |
| **API Gateway & Middleware** | FastAPI (`backend/app/main.py`) | CORS allowlist (no wildcard `*` allowed in prod), security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, strict API `CSP`, `HSTS`, `Permissions-Policy`, `X-Permitted-Cross-Domain-Policies: none`), `Cache-Control: no-store` on `/auth`, `/users`, `/cases`, `/admin`, `/ai`, and global sanitized 500 error handler. |
| **Authentication & Sessions** | `backend/app/routers/auth.py`, `backend/app/core/security.py`, `otp_service.py`, `google_oauth.py`, `notifications.py` | Argon2id password hashing (12–128 chars, complexity, compromised/personal checks), 6-digit CSPRNG OTP (`secrets.randbelow`, HMAC-SHA256 hashed, 5-min TTL, single-use, 5 attempts, 60s cooldown, per-target/IP quota), Google OAuth2/OIDC RS256/ES256 JWKS verification, `UserSession` refresh rotation with reuse detection, `HttpOnly` + `Secure` + `SameSite=Lax` cookies + double-submit `X-CSRF-Token`. |
| **User Private Data & RBAC** | `backend/app/routers/users.py`, `cases.py`, `admin.py`, `ai.py` | Ownership enforced server-side via JWT `sub` (`User.id == resource.user_id`) and session revocation (`sv == user.session_version` + `UserSession.revoked_at IS NULL`). Recent auth (`15m`) enforced on password/contact changes and admin role updates. |
| **Database** | PostgreSQL (`janadhikar-db` in prod) / SQLite (local dev/tests) via SQLAlchemy 2.0 ORM (`backend/app/models/models.py`) | Parameterized ORM queries, UUID PKs, FK `ON DELETE CASCADE`/`RESTRICT`, unique constraints on `email`, `phone_number`, `google_sub`, `refresh_token_hash`. |

---

## 3. Vulnerabilities & Gaps Discovered and Fixed

| ID | Severity | Finding & Affected Files | Fix Implemented & Verified |
| --- | --- | --- | --- |
| **SEC-01** | **Critical** | `backend/app/db/seed.py` seeded active `super_admin`, `content_editor`, `reviewer`, `approver`, and `citizen` accounts with a publicly committed password (`JanAdhikar@2026!`) even in `production`. | Restricted demo active password seeding to non-production (`environment != "production"`). In `production`, system attribution rows are created `is_active=False`, `account_status="system_disabled"`, `password_hash=None` unless explicit `BOOTSTRAP_SUPERADMIN_PASSWORD` is supplied via env. Added `"janadhikar@2026!"` to `COMMON_COMPROMISED_PASSWORDS` in `backend/app/core/security.py`. |
| **SEC-02** | **High** | `backend/app/core/config.py` had a hardcoded fallback `SECRET_KEY` without failing closed if `ENVIRONMENT=production` launched with the default/short secret or wildcard CORS (`*`). | Added `Settings.validate_production_security()` invoked on FastAPI lifespan startup in `backend/app/main.py`; raises `RuntimeError` if production uses the dev key, `<32` char secret, or `*` in `CORS_ORIGINS`. |
| **SEC-03** | **High** | `PATCH /api/v1/admin/users/{user_id}/role` in `backend/app/routers/admin.py` did not require recent re-authentication, allowed self-role changes, and did not revoke the target user's active sessions/JWTs on promotion/demotion. Also `state_admin` had no jurisdiction check on `/admin/knowledge`. | Required `require_roles_with_recent_auth("super_admin")`, rate limiting, blocked self-demotion, incremented `u.session_version += 1` + revoked all active `UserSession`s immediately on role update, and added `_get_article_or_404_scoped` so `state_admin` can only create/update/submit articles matching `assigned_state_code`. |
| **SEC-04** | **High** | `POST /api/v1/auth/logout` depended on `get_current_user_optional`, failing with `401` if `ja_access_token` had expired after 15 min—leaving `ja_refresh_token` unrevoked and auth cookies uncleared. | Rewrote `logout` in `backend/app/routers/auth.py` using `decode_token(..., verify_exp=False)` across Bearer/access/refresh tokens while enforcing `hmac.compare_digest` CSRF validation on cookie-based calls, revoking the matching `UserSession` and clearing cookies. |
| **SEC-05** | **High** | `POST /api/v1/auth/reauthenticate` and `POST /api/v1/users/me/change-password` lacked rate limits and failed-password attempt lockouts, permitting unlimited current-password guesses by a stolen-session holder. | Added `enforce_rate_limit` + `failed_login_attempts` / `locked_until` enforcement (`reauth_failed` / `password_change_failed`); 5 bad attempts lock account and revoke active session in `reauthenticate`. |
| **SEC-06** | **Medium-High** | `POST /api/v1/auth/google/phone/send` and `/google/phone/verify` did not check `locked`/`suspended`/`system_disabled` or guard against overwriting an already-verified phone with an unused `google_phone` flow token. | Blocked inactive/locked/suspended users and returned `409 Conflict` if `user.phone_verified and user.phone_number` are already set. |
| **SEC-07** | **Medium-High** | `/api/v1/cases`, `/api/v1/admin`, and `/api/v1/ai` lacked `Cache-Control: no-store` headers; API CSP allowed `script-src 'self' 'unsafe-inline'`; no global sanitized 500 handler existed in `backend/app/main.py`. | Added `no-store, no-cache, must-revalidate` + `Vary: Cookie, Authorization` to `/auth`, `/users`, `/cases`, `/admin`, `/ai`; tightened API CSP to `default-src 'none'; frame-ancestors 'none'`; added `unhandled_exception_handler` returning generic 500 JSON. |
| **SEC-08** | **Medium** | Anonymous `/api/v1/ai/chat` bound conversations only to `ip_hash` (risking CGNAT collision); `/ai/explain` and `/ai/draft` lacked rate-limit dependencies; in-memory rate-limit/cache dicts in `rate_limit.py` could grow unboundedly. | Bound anonymous conversations to `hash_identifier(f"{ip_hash}:{get_user_agent_hash(request)}")`; added `enforce_rate_limit` to `/ai/explain` & `/ai/draft`; added stale-entry pruning in `rate_limit.py`. |
| **SEC-09** | **Medium** | `DELETE /api/v1/users/me` left `ContentReport.reporter_email` and `OTPChallenge` rows matching `target_hash`; `POST /auth/refresh` compared CSRF strings with `!=`. | Cleared matching `OTPChallenge` rows and nullified `ContentReport.reporter_email` on erasure in `backend/app/routers/users.py`; switched `/auth/refresh` CSRF check to `hmac.compare_digest` + added rate limiting. |
| **SEC-10** | **Medium** | OAuth `code` & `state` remained in browser history URL on `frontend/src/app/auth/google/callback/page.tsx`; `serve-static.mjs` proxy accepted non-`/` relative paths like `@evil.com` and lacked `OUT_DIR + path.sep` guard; `vercel.json` missed CSP/HSTS/no-store headers. | Stripped query params immediately via `window.history.replaceState` + cleared `ja_google_rm`; hardened `serve-static.mjs` path validation & `no-store` headers on `/admin`, `/dashboard`, `/auth`; aligned `vercel.json` and `render.yaml` headers. |

---

## 4. Complete API Endpoint Security Inventory

| Endpoint Group | Endpoints | Auth & Role Enforcement | Ownership / Validation / Rate Limit |
| --- | --- | --- | --- |
| **Health & Public** | `GET /health`, `GET /api/v1/states*`, `GET /api/v1/schemes*`, `GET /api/v1/categories`, `GET /api/v1/sources`, `GET /api/v1/problems*`, `GET /api/v1/templates`, `POST /api/v1/reports`, `POST /api/v1/contact` | Public intentionally (published data only; no user PII returned). | Parameterized SQLAlchemy queries; `/reports` & `/contact` rate-limited (`15/min`). |
| **Auth** | `POST /api/v1/auth/register/*`, `login/*`, `otp/resend`, `google/*`, `recovery/*`, `refresh`, `reauthenticate`, `logout`, `logout-all` | Public entry for auth flows with CSPRNG OTP / Google OIDC RS256 verification / Argon2id; `reauthenticate` & `logout-all` require `get_current_user`. | Rate-limited (`20/min`), CSRF double-submit on cookie mutations, single-use flow tokens/OTPs, refresh rotation + reuse detection. |
| **User Profile & DPDP** | `GET /api/v1/users/me`, `GET/DELETE /me/sessions*`, `POST /me/change-password`, `POST /me/contact/*`, `PATCH /me/preferences`, `GET/DELETE /me` | `get_current_user` (`is_active=True`, `account_status="active"`, `sv` & `UserSession` verified). | `change-password` & `contact/*` require `require_recent_auth` (15m) + CSRF + rate limit. All queries scoped to `user.id`. |
| **Personal Cases** | `POST/GET /api/v1/cases`, `GET/PATCH/DELETE /api/v1/cases/{case_id}`, `POST /api/v1/cases/{case_id}/events` | `get_current_user`. | Every query enforces `Case.user_id == user.id` (404 on mismatch). `no-store` headers. |
| **AI & Drafting** | `POST /api/v1/ai/chat`, `classify`, `diagnose`, `eligibility-check`, `explain`, `draft`, `feedback` | Optional auth (guest-first). Saved `Conversation` & `GeneratedDocument` strictly bound to `user.id` when signed in. | `SENSITIVE_PATTERNS` + `INJECTION_PATTERNS` guard; rate limits on `/chat`, `/explain`, `/draft`, `/feedback`. |
| **Admin RBAC** | `POST/PATCH/POST /api/v1/admin/knowledge*`, `GET /reviews`, `GET /audit-logs`, `GET/PATCH /reports*`, `GET /users`, `PATCH /users/{id}/role`, `GET /analytics` | `require_roles(...)` per role; `/users/{id}/role` requires `require_roles_with_recent_auth("super_admin")`. | Separation of duties (`author_id != actor.id`), `state_admin` state scoping, `AuditLog` tracking, immediate session revocation on role update. |

---

## 5. Verification Evidence & Test Results

### Automated Tests Executed After Final Edits
1. **Backend Security & Attack Simulation Suite (`backend/.venv/Scripts/python.exe -m pytest -v`):**
   - `tests/test_api_and_security.py`: **9/9 PASSED** (health/headers, 36 states/UTs, schemes/eligibility, diagnosis, RAG bilingual + abstention, PII/injection block, document draft PII block, user auth/cases/DPDP export+erasure, RBAC separation of duties).
   - `tests/test_auth_security_full.py`: **7/7 PASSED** (validation + incomplete account lock, OTP expiry/attempt limit/60s cooldown, login lockout/refresh rotation+reuse revocation/logout, Google ID token/state/email-verified/account-linking/phone onboarding, enumeration-safe recovery + session revocation, contact change + recent auth + CSRF, conversation IDOR + mass assignment + redirect allowlist + SQLi/XSS rejection).
   - `tests/test_zero_trust_security.py`: **3/3 PASSED** (cross-user Alpha/Beta case/conversation/session isolation, forged/wrong-secret/`alg=none` JWT rejection, unauthenticated direct API denial, anonymous CGNAT/UA isolation, admin recent-auth role change + immediate session revocation + self-demotion block + `state_admin` isolation, expired-cookie logout revocation, reauth brute-force lockout, `no-store` headers, DPDP erasure cleanup, production `SECRET_KEY`/CORS/seed fail-closed checks).
   - **Total:** **19 passed in 8.86s** (`0` skipped, `0` failed).
2. **Frontend TypeScript, Production Build & Bundle Hygiene (`frontend/`):**
   - `npx tsc --noEmit` + `npm run build`: **Exit code 0**, `92/92` static pages generated cleanly (`output: "export"`).
   - Production bundle scan (`frontend/out`): `SOURCE_MAP_COUNT=0`, `STATIC_SECRET_LEAK_COUNT=0`.
   - Local static server (`serve-static.mjs`) verification: `/admin` returned `HTTP 200` with `Cache-Control: no-store, no-cache, must-revalidate` and `Content-Security-Policy`; `/api/v1/@evil.com` blocked with `HTTP 400`.
3. **Dependency Audit (`npm audit` in `frontend/`):**
   - **2 vulnerabilities (1 moderate, 1 high)** reported in `postcss <=8.5.22` (transitive dependency inside `next@15.1.0` used at CSS build time; upgrading requires major version jump to `next@16.4.6`).
   - Backend packages (`backend/requirements.txt` + `.venv`): inspected via `pip list` (`fastapi 0.165.0`, `PyJWT 2.15.1`, `cryptography 50.0.2`, `argon2-cffi 25.1.0`, `SQLAlchemy 2.1.9`, `pydantic 2.14.4`).

### Tests Not Performed / Limitations
- **OWASP ZAP / Live Production Pentesting:** Not run (per safe-testing policy avoiding automated attack traffic against Render/Neon production).
- **`pip-audit`:** Not installed in the offline `.venv` environment; Python package versions were inventoried via `pip list` only.
- **Database Engine-Level RLS:** PostgreSQL Row-Level Security (RLS) is not configured because PostgreSQL is accessed exclusively by the FastAPI backend using ORM-enforced `user_id` scoping rather than direct client-to-DB PostgREST/Supabase browser access.

---

## 6. Category Security Scores (Evidence-Based)

| Category | Score | Basis |
| --- | --- | --- |
| **Authentication & Session Security** | **93 / 100** | Argon2id, Email+SMS CSPRNG OTP, Google OIDC JWKS verification, refresh rotation/reuse revocation, reauth lockout, and expired-cookie logout all verified by automated tests. (-7: Email/SMS OTP delivery pending provider env keys on Render; Google OAuth currently in `Testing` mode). |
| **Authorization & Cross-User Isolation** | **96 / 100** | Ownership enforced via JWT `sub` across `/users`, `/cases`, `/ai/chat`, `/sessions`, plus `state_admin` scoping and immediate session revocation on role updates, verified by cross-user attack simulations. |
| **Frontend & Browser Storage Security** | **92 / 100** | Zero tokens/secrets in `localStorage`/`sessionStorage`/bundles, `0` source maps, OAuth URL param stripping, CSP/HSTS/XFO/no-store headers verified. (-8: `postcss` build-time advisory inside Next 15 and `'unsafe-inline'` in static CSP for Next.js inline hydration scripts). |
| **Database & Data Privacy (DPDP)** | **94 / 100** | Parameterized ORM queries, no hardcoded prod demo passwords, masked PII, sensitive pattern blocking, full DPDP export & erasure cleanup verified. (-6: Production DB should be audited once to deactivate any earlier `seed.py` demo users created prior to this patch). |
| **API & Infrastructure Hardening** | **92 / 100** | Production fail-closed `SECRET_KEY`/CORS validation, rate limiting with memory pruning, proxy path validation, sanitized 500 handler, `no-store` headers. (-8: In-memory rate limits reset across workers unless `REDIS_URL` is configured). |
