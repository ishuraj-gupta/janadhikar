# Production Deployment & Google Search Console Guide

## 1. Recommended Cost-Effective Production Stack
| Layer | Recommended Managed Hosting | Free / Starter Tier |
|---|---|---|
| **Frontend (Next.js)** | **Vercel** | Hobby/Pro with Global CDN + Automatic HTTPS |
| **Backend (FastAPI Docker)** | **Render** or **Railway** | Web Service via `backend/Dockerfile` |
| **PostgreSQL + pgvector** | **Neon** or **Supabase** | Managed Postgres 16 with `pgvector` extension |
| **Redis Cache / Rate Limit** | **Upstash** | Serverless Redis with TLS |
| **AI Provider** | **Google Gemini API** (or OpenAI) | Set `AI_PROVIDER=gemini` & `GEMINI_API_KEY` |

---

## 2. Step-by-Step Public Deployment Workflow

### Step A: Provision Database & Redis
1. Create a PostgreSQL 16 project on **Neon** or **Supabase**.
2. Enable `pgvector` (`CREATE EXTENSION IF NOT EXISTS vector;`) — note that `backend/alembic/env.py` also runs this automatically on PostgreSQL.
3. Copy the `postgresql+psycopg://...` connection string.
4. Create an **Upstash** Redis database and copy `rediss://...` into `REDIS_URL`.

### Step B: Deploy Backend (Render / Railway)
1. Connect your GitHub repository to Render or Railway, setting root directory to `backend`.
2. Configure environment variables (`SECRET_KEY` generated via `openssl rand -hex 32`, `DATABASE_URL`, `REDIS_URL`, `CORS_ORIGINS=https://your-frontend.vercel.app`, `AI_PROVIDER`, `GEMINI_API_KEY`).
3. Deploy. Render/Railway builds `backend/Dockerfile`, executes `alembic upgrade head`, seeds the initial verified dataset if empty, and starts Gunicorn + Uvicorn workers.
4. Verify `https://your-backend-url/health` returns `{"status": "ok"}`.

### Step C: Deploy Frontend (Vercel OR Render All-in-One)
**Option 1 — 1-Click via Existing Render Blueprint (No extra account needed):**
- `render.yaml` already defines `janadhikar-web` (`frontend/Dockerfile`) pre-wired to `https://janadhikar-api.onrender.com/api/v1`.
- Open your Render Blueprint (`https://dashboard.render.com/blueprint/exs-dc574dl6e07s739mbru0`) and click **Manual sync** to build and launch `https://janadhikar-web.onrender.com`.

**Option 2 — Vercel (Recommended for fastest global CDN):**
1. Sign in and import `ishuraj-gupta/janadhikar` on Vercel with root directory `frontend`.
2. Set `NEXT_PUBLIC_API_URL=https://janadhikar-api.onrender.com/api/v1` and `NEXT_PUBLIC_SITE_URL=https://your-domain.vercel.app` (or custom domain).
3. Deploy and verify HTTPS, `/robots.txt`, and `/sitemap.xml`, then add your Vercel URL to `CORS_ORIGINS` on `janadhikar-api` if different from `https://janadhikar.vercel.app`.

### Step D: Post-Launch Security Hardening
- Rotate or remove seeded demo passwords (`editor@janadhikar.org`, `approver@janadhikar.org`, `superadmin@janadhikar.org`) immediately after initial login.
- Enable automated encrypted database backups (daily snapshots on Neon/Supabase).
- Obtain formal legal review of Privacy Policy (DPDP Act, 2023) and Terms before public promotion.

---

## 3. Google Search Console Setup Guide

1. **Add Property:** Go to [Google Search Console](https://search.google.com/search-console) and select **URL Prefix** (or **Domain** if using a custom domain).
2. **Verify Domain Ownership:**
   - For a custom domain: Add the TXT DNS record provided by Google Search Console at your domain registrar.
   - For a Vercel subdomain: Use the HTML meta tag verification or DNS verification option.
3. **Submit Sitemap:**
   - Under **Indexing → Sitemaps**, submit `https://your-domain/sitemap.xml`.
   - Confirm `robots.txt` (`https://your-domain/robots.txt`) allows public pages and blocks `/admin`, `/dashboard`, `/login`, `/register`, and `/api/`.
4. **Inspect Important URLs:**
   - Use **URL Inspection** on `/`, `/schemes`, `/problems`, `/documents`, `/directory`, and `/sources` to confirm Googlebot can render HTML and Schema.org JSON-LD without blocked resources.
5. **Request Indexing:**
   - Click **Request Indexing** on key hub pages where appropriate (do not expect instantaneous ranking—Google schedules crawling and indexing based on quality and crawl budget).
6. **Monitor Crawl & Performance:**
   - Regularly review **Pages (Indexing)** for 4xx/5xx errors and **Search Performance** for impressions, clicks, and Core Web Vitals.
