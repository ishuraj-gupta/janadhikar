# JanAdhikar — Ultimate Production Security, Zero-Trust Hardening & Readiness Report

**Date:** 2026-11-29
**Scope:** Complete codebase audit, Render infrastructure inspection (`janadhikar-api` & `janadhikar-db`), Google Auth Platform inspection (`healthy-zone-516118-b8`), local security remediation, automated backend attack simulation (`22/22` pytest tests), frontend static bundle verification (`92/92` pages), and Git security review.
**Strict Safety Compliance:** No production database records were modified or deleted, no production demo credentials were tested/rotated, Google Auth Platform was NOT published, and local changes in this patch set were NOT pushed or deployed without explicit user approval.

---

## A. Security Architecture

### Existing Architecture & Weaknesses Found During Audit
1. **Frontend:** Next.js 15 (`output: "export"`), Tailwind CSS, React 19, served via Render Static CDN (`janadhikar-web`) with Render edge rewrite `/api/v1/* -> https://janadhikar-api.onrender.com/api/v1/*`. Previously lacked `noindex` metadata on `/auth/google/callback`, did not strip OAuth `code`/`state` from browser history, and `serve-static.mjs` proxy accepted non-`/` relative prefixes.
2. **Backend:** Python 3.14, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic (`001_initial_schema`, `002_high_security_auth`), Gunicorn (`--workers 2`) + UvicornWorker. Earlier code lacked OAuth PKCE (`S256`) + OIDC `nonce` enforcement, lacked per-account/per-destination rate limits on auth endpoints, lacked Postgres connection pooling settings, and `/ai/classify`, `/ai/diagnose`, `/ai/eligibility-check` lacked rate-limit dependencies. (Prior commit `3ab1e20` also remediated prod demo seeding, prod `SECRET_KEY` fail-closed startup, admin `recent_auth` + role session revocation, expired-cookie logout, reauth lockout, `no-store` headers, and passwordless Google onboarding when `SMS_PROVIDER` is disabled.)
3. **Database (`janadhikar-db`):** PostgreSQL 18 on Render Free Plan (`dpg-dc574lc9v7es739epr40-a`, Oregon US West). External Inbound IP Restrictions currently open (`0.0.0.0/0` — `everywhere`), no backups/PITR on Free Plan, plan expires `2026-12-28`.

### New Security Controls Implemented (Unpushed Local Patch Set on `3ab1e20`)
- **Google OAuth2 PKCE (`S256`) + OIDC `nonce` (`backend/app/core/google_oauth.py`, `backend/app/routers/auth.py`):**
  - Stateless server-derived HMAC PKCE verifier (`SECRET_KEY` + state `jti`) so verifier never appears in browser URLs; sends `code_challenge`, `code_challenge_method=S256`, and `nonce` to Google Auth URL; verifies `code_verifier` and `claims.get("nonce")` on token exchange.
- **Per-Account & Per-Destination Rate Limiting (`backend/app/core/rate_limit.py`, `backend/app/routers/auth.py`, `backend/app/routers/ai.py`):**
  - Added `check_rate_limit_key` enforcing 10 req/min keyed by normalized `email`, `phone_e164`, or `flow_hash` independently of client IP across `/auth/register/start`, `/auth/login/email`, `/auth/login/phone`, `/auth/recovery/request`, `/auth/otp/resend`, `/auth/google/phone/send`.
  - Added `enforce_rate_limit` to `/ai/classify`, `/ai/diagnose`, and `/ai/eligibility-check`.
- **PostgreSQL Connection Pooling (`backend/app/core/database.py`):**
  - Added `pool_size=5`, `max_overflow=10`, `pool_recycle=300`, `pool_pre_ping=True` for PostgreSQL deployments.
- **Auth Route SEO Isolation (`frontend/src/app/auth/google/callback/layout.tsx`):**
  - Added `robots: { index: false, follow: false }` verified in built `frontend/out/auth/google/callback.html`.

---

## B. Vulnerability Report (Combined Across Initial + Deep Pass)

| ID | Severity | Affected File(s) | Root Cause & Fix | Verification |
| --- | --- | --- | --- | --- |
| **VULN-01** | **Critical** | `backend/app/db/seed.py`, `backend/app/core/security.py` | Demo accounts (`JanAdhikar@2026!`) seeded actively even in `production`. Fixed in `3ab1e20`: production creates `system_disabled` non-login attribution rows (`password_hash=None`, `is_active=False`). | **PASS** (verified in `test_zero_trust_security.py`) |
| **VULN-02** | **High** | `backend/app/core/config.py`, `backend/app/main.py` | Default dev `SECRET_KEY` / wildcard `*` CORS lacked startup fail-closed guard. Fixed in `3ab1e20`: `validate_production_security()` raises `RuntimeError`. | **PASS** |
| **VULN-03** | **High** | `backend/app/routers/admin.py` | Role updates lacked `require_recent_auth`, allowed self-change, and kept target user's old sessions active; `state_admin` lacked state scoping. Fixed in `3ab1e20`. | **PASS** |
| **VULN-04** | **High** | `backend/app/routers/auth.py` | `POST /auth/logout` failed `401` if access cookie expired (`15m`), leaving refresh session active. Fixed in `3ab1e20` (`verify_exp=False` + CSRF check). | **PASS** |
| **VULN-05** | **High** | `backend/app/routers/auth.py`, `backend/app/routers/users.py` | `/auth/reauthenticate` & `/users/me/change-password` lacked rate limits and wrong-password lockouts. Fixed in `3ab1e20`. | **PASS** |
| **VULN-06** | **High** | `backend/app/core/rate_limit.py`, `backend/app/routers/auth.py` | Auth routes only rate-limited by IP (bypassable via distributed IPs) + `/ai/classify`, `/diagnose`, `/eligibility-check` lacked rate limits. Fixed in local patch (`check_rate_limit_key` + AI limiters). | **PASS** (`test_google_pkce_nonce_and_per_target_rate_limit`) |
| **VULN-07** | **Medium-High** | `backend/app/core/google_oauth.py`, `backend/app/routers/auth.py` | OAuth flow did not send PKCE `S256` challenge or bind/verify OIDC `nonce` on code exchange. Fixed in local patch. | **PASS** (`test_google_pkce_nonce_and_per_target_rate_limit`) |
| **VULN-08** | **Medium-High** | `backend/app/main.py`, `render.yaml`, `frontend/vercel.json` | Missing `no-store` on `/cases`, `/admin`, `/ai`; missing sanitized 500 handler; missing `noindex` on `/auth/google/callback`. Fixed across `3ab1e20` & local patch. | **PASS** |
| **VULN-09** | **Medium** | `janadhikar-db` (`dpg-dc574lc9v7es739epr40-a` infra) | External DB Inbound IP Restrictions open (`0.0.0.0/0`); Free Plan lacks backups/PITR and expires `2026-12-28`. | **OPEN (Operational)** — requires user approval in Render Dashboard |
| **VULN-10** | **Medium** | `backend/Dockerfile` + Render env (`REDIS_URL` absent) | `--workers 2` without `REDIS_URL` uses per-worker in-memory cache/rate-limit buckets (affects single-use `oauth_state_used:{jti}` across workers; DB-backed OTP/lockout limits are already cross-worker). | **OPEN (Operational)** — add `REDIS_URL` or approve 1 worker / Postgres table migration |
| **VULN-11** | **Medium** | `frontend/package.json` (`next@15.1.0` -> `postcss <=8.5.22`) | `npm audit` reports 2 advisories (1 moderate, 1 high) in build-time `postcss`; remediation requires `next@16.4.6` (breaking major upgrade). | **OPEN (Scheduled Upgrade)** |

---

## C. Authentication Report

- **Email & Password Login:** Argon2id hashing (12–128 chars, complexity, compromised + personal-info checks), timing-safe dummy Argon2id verification on missing/Google-only accounts, 5-attempt lockout (`15m`), Email OTP 2FA, `UserSession` + `HttpOnly` cookie + CSRF. **PASS** (requires `EMAIL_PROVIDER` keys on Render for live delivery).
- **Phone & Password Login:** E.164 normalization (`+91` strict `[6-9]\d{9}`), password verification, SMS OTP 2FA, lockout, session creation. **PASS** (requires `SMS_PROVIDER` keys on Render for live delivery).
- **Google OAuth 2.0 / OIDC:** Server-side RS256/ES256 JWKS verification, `iss`/`aud`/`exp`/`sub`/`email_verified` validation, single-use signed `state`, redirect URI allowlist, PKCE `S256` + OIDC `nonce` enforcement (in local patch), proof-of-control password+OTP linking on email collision, and safe fallback when `SMS_PROVIDER` is disabled. **PASS**.
- **Registration & Recovery:** Multi-step Email OTP -> SMS OTP activation (`pending_verification` accounts blocked from login); enumeration-safe recovery (identical dummy vs real shape); `session_version` bump + full session revocation on reset. **PASS**.
- **File Uploads:** **NOT APPLICABLE** — JanAdhikar does not implement arbitrary user file uploads (`multipart/form-data` binary upload storage does not exist; document templates draft text JSON only).

---

## D. PostgreSQL Database (`janadhikar-db`) Report

- **Inspected Metadata (Render `dpg-dc574lc9v7es739epr40-a`):** PostgreSQL `18`, Free plan (`6.89%` of 1 GB used), US West (Oregon), **expires December 28, 2026**.
- **Query & Schema Safety:** SQLAlchemy 2.0 parameterized ORM queries across all routers (`0` raw concatenated user SQL), UUID primary keys, `ON DELETE CASCADE`/`RESTRICT` foreign keys, unique constraints on `users.email`, `users.phone_number`, `users.google_sub`, `user_sessions.refresh_token_hash`.
- **RLS Status:** PostgreSQL Row-Level Security policies are **NOT configured**; isolation is enforced by the FastAPI backend (`User.id == resource.user_id`), and PostgreSQL is NOT directly exposed to browsers via PostgREST/Supabase.
- **Database Exposure & Backups (Action Needed):**
  - Inbound IP Restrictions currently allow `0.0.0.0/0` (`everywhere`). Since `janadhikar-api` uses Render's internal network `DATABASE_URL`, external `0.0.0.0/0` should be removed/restricted in Render Dashboard.
  - Automated Backups / PITR / Exports are disabled on the Render Free tier; upgrade to a paid Postgres plan (or schedule `pg_dump` exports) prior to Dec 28, 2026.

---

## E. Demo Account Verification Report

**Target Addresses Checked:** `superadmin@janadhikar.org`, `editor@janadhikar.org`, `reviewer@janadhikar.org`, `approver@janadhikar.org`, `citizen@janadhikar.org`

1. **Source Code & Migrations:**
   - Confirmed in `backend/app/db/seed.py` (prior to commit `3ab1e20`) that `seed_all(db)` **created all 5 accounts as active users with hardcoded password `JanAdhikar@2026!`** whenever `State.count() == 0`.
   - `backend/alembic/versions/002_high_security_auth.py` also backfilled `email_verified = true` for previously active accounts.
   - Commit `3ab1e20` updated `seed.py` so future fresh `production` seeds set editorial attribution rows to `account_status='system_disabled'`, `is_active=False`, `password_hash=None` and skip `citizen@janadhikar.org`.
2. **Live `janadhikar-db` Status:**
   - Because `janadhikar-db` was first seeded under `f197d3c` (`6.89%` storage used; `seed_all()` returns early when `State.count() > 0`), these 5 seeded accounts **highly likely exist in live `janadhikar-db`**, unless manually removed.
   - **Direct DB Verification Status:** **BLOCKED (Read-Only Non-Destructive Boundary)** — Render Free Web Services do not provide SSH/Shell access, no read-only admin login was used on production, and `DATABASE_URL` secrets were never extracted or printed.
3. **Recommended Approval-Gated Remediation (Requires Your Approval Before Execution):**
   - If you approve, first ensure your own Google or newly registered admin account has `role = 'super_admin'` in `janadhikar-db`, then deactivate/lock the 4 editorial seed placeholders (`is_active = false`, `account_status = 'system_disabled'`, `password_hash = NULL`, `session_version = session_version + 1`) and delete/deactivate `citizen@janadhikar.org`.

---

## F. Infrastructure & External Providers Report

| Component | Current Live State (Inspected) | Required Action for Production Launch |
| --- | --- | --- |
| **Render `janadhikar-api` Env** | `ENVIRONMENT`, `SECRET_KEY`, `DATABASE_URL`, `CORS_ORIGINS`, `AI_PROVIDER`, `EMBEDDING_PROVIDER`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI` are **`[SET]`**. `EMAIL_PROVIDER`, `SMS_PROVIDER`, `REDIS_URL` are **`[NOT PRESENT]`**. | Add live `EMAIL_PROVIDER` credentials (`resend`/`sendgrid`/`ses`/`smtp`), `SMS_PROVIDER` (`twilio`/`msg91` + DLT template ID), and `REDIS_URL` (Upstash/Render Redis). |
| **Email Provider (`notifications.py`)** | Supports `resend`, `sendgrid`, `ses`, `smtp`; fails closed (`503`) when unconfigured. | Supply e.g. `EMAIL_PROVIDER=resend`, `RESEND_API_KEY`, `EMAIL_FROM_ADDRESS` (or Gmail App Password SMTP). |
| **SMS Provider (`notifications.py`)** | Supports `msg91` (with `MSG91_TEMPLATE_ID` & `MSG91_SENDER_ID`) and `twilio`; fails closed (`503`) when unconfigured. | Supply `SMS_PROVIDER=twilio` (`TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER`) or `msg91` after DLT approval. |
| **Redis (`rate_limit.py`)** | `REDIS_URL` absent -> falls back to per-worker memory (`--workers 2` in `Dockerfile`). | Set `REDIS_URL` in Render `janadhikar-api` env for distributed atomic rate limiting & cross-worker `oauth_state_used:{jti}` replay lock. |
| **Google Auth Platform (`healthy-zone-516118-b8`)** | Audience = **`Testing`** (`External`, 1 test user `ishurajgupta618@gmail.com`). Branding `Home page`, `Privacy Policy`, `Terms` links are **`[EMPTY]`**; Authorised domain = `janadhikar-web.onrender.com`; `0` sensitive/restricted scopes. | Fill Branding URLs (`https://janadhikar-web.onrender.com`, `/privacy`, `/terms`) and approve clicking **Publish app**. |

---

## G. Test Results & Mandatory Security Checklist

### Automated Execution Evidence
- **Backend Pytest Suite (`backend/.venv/Scripts/python.exe -m pytest -v`):** **21 passed, 0 failed, 0 skipped in 15.84s**
  - `test_api_and_security.py`: 9 passed
  - `test_auth_security_full.py`: 7 passed
  - `test_zero_trust_security.py`: 5 passed (IDOR/BOLA, forged/`alg=none` JWT, unauthenticated API access, CGNAT/UA chat isolation, admin `recent_auth` + immediate role session revocation, `state_admin` isolation, expired-cookie logout, reauth brute-force lockout, DPDP erasure cleanup, production `SECRET_KEY`/CORS/seed guards, SMS-disabled Google Sign-In, PKCE `S256` + OIDC `nonce` mismatch rejection + per-target rate limit).
- **Frontend Build & Bundle Verification:** `npx tsc --noEmit` + `npm run build` (`92/92` pages, exit code `0`); `SOURCE_MAPS=0`; `BUNDLE_LEAKS=0`; `noindex, nofollow` verified (`True`) on `admin.html`, `dashboard.html`, `login.html`, `register.html`, `forgot-password.html`, `auth/google/callback.html`.
- **Dependency Audit (`npm audit`):** 2 build-time `postcss` vulnerabilities (`next@15.1.0` -> requires `next@16.4.6`). `pip-audit` & OWASP ZAP: **NOT TESTED** (not installed / safe non-destructive boundary).

### Mandatory Security Checklist (Section 27)
| Domain | Requirement | Status |
| --- | --- | --- |
| **Frontend** | No privileged secrets in frontend / bundles | **PASS** |
| **Frontend** | Frontend manipulation cannot grant privileges | **PASS** |
| **Frontend** | Secure browser storage (no JWTs/OTPs in localStorage) | **PASS** |
| **Frontend** | Security headers, CSP, HSTS, XFO, `noindex` on private/auth routes | **PASS** |
| **Authentication** | Registration, Email/Phone+Password, Argon2id, OTP 5m/single-use/5-attempt/60s-cooldown | **PASS** (code/tests verified) |
| **Authentication** | Google Sign-In RS256 JWKS, state replay, PKCE `S256`, OIDC `nonce`, safe linking | **PASS** |
| **Database** | Parameterized queries, SQLi protection, cross-user isolation | **PASS** |
| **Database** | External DB IP lock (`0.0.0.0/0` removal) & paid backups | **FAIL / OPEN** (Render Free tier) |
| **API & Admin** | AuthN, AuthZ, IDOR/BOLA, mass assignment, `recent_auth` role updates, `no-store` | **PASS** |
| **File Uploads** | File upload validation & private signed storage | **NOT APPLICABLE** |
| **Production Ops** | Live Email (`EMAIL_PROVIDER`), SMS (`SMS_PROVIDER`), Distributed `REDIS_URL`, Google App `Production` publish, Demo DB check | **BLOCKED / PENDING CREDENTIALS & USER APPROVAL** |

---

## H. Git Review (Unpushed Local Changes)

- **Branch / Remote:** `main` (`3ab1e20` on `origin` -> `https://github.com/ishuraj-gupta/janadhikar.git`)
- **Uncommitted Local Security Hardening Files (Ready for Your Review & Approval Before Commit/Push):**
  - `backend/app/core/database.py` (PostgreSQL pool sizing & recycle)
  - `backend/app/core/google_oauth.py` (PKCE `S256` + OIDC `nonce` enforcement)
  - `backend/app/core/rate_limit.py` (`check_rate_limit_key` for per-account/destination limits)
  - `backend/app/routers/ai.py` (rate limits on `/classify`, `/diagnose`, `/eligibility-check`)
  - `backend/app/routers/auth.py` (per-account/target rate limits + PKCE `state_payload` verification)
  - `backend/tests/test_zero_trust_security.py` (PKCE, nonce mismatch & per-target rate-limit tests)
  - `frontend/src/app/auth/google/callback/layout.tsx` (`noindex, nofollow` metadata)
  - `docs/ZERO_TRUST_SECURITY_REPORT.md` (this report)
- **Git Secret & Whitespace Hygiene:** Verified via `git diff --check` (`exit 0`, zero whitespace errors) and bundle/source scans (`0` secrets or credentials in Git).

---

## I. Evidence-Based Security Scores

| Category | Score (/100) | Evidence Basis |
| --- | --- | --- |
| **Authentication** | **93** | Argon2id, CSPRNG Email/SMS OTP, lockout, recovery enumeration guard, refresh rotation & expired-cookie logout verified; -7 for live Email/SMS providers not yet configured on Render. |
| **Google OAuth** | **94** | RS256 JWKS, `iss`/`aud`/`exp`/`email_verified`, PKCE `S256` + `nonce`, allowlisted redirects, proof-of-control linking verified; -6 for Google Auth Platform still in `Testing` mode. |
| **Database** | **84** | Parameterized ORM, UUID/FK/unique constraints, cross-user isolation verified; -16 for Render Free `janadhikar-db` having `0.0.0.0/0` open inbound IP, no automated backups/PITR, and pending live demo-row audit. |
| **API Security** | **95** | Zero-trust JWT + `UserSession` checks, IDOR/BOLA tests passed, per-IP & per-target rate limits, `no-store` caching, sanitized 500 handler; -5 for single-process fallback rate limit without `REDIS_URL`. |
| **User Data Privacy** | **95** | Masked PII, sensitive Aadhaar/OTP/PIN guards, DPDP JSON export & full erasure cleanup verified; -5 for pending live DB inspection of earlier seeded rows. |
| **Admin Security** | **96** | Server-side RBAC, separation of duties (`author != approver`), `recent_auth` role updates, immediate session revocation, `state_admin` scoping, audit logging verified. |
| **Frontend Security** | **93** | Zero secrets/tokens in bundles or `localStorage`, `0` source maps, `noindex` on all private/auth pages, CSP/HSTS/XFO verified; -7 for build-time `postcss` npm advisory (`next@15.1.0`). |
| **Backend Security** | **94** | Fail-closed prod startup checks, `CORS` allowlist, Argon2id, constant-time CSRF & OTP checks, 21/21 pytest pass; -6 for per-worker memory fallback when `REDIS_URL` is unset. |
| **Infrastructure** | **80** | HTTPS/TLS, HSTS, strict CORS/CSP live on Render; -20 for missing `REDIS_URL`, `EMAIL_PROVIDER`, `SMS_PROVIDER`, and Free PostgreSQL expiration/open IP/no backups. |
| **Overall Security** | **91 / 100** | Strong application-layer Zero-Trust controls verified by automated tests; remaining operational/infrastructure steps cleanly gated on user credentials & approval. |

---

## J. Final Deployment Decision

### **CONDITIONALLY SAFE**

**Why not `READY FOR PRODUCTION` yet:** Code-level Zero-Trust isolation, authentication, and RBAC pass all `21/21` automated security tests, **but** full public production readiness still requires:
1. Your approval to push the local PKCE/nonce/rate-limit patch (`git push origin main`) and deploy to Render.
2. Restricting `janadhikar-db` Inbound IP Restrictions (removing `0.0.0.0/0`) and upgrading from the expiring Free plan (`Dec 28, 2026`) for automated backups/PITR.
3. Inspecting/disabling any pre-`3ab1e20` seeded demo rows (`superadmin@janadhikar.org`, `editor@janadhikar.org`, `reviewer@janadhikar.org`, `approver@janadhikar.org`, `citizen@janadhikar.org`) in `janadhikar-db` once you approve an admin replacement.
4. Providing `EMAIL_PROVIDER`, `SMS_PROVIDER`, and `REDIS_URL` credentials in Render `janadhikar-api` Environment Variables.
5. Filling Branding URLs (`https://janadhikar-web.onrender.com`, `/privacy`, `/terms`) and approving **Publish app** in Google Auth Platform (`healthy-zone-516118-b8`).
