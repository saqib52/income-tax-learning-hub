"""Unit tests for legal structure parser."""

from tax_lab.models.legal import (
    DocumentSource,
    DocumentType,
    ExtractedPage,
    LegalUnitType,
)
from tax_lab.parser.legal_parser import parse_document_structure


def _make_source(doc_type: DocumentType, source_id: str, statutory: bool) -> DocumentSource:
    return DocumentSource(
        source_id=source_id,
        title="Test Doc",
        document_type=doc_type,
        file_name="test.pdf",
        file_path="/tmp/test.pdf",
        file_hash_sha256="0" * 64,
        file_size_bytes=100,
        total_pages=2,
        tax_year="TY-2027",
        is_statutory_law=statutory,
    )


def test_parse_ordinance_hierarchy():
    source = _make_source(DocumentType.ORDINANCE, "ito-2001", True)
    pages = [
        ExtractedPage(
            source_id="ito-2001",
            page_number=1,
            text=(
                "CHAPTER III - TAX ON TAXABLE INCOME\n"
                "PART I - COMPUTATION OF TAXABLE INCOME\n"
                "Division I - Heads of Income\n"
                "11. Heads of income.-\n"
                "(1) For the purposes of the imposition of tax, all income shall be classified.\n"
                "(2) The income of a person shall be computed.\n"
            ),
            char_count=240,
        ),
        ExtractedPage(
            source_id="ito-2001",
            page_number=2,
            text=(
                "FIRST SCHEDULE\n"
                "PART I\n"
                "Division I - Rates of Tax for Individuals\n"
            ),
            char_count=60,
        ),
    ]

    units, orphan_chars = parse_document_structure(source, pages)
    assert orphan_chars == 0
    types = [u.unit_type for u in units]
    assert LegalUnitType.CHAPTER in types
    assert LegalUnitType.PART in types
    assert LegalUnitType.DIVISION in types
    assert LegalUnitType.SECTION in types
    assert LegalUnitType.SCHEDULE in types

    sec11 = next(u for u in units if u.unit_type == LegalUnitType.SECTION)
    assert sec11.number == "11"
    assert sec11.citation_path == "ITO-2001 > Ch. III > Pt. I > Div. I > Sec. 11"
    assert sec11.metadata.get("subsection_numbers") == ["1", "2"]


def test_parse_kpmg_card_not_statutory():
    source = _make_source(DocumentType.KPMG_CARD, "wht-card-ty-2027", False)
    pages = [
        ExtractedPage(
            source_id="wht-card-ty-2027",
            page_number=1,
            text=(
                "WITHHOLDING TAX CARD\n"
                "Section 153 - Payments for goods and services\n"
                "Rate for companies: 5%\n"
            ),
            char_count=90,
        )
    ]

    units, _ = parse_document_structure(source, pages)
    assert len(units) >= 1
    assert all(not u.is_statutory_law for u in units)
    assert all(u.unit_type == LegalUnitType.KPMG_SECTION for u in units)
