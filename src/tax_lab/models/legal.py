"""Pydantic v2 models representing Pakistan Income Tax legal knowledge."""

from __future__ import annotations

from datetime import date, datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    """Supported source document categories."""

    ORDINANCE = "ordinance"
    RULES = "rules"
    KPMG_CARD = "kpmg_card"
    FINANCE_ACT = "finance_act"
    OTHER = "other"


class LegalUnitType(str, Enum):
    """Hierarchical legal unit types."""

    PREAMBLE = "preamble"
    CHAPTER = "chapter"
    PART = "part"
    DIVISION = "division"
    SECTION = "section"
    RULE = "rule"
    SUBSECTION = "subsection"
    CLAUSE = "clause"
    PROVISO = "proviso"
    EXPLANATION = "explanation"
    SCHEDULE = "schedule"
    KPMG_SECTION = "kpmg_section"
    PAGE_BLOCK = "page_block"


class DocumentSource(BaseModel):
    """Provenance and version metadata for a source PDF."""

    source_id: str = Field(..., description="Stable identifier, e.g., 'ito-2001'.")
    title: str = Field(..., description="Human-readable document title.")
    document_type: DocumentType
    file_name: str
    file_path: str
    file_hash_sha256: str
    file_size_bytes: int
    total_pages: int = Field(..., ge=0)
    tax_year: Optional[str] = Field(
        default=None, description="Tax year if known, e.g., 'TY-2027' or '2026'."
    )
    effective_date: Optional[date] = Field(
        default=None, description="Effective date of this version if known."
    )
    version: Optional[str] = Field(
        default=None, description="Version label or amendment reference."
    )
    is_statutory_law: bool = Field(
        default=False,
        description="True for Ordinance/Rules/Finance Acts; False for KPMG/summaries.",
    )
    ingested_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class ExtractedPage(BaseModel):
    """Raw extracted text for a single PDF page with OCR tracking."""

    source_id: str
    page_number: int = Field(..., ge=1, description="1-indexed PDF page number.")
    text: str
    char_count: int = Field(..., ge=0)
    image_count: int = Field(default=0, ge=0)
    is_scanned_candidate: bool = False
    ocr_used: bool = False
    ocr_error: Optional[str] = None
    warnings: list[str] = Field(default_factory=list)


class ExtractedTable(BaseModel):
    """Structured table extracted from a PDF page."""

    table_id: str
    source_id: str
    document_type: DocumentType
    tax_year: Optional[str] = None
    page_number: int = Field(..., ge=1, description="1-indexed PDF page number.")
    table_index_on_page: int = Field(..., ge=0)
    headers: list[str] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)
    row_count: int = Field(default=0, ge=0)
    col_count: int = Field(default=0, ge=0)
    caption_or_context: Optional[str] = None
    markdown: str = ""


class LegalUnit(BaseModel):
    """A single structured node in the legal hierarchy."""

    unit_id: str
    source_id: str
    document_type: DocumentType
    tax_year: Optional[str] = None
    is_statutory_law: bool = False
    unit_type: LegalUnitType
    number: Optional[str] = Field(
        default=None, description="e.g., 'III', '153', '(1)', '(a)', 'FIRST'."
    )
    title: Optional[str] = None
    text: str = ""
    parent_id: Optional[str] = None
    citation_path: str = Field(
        ...,
        description="Full traceable citation, e.g., 'ITO-2001 > Ch. III > Sec. 153'.",
    )
    page_start: int = Field(..., ge=1)
    page_end: int = Field(..., ge=1)
    ocr_used: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)


class ExtractionQualityReport(BaseModel):
    """Quality and completeness metrics for one ingested document."""

    source_id: str
    file_name: str
    document_type: DocumentType
    tax_year: Optional[str] = None
    total_pages: int = Field(..., ge=0)
    pages_with_text: int = Field(..., ge=0)
    empty_pages: int = Field(..., ge=0)
    scanned_candidate_pages: int = Field(..., ge=0)
    ocr_pages_succeeded: int = Field(..., ge=0)
    ocr_pages_failed: int = Field(..., ge=0)
    total_characters: int = Field(..., ge=0)
    table_count: int = Field(..., ge=0)
    unit_counts: dict[str, int] = Field(default_factory=dict)
    orphan_text_chars: int = Field(default=0, ge=0)
    orphan_text_ratio: float = Field(default=0.0, ge=0.0, le=1.0)
    sample_citations: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    elapsed_seconds: float = Field(default=0.0, ge=0.0)


class ProcessedDocument(BaseModel):
    """Complete Phase 1 output bundle for a single PDF."""

    source: DocumentSource
    pages: list[ExtractedPage] = Field(default_factory=list)
    units: list[LegalUnit] = Field(default_factory=list)
    tables: list[ExtractedTable] = Field(default_factory=list)
    quality_report: ExtractionQualityReport
