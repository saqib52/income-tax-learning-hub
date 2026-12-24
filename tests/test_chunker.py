"""Unit tests for Phase 2 legal-aware chunker."""

from tax_lab.models.legal import DocumentType, LegalUnit, LegalUnitType
from tax_lab.rag.chunker import chunk_legal_unit, split_text_with_overlap


def test_split_text_with_overlap_preserves_content():
    text = ("Paragraph line one.\n" * 40).strip()
    parts = split_text_with_overlap(text, max_chars=250, overlap_chars=40)
    assert len(parts) > 1
    assert all(len(p) <= 250 for p in parts)


def test_chunk_legal_unit_preserves_citation_and_pages():
    unit = LegalUnit(
        unit_id="ito-2001:sec:153:1",
        source_id="ito-2001",
        document_type=DocumentType.ORDINANCE,
        tax_year=None,
        is_statutory_law=True,
        unit_type=LegalUnitType.SECTION,
        number="153",
        title="Payments for goods, services and contracts",
        text="(1) Every prescribed person shall deduct tax at the rate specified.\n" * 3,
        citation_path="ITO-2001 > Ch. X > Sec. 153",
        page_start=210,
        page_end=214,
    )
    chunks = chunk_legal_unit(unit, max_chars=1800, overlap_chars=200)
    assert len(chunks) == 1
    assert chunks[0].citation_path == "ITO-2001 > Ch. X > Sec. 153"
    assert chunks[0].page_start == 210
    assert chunks[0].page_end == 214
    assert chunks[0].is_statutory_law is True
    assert chunks[0].authority_label == "STATUTORY LAW"
