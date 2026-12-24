"""Unit tests for Phase 2 grounded Q&A engine and citation verification gate."""

from tax_lab.models.legal import DocumentType
from tax_lab.rag.keyword_index import KeywordBM25Index
from tax_lab.rag.models import ChunkRecord
from tax_lab.rag.qa_engine import answer_question
from tax_lab.rag.retriever import HybridRetriever


def test_answer_separates_statutory_and_non_statutory():
    chunks = [
        ChunkRecord(
            chunk_id="ito:153:c0",
            source_id="ito-2001",
            document_type=DocumentType.ORDINANCE,
            is_statutory_law=True,
            chunk_kind="legal_unit",
            unit_type="section",
            number="153",
            title="Payments for goods",
            citation_path="ITO-2001 > Sec. 153",
            page_start=210,
            page_end=212,
            text="Every prescribed person making payment for goods shall deduct tax.",
        ),
        ChunkRecord(
            chunk_id="wht:153:c0",
            source_id="wht-card-ty-2027",
            document_type=DocumentType.KPMG_CARD,
            tax_year="TY-2027",
            is_statutory_law=False,
            chunk_kind="table",
            unit_type="table",
            citation_path="WHT-CARD-TY-2027 > Table p.5#0",
            page_start=5,
            page_end=5,
            text="| 153 | Goods | 5% |",
        ),
    ]
    retriever = HybridRetriever(KeywordBM25Index(chunks))
    ans = answer_question("Section 153 goods", retriever)
    assert ans.answered is True
    assert ans.verification_passed is True
    assert len(ans.statutory_citations) == 1
    assert len(ans.non_statutory_citations) == 1
    assert "[STATUTORY LAW]" in ans.answer_text
    assert "[NON-STATUTORY SUMMARY]" in ans.answer_text


def test_insufficient_evidence_does_not_invent_answer():
    retriever = HybridRetriever(KeywordBM25Index([]))
    ans = answer_question("What is the tax rate on Mars colonies?", retriever)
    assert ans.answered is False
    assert ans.verification_passed is True
    assert "Insufficient source evidence" in ans.answer_text
