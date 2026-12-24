"""FastAPI application exposing Phase 1–3 backend logic to the Next.js frontend.

Strictly educational — no tax calculators, IRIS integration, or advisory endpoints.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from tax_lab.config import DATA_DIR, PROCESSED_DIR, PROJECT_ROOT
from tax_lab.dashboard.data_loader import (
    load_quality_reports,
    load_rag_chunks,
    load_study_packs,
)
from tax_lab.dashboard.progress_store import (
    LearningProgress,
    QuizAttempt,
    load_progress,
    save_progress,
)
from tax_lab.learning.exporter import export_study_pack
from tax_lab.learning.models import StudyPack
from tax_lab.learning.study_pack_builder import generate_study_pack
from tax_lab.rag.keyword_index import KeywordBM25Index
from tax_lab.rag.models import GroundedAnswer
from tax_lab.rag.qa_engine import answer_question
from tax_lab.rag.retriever import HybridRetriever
from tax_lab.rag.vector_store import NeonPgVectorStore, NeonVectorConfig

LEARNING_DIR: Path = DATA_DIR / "learning"
CHUNKS_PATH: Path = PROCESSED_DIR / "rag_index" / "chunks.jsonl"
PROGRESS_PATH: Path = DATA_DIR / "progress.json"


def _load_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    env_file = PROJECT_ROOT / ".env"
    if env_file.exists():
        load_dotenv(env_file)


_load_env()

app = FastAPI(
    title="Pakistan Income Tax Learning Lab API",
    version="0.2.0",
    description="Educational backend powering the Next.js frontend.",
)

def _get_allowed_origins() -> list[str]:
    raw = os.getenv("ALLOWED_ORIGINS", "").strip()
    defaults = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://income-tax-learning-hub.vercel.app",
    ]
    if not raw:
        return defaults
    extras = [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
    return list(dict.fromkeys(defaults + extras))


app.add_middleware(
    CORSMiddleware,
    allow_origins=_get_allowed_origins(),
    allow_origin_regex=r"https://income-tax-learning-hub.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@lru_cache(maxsize=1)
def _get_bm25_index() -> KeywordBM25Index:
    chunks = load_rag_chunks(CHUNKS_PATH)
    return KeywordBM25Index(chunks)


def _find_pack(slug: str) -> StudyPack:
    packs = load_study_packs(LEARNING_DIR)
    for p in packs:
        if p.slug == slug:
            return p
    raise HTTPException(status_code=404, detail=f"Study pack '{slug}' not found.")


# --- Request Schemas ---


class QARequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = Field(default=6, ge=1, le=20)
    source_ids: list[str] = Field(default_factory=list)
    statutory_only: bool = False
    use_neon: bool = False


class GeneratePackRequest(BaseModel):
    topic: str = Field(..., min_length=2)
    queries: list[str] = Field(default_factory=list)
    top_k: int = Field(default=5, ge=2, le=10)
    statutory_only: bool = True


class CaseProgressRequest(BaseModel):
    case_key: str = Field(..., min_length=1)


class FlashcardProgressRequest(BaseModel):
    card_key: str = Field(..., min_length=1)
    mastered: bool


class QuizProgressRequest(BaseModel):
    slug: str = Field(..., min_length=1)
    score: int = Field(..., ge=0)
    total: int = Field(..., gt=0)


class PackSummary(BaseModel):
    slug: str
    topic: str
    generated_at: str
    generation_mode: str
    verification_passed: bool
    valid_references: int
    total_references_checked: int
    mermaid_valid: bool
    case_count: int
    flashcard_count: int
    diagram_count: int
    quiz_count: int
    best_quiz_score: Optional[float] = None


def _summarize_pack(p: StudyPack, progress: LearningProgress) -> PackSummary:
    return PackSummary(
        slug=p.slug,
        topic=p.topic,
        generated_at=p.generated_at.isoformat(),
        generation_mode=p.generation_mode,
        verification_passed=p.verification.passed,
        valid_references=p.verification.valid_references,
        total_references_checked=p.verification.total_references_checked,
        mermaid_valid=p.verification.mermaid_valid,
        case_count=len(p.case_studies),
        flashcard_count=len(p.flashcards),
        diagram_count=len(p.diagrams),
        quiz_count=len(p.quiz_questions),
        best_quiz_score=progress.best_quiz_score(p.slug),
    )


# --- Endpoints ---


@app.get("/api/health")
def health() -> dict:
    kw_index = _get_bm25_index()
    return {
        "status": "ok",
        "chunk_count": kw_index.n_docs,
        "neon_configured": bool(os.getenv("DATABASE_URL", "").strip()),
        "gemini_configured": bool(os.getenv("GOOGLE_API_KEY", "").strip()),
    }


@app.get("/api/overview")
def overview() -> dict:
    packs = load_study_packs(LEARNING_DIR)
    progress = load_progress(PROGRESS_PATH)
    reports = load_quality_reports(PROCESSED_DIR)
    kw_index = _get_bm25_index()

    return {
        "sources": [
            {
                "source_id": r.get("source_id"),
                "file_name": r.get("file_name"),
                "document_type": r.get("document_type"),
                "tax_year": r.get("tax_year"),
                "total_pages": r.get("total_pages", 0),
                "pages_with_text": r.get("pages_with_text", 0),
                "table_count": r.get("table_count", 0),
                "unit_count": sum((r.get("unit_counts") or {}).values()),
            }
            for r in reports
        ],
        "packs": [_summarize_pack(p, progress).model_dump() for p in packs],
        "stats": {
            "total_packs": len(packs),
            "completed_cases": len(progress.completed_cases),
            "mastered_flashcards": len(progress.mastered_flashcards),
            "review_flashcards": len(progress.review_flashcards),
            "quiz_attempts": len(progress.quiz_attempts),
            "total_chunks": kw_index.n_docs,
        },
        "neon_configured": bool(os.getenv("DATABASE_URL", "").strip()),
        "gemini_configured": bool(os.getenv("GOOGLE_API_KEY", "").strip()),
    }


@app.get("/api/packs", response_model=list[PackSummary])
def list_packs() -> list[PackSummary]:
    packs = load_study_packs(LEARNING_DIR)
    progress = load_progress(PROGRESS_PATH)
    return [_summarize_pack(p, progress) for p in packs]


@app.get("/api/packs/{slug}", response_model=StudyPack)
def get_pack(slug: str) -> StudyPack:
    return _find_pack(slug)


@app.post("/api/packs/generate", response_model=StudyPack)
def generate_pack(req: GeneratePackRequest) -> StudyPack:
    if not os.getenv("GOOGLE_API_KEY", "").strip():
        raise HTTPException(
            status_code=400,
            detail="GOOGLE_API_KEY is not configured in .env.",
        )

    queries = [q.strip() for q in req.queries if q.strip()] or [req.topic.strip()]
    retriever = HybridRetriever(_get_bm25_index())
    seen: set[str] = set()
    hits = []
    for q in queries:
        for h in retriever.retrieve(
            q,
            top_k=req.top_k,
            statutory_only=True if req.statutory_only else None,
            use_vector=False,
        ):
            if h.chunk.chunk_id not in seen:
                seen.add(h.chunk.chunk_id)
                hits.append(h)

    if not hits:
        raise HTTPException(
            status_code=404,
            detail="No matching source chunks found for that topic.",
        )

    try:
        pack = generate_study_pack(req.topic.strip(), hits)
        export_study_pack(pack, LEARNING_DIR)
        return pack
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/api/qa", response_model=GroundedAnswer)
def qa_search(req: QARequest) -> GroundedAnswer:
    kw_index = _get_bm25_index()
    vector_store = None
    if req.use_neon:
        cfg = NeonVectorConfig.from_env()
        if cfg is None:
            raise HTTPException(
                status_code=400,
                detail="DATABASE_URL is not configured for Neon PgVector.",
            )
        vector_store = NeonPgVectorStore(cfg)

    retriever = HybridRetriever(kw_index, vector_store=vector_store)
    return answer_question(
        req.query.strip(),
        retriever,
        top_k=req.top_k,
        source_ids=set(req.source_ids) if req.source_ids else None,
        statutory_only=True if req.statutory_only else None,
        use_vector=req.use_neon,
    )


@app.get("/api/progress", response_model=LearningProgress)
def get_progress() -> LearningProgress:
    return load_progress(PROGRESS_PATH)


@app.post("/api/progress/case", response_model=LearningProgress)
def complete_case(req: CaseProgressRequest) -> LearningProgress:
    progress = load_progress(PROGRESS_PATH)
    progress.mark_case_completed(req.case_key)
    save_progress(progress, PROGRESS_PATH)
    return progress


@app.post("/api/progress/flashcard", response_model=LearningProgress)
def update_flashcard(req: FlashcardProgressRequest) -> LearningProgress:
    progress = load_progress(PROGRESS_PATH)
    progress.set_flashcard_status(req.card_key, mastered=req.mastered)
    save_progress(progress, PROGRESS_PATH)
    return progress


@app.post("/api/progress/quiz")
def submit_quiz(req: QuizProgressRequest) -> dict:
    if req.score > req.total:
        raise HTTPException(status_code=400, detail="score cannot exceed total.")
    progress = load_progress(PROGRESS_PATH)
    attempt: QuizAttempt = progress.record_quiz_attempt(req.slug, req.score, req.total)
    save_progress(progress, PROGRESS_PATH)
    return {
        "attempt": attempt.model_dump(mode="json"),
        "best_score": progress.best_quiz_score(req.slug),
        "progress": progress.model_dump(mode="json"),
    }
