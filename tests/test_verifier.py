"""Unit tests for Phase 3 StudyPack citation verification gate."""

from tax_lab.learning.models import (
    ChapterNotes,
    MermaidDiagram,
    SourceRef,
    StudyPack,
    VerificationResult,
)
from tax_lab.learning.verifier import verify_study_pack
from tax_lab.models.legal import DocumentType
from tax_lab.rag.models import ChunkRecord, RetrievalHit


def _make_hit() -> RetrievalHit:
    return RetrievalHit(
        chunk=ChunkRecord(
            chunk_id="ito:11:c0",
            source_id="ito-2001",
            document_type=DocumentType.ORDINANCE,
            is_statutory_law=True,
            chunk_kind="legal_unit",
            unit_type="section",
            number="11",
            title="Heads of income",
            citation_path="ITO-2001 > Ch. III > Sec. 11",
            page_start=47,
            page_end=48,
            text="All income shall be classified under five heads.",
        ),
        score=5.0,
    )


def test_verifier_passes_valid_pack():
    hit = _make_hit()
    ref = SourceRef(
        chunk_id="ito:11:c0",
        citation_path="ITO-2001 > Ch. III > Sec. 11",
        page_start=47,
        page_end=48,
        authority_label="STATUTORY LAW",
    )
    pack = StudyPack(
        slug="heads",
        topic="Heads of Income",
        notes=ChapterNotes(
            topic_title="Heads of Income",
            detailed_notes="Notes",
            simple_english_overview="Overview",
            urdu_overview="اردو خلاصہ",
            sources=[ref],
        ),
        diagrams=[
            MermaidDiagram(
                diagram_id="d1",
                title="Heads",
                diagram_type="flowchart",
                mermaid_code='flowchart TD\n  A["Income"] --> B["Salary (Sec. 12)"]',
                sources=[ref],
            )
        ],
        verification=VerificationResult(
            passed=False, total_references_checked=0, valid_references=0
        ),
    )
    result = verify_study_pack(pack, [hit])
    assert result.passed is True
    assert result.valid_references == 2
    assert result.invalid_references == []


def test_verifier_flags_unknown_chunk():
    hit = _make_hit()
    bad_ref = SourceRef(
        chunk_id="ito:999:c0",
        citation_path="ITO-2001 > Sec. 999",
        page_start=1,
        page_end=1,
        authority_label="STATUTORY LAW",
    )
    pack = StudyPack(
        slug="bad",
        topic="Bad",
        notes=ChapterNotes(
            topic_title="Bad",
            detailed_notes="Notes",
            simple_english_overview="Overview",
            urdu_overview="اردو",
            sources=[bad_ref],
        ),
        verification=VerificationResult(
            passed=False, total_references_checked=0, valid_references=0
        ),
    )
    result = verify_study_pack(pack, [hit])
    assert result.passed is False
    assert len(result.invalid_references) == 1
