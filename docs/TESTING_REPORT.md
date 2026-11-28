# JanAdhikar — Testing & Quality Assurance Report

## 1. Backend Automated Test Suite (`pytest`)
Command: `cd backend; .\.venv\Scripts\python.exe -m pytest -v`
Result: **9 / 9 tests PASSED** (0 failed)

| Test Case | Scope Verified | Result |
|---|---|---|
| `test_health_and_security_headers` | `/health` + `X-Content-Type-Options`, `X-Frame-Options`, `Content-Security-Policy` | PASS |
| `test_states_and_uts_count` | All 28 States + 8 UTs (36 total) + district lookup (`/api/v1/states/UP`) | PASS |
| `test_schemes_discovery_and_eligibility` | Scheme search (`PM-KISAN`), detail page, and rules-based eligibility check | PASS |
| `test_problem_diagnosis_no_unnecessary_office_visit` | Guided diagnosis returning `govt_delay` with `requires_office_visit=False` | PASS |
| `test_ai_rag_citations_hindi_and_abstention` | Bilingual EN/HI RAG retrieval with citations + abstention on unverified out-of-domain queries | PASS |
| `test_ai_safety_blocks_pii_and_prompt_injection` | Blocks 12-digit Aadhaar, OTPs, and prompt-injection attempts | PASS |
| `test_document_drafting_blocks_sensitive_fields` | Hindi template rendering + blocking UPI PINs in draft inputs | PASS |
| `test_auth_cases_export_and_erasure` | Registration with DPDP consent, personal cases + events, JSON data export, `403` citizen->admin block, DPDP account erasure | PASS |
| `test_admin_rbac_and_separation_of_duties` | Draft creation, review submission, role check (`content_editor` blocked from approving), independent `approver` approval & publishing, audit logging | PASS |

---

## 2. Database Migration & Seed Verification
- `alembic upgrade head` executed cleanly against SQLite (`001_initial_schema`), creating all 28 relational tables.
- Seed verified: **36 States/UTs**, **14 Verified Schemes**, **9 Problem Diagnosis Workflows**, **10 Verified Knowledge Articles**, **7 Bilingual Document Templates**.

---

## 3. Frontend Production Build (`next build`)
- `npm run build` compiled all **31 static & dynamic Next.js App Router routes** cleanly with zero TypeScript or bundler errors.

---

## 4. Browser Visual & Interactive QA (Desktop `1280x800` & Mobile `390x844`)
- Verified live at `http://localhost:3000` (with FastAPI backend at `http://127.0.0.1:8000`).
- **Pages & Flows Verified:** Homepage (`/`), EN/हिन्दी toggle, Hero search → `/assistant`, `/schemes` search & beneficiary filtering, `/problems/pension-payment-delays` interactive diagnosis, `/documents` draft preview & Print/Download buttons, `/directory` (36 States/UTs), and all 19 tested internal/module/legal links returning HTTP 200.
- **Responsive Check:** Zero horizontal overflow on desktop (`1280x800`) and mobile (`390x844`), mobile menu drawer working cleanly.
- **Defects Caught & Fixed:**
  1. Formatted `**bold**` spans cleanly inside `/assistant` responses instead of raw asterisks.
  2. Translated footer navigation links into Hindi when हिन्दी mode is active.
  3. Shortened hero search placeholder so it does not truncate on mobile or desktop viewports.

---

## 5. Deployment Status & Scope Limitations
- **Local Verification:** Fully verified locally on Windows (`http://localhost:3000` & `http://127.0.0.1:8000`).
- **Docker / Managed Cloud:** `docker` is not installed on the local workstation, and cloud hosting credentials (Vercel, Render/Railway, Neon/Supabase, Upstash) were not provided; therefore public cloud deployment has not been executed and must be completed using `docs/DEPLOYMENT_AND_GSC.md`.
- **External LLM Keys:** Tested with the built-in `grounded_deterministic` RAG synthesizer (`GEMINI_API_KEY` / `OPENAI_API_KEY` unset locally). External LLM providers are ready via `.env` configuration.
