"""Unit tests for Pydantic legal knowledge models."""

from tax_lab.models.legal import (
    DocumentSource,
    DocumentType,
    LegalUnit,
    LegalUnitType,
)


def test_document_source_valid():
    src = DocumentSource(
        source_id="ito-2001",
        title="Income Tax Ordinance, 2001",
        document_type=DocumentType.ORDINANCE,
        file_name="ito.pdf",
        file_path="/tmp/ito.pdf",
        file_hash_sha256="abc123",
        file_size_bytes=1024,
        total_pages=100,
        tax_year="TY-2026",
        is_statutory_law=True,
    )
    assert src.is_statutory_law is True
    assert src.document_type == DocumentType.ORDINANCE


def test_legal_unit_citation_preserved():
    unit = LegalUnit(
        unit_id="ito-2001:sec:153:1",
        source_id="ito-2001",
        document_type=DocumentType.ORDINANCE,
        tax_year="TY-2026",
        is_statutory_law=True,
        unit_type=LegalUnitType.SECTION,
        number="153",
        title="Payments for goods, services and contracts",
        text="(1) Every prescribed person making a payment...",
        citation_path="ITO-2001 > Ch. X > Pt. V > Div. III > Sec. 153",
        page_start=210,
        page_end=215,
    )
    assert unit.page_start == 210
    assert unit.page_end == 215
    assert "Sec. 153" in unit.citation_path
