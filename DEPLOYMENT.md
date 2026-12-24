# Deployment Guide — Vercel + Render + Neon

This project uses a **split deployment**:
- **Frontend (`frontend/`, Next.js 15)** → **Vercel**
- **Backend (`src/tax_lab/api/main.py`, FastAPI)** → **Render** (uses `render.yaml` & `requirements-api.txt`)
- **Vector Database** → **Neon Postgres + PgVector**

---

## 1. Push to GitHub
Before pushing, verify `.gitignore` excludes `.env`, `*.pdf`, `frontend/node_modules/`, and `frontend/.next/`.
Do commit:
- `src/tax_lab/`
- `frontend/` (excluding `node_modules/` and `.next/`)
- `data/processed/rag_index/chunks.jsonl` and `data/processed/quality_report.json`
- `data/learning/`
- `requirements-api.txt` and `render.yaml`

## 2. Deploy FastAPI Backend on Render
1. Go to https://dashboard.render.com → **New** → **Blueprint** and select your GitHub repo.
2. Render auto-detects `render.yaml`. Fill in the `sync: false` secrets:
   - `DATABASE_URL` — your Neon Postgres connection string
   - `GOOGLE_API_KEY` — your Google AI Studio Gemini API key
   - `ALLOWED_ORIGINS` — set this after Step 3 (e.g., `https://your-app.vercel.app`)
3. Wait for deploy to finish and copy your Render URL (e.g., `https://pakistan-tax-learning-lab-api.onrender.com`).
4. Verify `/api/health` returns `{"status":"ok",...}`.

## 3. Deploy Next.js Frontend on Vercel
1. Go to https://vercel.com/new and import the same GitHub repo.
2. Set **Root Directory** to **`frontend`** (in Project Settings — `vercel.json` does not set `rootDirectory`).
3. Framework preset is auto-detected as **Next.js**.
4. Add Environment Variable:
   - `NEXT_PUBLIC_API_URL` = your Render URL (no trailing slash, e.g. `https://pakistan-tax-learning-lab-api.onrender.com`)
5. Click **Deploy**.

## 4. Connect CORS
Copy your live Vercel URL (e.g. `https://your-app.vercel.app`), set `ALLOWED_ORIGINS` on Render to that URL, and redeploy Render.

## Notes
- **Ephemeral disk on free hosts:** On Render free tier, `data/progress.json` and newly generated `data/learning/*.json` packs reset when the instance sleeps/redeploys. Move progress & study packs into Neon Postgres if you want permanent cloud persistence.
- **Neon vectors:** To finish uploading the remaining 563 chunks to Neon once Gemini Free Tier quota is available:
  ```powershell
  python scripts/build_index.py --push-neon --neon-offset 1855 --neon-batch-size 40 --neon-sleep 50
  ```
