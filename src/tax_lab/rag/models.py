"""Pydantic v2 schemas for Phase 2 RAG chunks, retrieval hits, and grounded answers."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field

from tax_lab.models.legal import DocumentType


class ChunkRecord(BaseModel):
    """A single indexable chunk derived from a LegalUnit or ExtractedTable."""

    chunk_id: str
    source_id: str
    document_type: DocumentType
    tax_year: Optional[str] = None
    is_statutory_law: bool = False
    chunk_kind: str = Field(
        ..., description="'legal_unit' or 'table'."
    )
    unit_type: str = Field(
        ..., description="e.g., 'section', 'rule', 'chapter', 'schedule', 'kpmg_section', 'table'."
    )
    number: Optional[str] = None
    title: Optional[str] = None
    citation_path: str
    page_start: int = Field(..., ge=1)
    page_end: int = Field(..., ge=1)
    text: str
    chunk_index: int = Field(default=0, ge=0)
    total_chunks: int = Field(default=1, ge=1)
    ocr_used: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def authority_label(self) -> str:
        return "STATUTORY LAW" if self.is_statutory_law else "NON-STATUTORY SUMMARY"


class RetrievalHit(BaseModel):
    """A single ranked chunk returned by keyword, vector, or hybrid search."""

    chunk: ChunkRecord
    score: float
    keyword_rank: Optional[int] = None
    vector_rank: Optional[int] = None
    citation_boost: float = 0.0
    match_reason: str = ""


class Citation(BaseModel):
    """Verified citation attached to a grounded answer."""

    chunk_id: str
    source_id: str
    document_type: DocumentType
    authority_label: str
    tax_year: Optional[str] = None
    citation_path: str
    page_start: int
    page_end: int
    excerpt: str


class GroundedAnswer(BaseModel):
    """Strict, source-verified Q&A response."""

    query: str
    answered: bool
    answer_text: str
    statutory_citations: list[Citation] = Field(default_factory=list)
    non_statutory_citations: list[Citation] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    verification_passed: bool = False
    mode: str = Field(
        default="extractive",
        description="'extractive' (no LLM key) or 'llm_grounded'.",
    )
