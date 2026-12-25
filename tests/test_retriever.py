"""Unit tests for BM25 keyword index and HybridRetriever citation boosting."""

from tax_lab.models.legal import DocumentType
from tax_lab.rag.keyword_index import KeywordBM25Index, extract_query_citations
from tax_lab.rag.models import ChunkRecord
from tax_lab.rag.retriever import HybridRetriever, retrieve_balanced_sources


def _sample_chunks() -> list[ChunkRecord]:
    return [
        ChunkRecord(
            chunk_id="ito:153:c0",
            source_id="ito-2001",
            document_type=DocumentType.ORDINANCE,
            is_statutory_law=True,
            chunk_kind="legal_unit",
            unit_type="section",
            number="153",
            title="Payments for goods, services and contracts",
            citation_path="ITO-2001 > Sec. 153",
            page_start=210,
            page_end=214,
            text="Every prescribed person making a payment for goods or services shall deduct tax.",
        ),
        ChunkRecord(
            chunk_id="itr:10:c0",
            source_id="itr-2002",
            document_type=DocumentType.RULES,
            is_statutory_law=True,
            chunk_kind="legal_unit",
            unit_type="rule",
            number="10",
            title="Statement of tax deducted",
            citation_path="ITR-2002 > Rule 10",
            page_start=40,
            page_end=41,
            text="A monthly statement shall be filed in the prescribed form.",
        ),
        ChunkRecord(
            chunk_id="wht:p5:t0:c0",
            source_id="wht-card-ty-2027",
            document_type=DocumentType.KPMG_CARD,
            tax_year="TY-2027",
            is_statutory_law=False,
            chunk_kind="table",
            unit_type="table",
            number="p5-t0",
            title="Withholding Tax Rates",
            citation_path="WHT-CARD-TY-2027 > Table p.5#0",
            page_start=5,
            page_end=5,
            text="| Section | Nature | Rate |\n| --- | --- | --- |\n| 153 | Goods | 5% |",
        ),
    ]


def test_extract_query_citations():
    res = extract_query_citations("Compare Section 153 and Rule 10 under First Schedule")
    assert "153" in res["sections"]
    assert "10" in res["rules"]
    assert "FIRST" in res["schedules"]


def test_exact_section_boost_ranks_statutory_section_first():
    kw = KeywordBM25Index(_sample_chunks())
    retriever = HybridRetriever(kw)
    hits = retriever.retrieve("Section 153 payments for goods", top_k=3)
    assert len(hits) >= 1
    assert hits[0].chunk.chunk_id == "ito:153:c0"
    assert hits[0].citation_boost > 0


def test_balanced_sources_includes_ito_itr_and_kpmg():
    kw = KeywordBM25Index(_sample_chunks())
    retriever = HybridRetriever(kw)
    hits = retrieve_balanced_sources(
        retriever,
        ["153 goods statement rate"],
        per_source_k=1,
        statutory_only=False,
    )
    source_ids = {h.chunk.source_id for h in hits}
    assert "ito-2001" in source_ids
    assert "itr-2002" in source_ids
    assert "wht-card-ty-2027" in source_ids


def test_main_body_section_outranks_schedule_section():
    chunks = [
        ChunkRecord(
            chunk_id="ito:sch12:11:c0",
            source_id="ito-2001",
            document_type=DocumentType.ORDINANCE,
            is_statutory_law=True,
            chunk_kind="legal_unit",
            unit_type="section",
            number="11",
            title="Rule in schedule",
            citation_path="ITO-2001 > Sch. TWELFTH > Pt. III > Sec. 11",
            page_start=833,
            page_end=833,
            text="11. Some schedule item about income.",
        ),
        ChunkRecord(
            chunk_id="ito:ch3:11:c0",
            source_id="ito-2001",
            document_type=DocumentType.ORDINANCE,
            is_statutory_law=True,
            chunk_kind="legal_unit",
            unit_type="section",
            number="11",
            title="Heads of income",
            citation_path="ITO-2001 > Ch. III > Pt. I > Sec. 11",
            page_start=47,
            page_end=48,
            text="11. Heads of income. All income shall be classified under five heads.",
        ),
    ]
    kw = KeywordBM25Index(chunks)
    hits = kw.search("Section 11 heads of income", top_k=2)
    assert hits[0].chunk.chunk_id == "ito:ch3:11:c0"
    assert hits[0].citation_boost > hits[1].citation_boost
