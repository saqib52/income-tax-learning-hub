# Pakistan Income Tax Learning Lab

An AI-powered **educational** learning platform for mastering Pakistan's Income Tax Law from beginner to advanced level.

> **Strict Educational Scope:** This project does **not** include tax calculators, IRIS integrations, return filing systems, or professional tax advisory tools.

---

## Architecture Overview

- **Phase 1 — Document Intelligence (`src/tax_lab/ingestion/`, `parser/`, `reporting/`):** Extracts text (PyMuPDF + optional Tesseract OCR fallback) and tables (`pdfplumber`), identifies Chapters/Parts/Divisions/Sections/Rules/Schedules, preserves 1-indexed PDF page references, and outputs JSONL + extraction quality reports.
- **Phase 2 — Hybrid RAG & Citation Engine (`src/tax_lab/rag/`):** Combines local BM25 + exact-citation boosting (`Section X`, `Rule Y`, `Nth Schedule`) with **Neon Postgres + PgVector** semantic search (`GoogleGenAIEmbedding`, 768 dims). Strictly separates `[STATUTORY LAW]` from `[NON-STATUTORY SUMMARY]` (KPMG/WHT Card).
- **Phase 3 — Learning Content Engine (`src/tax_lab/learning/`):** Generates citation-verified **Study Packs** containing Detailed Legal Notes, Simple English, **Urdu (`اردو`)** explanations, legal terminology, comparison tables, section-by-section analysis, **maximum Mermaid decision trees**, Beginner/Intermediate/Advanced case studies, flashcards, and MCQs/assessments.
- **Phase 4 — Learning Dashboard:**
  - **Next.js 15 Frontend (`frontend/`)** + **FastAPI Backend (`src/tax_lab/api/main.py`)** (recommended)
  - **Streamlit Backup UI (`app.py`)**

---

## Quick Start (Local)

### 1. Install Dependencies
```powershell
pip install -e ".[rag,api,dev]"
cd frontend
npm install
cd ..
```

### 2. Configure Environment
Copy `.env.example` to `.env` and fill in your values:
```env
DATABASE_URL=postgresql://user:password@ep-xxxx.neon.tech/neondb?sslmode=require
PGVECTOR_TABLE=tax_lab_chunks
PGVECTOR_EMBED_DIM=768
PGVECTOR_SCHEMA=public
GOOGLE_API_KEY=your-google-ai-studio-api-key
GEMINI_LLM_MODEL=gemini-3.5-flash
ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

### 3. Run Both Servers
- **Terminal 1 — FastAPI Backend (`http://localhost:8000`):**
  ```powershell
  uvicorn tax_lab.api.main:app --app-dir src --reload --port 8000
  ```
- **Terminal 2 — Next.js Frontend (`http://localhost:3000`):**
  ```powershell
  cd frontend
  npm run dev
  ```
Open **http://localhost:3000** in your browser.

---

## Adding New PDFs or Replacing Older PDFs

### Important Folder Rule
`scripts/ingest_pdfs.py` scans **`data/raw/*.pdf` first**. It only falls back to the project root folder (`d:\Income Tax learning\*.pdf`) when `data/raw/` is empty.

**Best practice:** Keep **all** active source PDFs together in **`data/raw/`** so every document gets processed in the same run.

### Automatic Document Naming (`source_id`)
The ingestion pipeline infers each document's `source_id` and authority type from its filename:

| Filename contains | Assigned `source_id` | Type | Statutory Law? |
| --- | --- | --- | --- |
| `ordinance` (or `ordinanace`) | `ito-2001` | `ordinance` | Yes |
| `rules` | `itr-2002` | `rules` | Yes |
| `withholding`, `kpmg`, or `wht` (+ `TY-YYYY`) | `wht-card-ty-YYYY` | `kpmg_card` | No (summary) |
| `finance` and `act` (+ `YYYY`) | `finance-act-YYYY` | `finance_act` | Yes |
| Anything else | slugified filename | `other` | No |

---

### Scenario A: Adding a Brand-New PDF (e.g., Finance Act 2027)

1. Put **all** your active PDFs in `data/raw/` (including the new one, e.g. `Finance_Act_2027.pdf`).
2. Run ingestion:
   ```powershell
   python scripts/ingest_pdfs.py
   ```
   *(Add `--enable-ocr` if the new PDF is scanned, or `--skip-tables` for faster text-only extraction on very large PDFs.)*
3. Rebuild the local RAG chunk index (`data/processed/rag_index/chunks.jsonl`):
   ```powershell
   python scripts/build_index.py
   ```
4. *(Optional — push only the new chunks to Neon PgVector)*
   Use `--neon-offset` to skip already-uploaded chunks, or push just the new document after checking `chunks.jsonl`. On Gemini Free Tier (1,000 req/day), keep `--neon-batch-size 40 --neon-sleep 50`.
5. Refresh the dashboard — your new document is immediately searchable in **AI Q&A Search** and available when generating new **Study Packs**.

---

### Scenario B: Replacing an Older PDF with a Newer Version

Example: replacing an older **Income Tax Ordinance 2001** or an older **WHT Card**.

1. **Remove the old PDF** from `data/raw/` (and the root folder, if it was there) and place the **new PDF** in `data/raw/`.
   - Keeping `"ordinance"` in the filename gives it the same `source_id` (`ito-2001`), so `data/processed/ito-2001/` is cleanly overwritten.
   - For a new tax-year WHT Card (e.g. `WHT_Card_TY-2028.pdf`), delete the old `data/processed/wht-card-ty-2027/` folder if you no longer want TY-2027 rates appearing alongside TY-2028.
2. **Re-run ingestion & rebuild the local index:**
   ```powershell
   python scripts/ingest_pdfs.py
   python scripts/build_index.py
   ```
   `chunks.jsonl` is completely rebuilt from whatever currently lives in `data/processed/`, so **local BM25 search immediately drops the old version**.
3. **Remove stale vectors from Neon PgVector before re-uploading:**
   Because Neon stores vectors persistently, delete the replaced `source_id` first so old and new rates never mix:
   ```sql
   DELETE FROM data_tax_lab_chunks
   WHERE metadata_->>'source_id' = 'ito-2001';
   ```
   *(Replace `'ito-2001'` with `'itr-2002'` or `'wht-card-ty-2027'` as needed.)*
   Then re-push the chunks to Neon:
   ```powershell
   python scripts/build_index.py --push-neon --neon-batch-size 40 --neon-sleep 50
   ```
4. **Regenerate affected Study Packs:**
   Existing Study Packs under `data/learning/` are cached snapshots generated at the time you created them. If a new Finance Act or Ordinance changes rates or conditions for a topic, open **Generate Pack** in the dashboard (or run `python scripts/generate_study_pack.py "<topic>"`) to overwrite that pack with the updated law.

---

## Testing
```powershell
pytest -v
```
Frontend production build check:
```powershell
cd frontend
npm run build
```

## Deployment
See [DEPLOYMENT.md](DEPLOYMENT.md) for the **Vercel (Next.js) + Render (FastAPI) + Neon (PgVector)** deployment guide.
