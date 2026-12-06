# JANADHIKAR — Your Rights. Your Solutions.

**Live Platform:** [https://janadhikar-web.onrender.com](https://janadhikar-web.onrender.com)  
**Founded & Created by:** **Ishuraj Gupta**

> **Independent Citizen Assistance Platform for India**  
> *Note: JanAdhikar is an independent social-impact technology platform and is NOT an official government website or department.*

JanAdhikar helps Indian citizens across all **28 States and 8 Union Territories** understand public service problems, discover verified Central and State government schemes, diagnose delayed or rejected applications, and prepare bilingual (English & Hindi) formal letters and applications.

---

## Key Capabilities

- **AI Citizen Assistant (RAG + Rules Engine):** Bilingual English & Hindi support, jurisdiction detection, hybrid vector + keyword retrieval strictly from verified official sources, 4-tier problem separation (Citizen-Fixable / Bank-Dept / Government Processing Delay / Official Intervention), mandatory citations & verification dates, automatic abstention when evidence is insufficient, and PII/OTP/Aadhaar/Prompt-Injection protection.
- **Explore Government Schemes:** Filterable directory of Central & State schemes with benefits, eligibility rules, required documents, preliminary eligibility checker, and direct official `.gov.in` / `.nic.in` links.
- **Problem Diagnosis Engine:** Guided interactive workflows for Pension delays, PM-KISAN issues, Scholarship rejections, DBT/NPCI validation, Missing documentation, Ration cards (ONORC), Application rejections, Status confusion, and Civic complaints.
- **Application & Document Generator:** Guided Hindi & English templates with editable live preview, print-ready layout, PDF export, document checklists, and sensitive-credential blocking.
- **State & District Directory:** Complete coverage of all 28 Indian States and 8 Union Territories with transparent verification status.
- **Optional Citizen Dashboard (DPDP Act 2023):** Personal case tracking, saved conversations, document history, JSON data export, and instant account deletion.
- **RBAC Admin & Verification Console:** 7 roles (`super_admin`, `state_admin`, `researcher`, `content_editor`, `reviewer`, `approver`, `support_admin`) with strict **author ≠ approver** separation of duties and audit logging.

---

## Repository Structure

```
JanAdhikar/
├── backend/                  # FastAPI backend, SQLAlchemy models, Alembic migrations, AI/RAG engine & pytest suite
│   ├── app/
│   │   ├── ai/               # RAG retrieval, safety guards & document drafting
│   │   ├── core/             # Config, security, MFA, CAPTCHA, rate limiting, notifications & OAuth
│   │   ├── db/               # Database session & seed scripts
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── routers/          # API route handlers (auth, admin, schemes, cases, assistant, etc.)
│   │   └── schemas/          # Pydantic request/response schemas
│   ├── alembic/              # Database schema migrations
│   ├── tests/                # Security, RBAC, auth & API regression tests
│   └── requirements.txt
├── frontend/                 # Next.js 15 App Router, TypeScript & Tailwind CSS
│   └── src/
│       ├── app/              # Pages & routes (public, dashboard, admin, auth)
│       ├── components/       # Shared UI & auth components
│       ├── context/          # Auth & language context providers
│       └── lib/              # API client & i18n helpers
├── docs/                     # Architecture, Deployment, Testing & Zero-Trust Security Reports
├── scripts/                  # Local dev control scripts (janadhikar-control.ps1)
├── .github/workflows/        # CI pipeline (pip-audit, pytest, npm audit, tsc, next build) & keep-warm job
├── docker-compose.yml        # PostgreSQL (pgvector) + Redis + FastAPI + Next.js
├── render.yaml               # Render blueprint deployment configuration
├── JanAdhikar-ON-OFF.bat     # Windows one-click local dev server toggle
├── .env.example
└── README.md
```

---

## Local Installation & Running

### 1. Backend (FastAPI + Alembic + SQLite/PostgreSQL)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
API docs available at `http://localhost:8000/api/docs`.

### 2. Frontend (Next.js)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000`.

### 3. Docker Production Stack
```bash
cp .env.example .env
# Edit .env with strong SECRET_KEY and DB password
docker compose up --build -d
```

---

## Testing

```powershell
# Backend Unit, Integration, AI Safety, & RBAC Tests
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend Production Build Verification
cd frontend
npm run build
```

---

## Seeded Development Accounts (Rotate Before Production!)
For local verification of RBAC separation-of-duties workflows (password: `JanAdhikar@2026!`):
- `editor@janadhikar.org` (`content_editor`)
- `reviewer@janadhikar.org` (`reviewer`)
- `approver@janadhikar.org` (`approver`)
- `superadmin@janadhikar.org` (`super_admin`)
- `citizen@janadhikar.org` (`citizen`)

---

## Documentation
- [Architecture & Product Spec (A–J)](docs/ARCHITECTURE.md)
- [Production Deployment & Google Search Console Guide](docs/DEPLOYMENT_AND_GSC.md)
