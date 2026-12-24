"""Citation-verified Q&A engine strictly grounded in retrieved source chunks."""

from __future__ import annotations

from typing import Optional

from tax_lab.models.legal import DocumentType
from tax_lab.rag.models import Citation, GroundedAnswer, RetrievalHit
from tax_lab.rag.retriever import HybridRetriever


def _make_excerpt(text: str, max_chars: int = 280) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[: max_chars - 3].rstrip() + "..."


def _hit_to_citation(hit: RetrievalHit) -> Citation:
    c = hit.chunk
    return Citation(
        chunk_id=c.chunk_id,
        source_id=c.source_id,
        document_type=c.document_type,
        authority_label=c.authority_label,
        tax_year=c.tax_year,
        citation_path=c.citation_path,
        page_start=c.page_start,
        page_end=c.page_end,
        excerpt=_make_excerpt(c.text),
    )


def verify_citations_against_hits(
    citations: list[Citation], hits: list[RetrievalHit]
) -> bool:
    """Verification gate: confirm every citation maps to a retrieved chunk and page range."""
    by_id = {h.chunk.chunk_id: h.chunk for h in hits}
    for cit in citations:
        src = by_id.get(cit.chunk_id)
        if src is None:
            return False
        if src.citation_path != cit.citation_path:
            return False
        if src.page_start != cit.page_start or src.page_end != cit.page_end:
            return False
    return True


def answer_question(
    query: str,
    retriever: HybridRetriever,
    *,
    top_k: int = 6,
    min_score: float = 0.01,
    source_ids: Optional[set[str]] = None,
    document_types: Optional[set[DocumentType]] = None,
    tax_year: Optional[str] = None,
    statutory_only: Optional[bool] = None,
    use_vector: bool = True,
) -> GroundedAnswer:
    """Answer a question using ONLY retrieved chunks with strict citation separation."""
    hits = retriever.retrieve(
        query,
        top_k=top_k,
        source_ids=source_ids,
        document_types=document_types,
        tax_year=tax_year,
        statutory_only=statutory_only,
        use_vector=use_vector,
    )
    strong_hits = [h for h in hits if h.score >= min_score]

    if not strong_hits:
        return GroundedAnswer(
            query=query,
            answered=False,
            answer_text=(
                "Insufficient source evidence found in the indexed documents to answer "
                "this question accurately. No legal provision or tax rate has been invented."
            ),
            warnings=["No retrieved chunk met the minimum relevance threshold."],
            verification_passed=True,
            mode="extractive",
        )

    statutory_cits: list[Citation] = []
    non_statutory_cits: list[Citation] = []
    warnings: list[str] = []

    seen_tax_years: set[str] = set()
    missing_tax_year_sources: set[str] = set()

    for hit in strong_hits:
        cit = _hit_to_citation(hit)
        if hit.chunk.is_statutory_law:
            statutory_cits.append(cit)
        else:
            non_statutory_cits.append(cit)

        if hit.chunk.tax_year:
            seen_tax_years.add(hit.chunk.tax_year)
        else:
            missing_tax_year_sources.add(hit.chunk.source_id)

    if len(seen_tax_years) > 1:
        warnings.append(
            f"Multiple tax years present in retrieved sources: {sorted(seen_tax_years)}. "
            "Verify applicability before relying on rates."
        )
    if missing_tax_year_sources:
        warnings.append(
            f"Tax year metadata is not set on: {sorted(missing_tax_year_sources)}."
        )
    if statutory_cits and non_statutory_cits:
        warnings.append(
            "Results include both statutory law and non-statutory KPMG/WHT card summaries. "
            "Always verify summary rates against the Ordinance/Rules."
        )

    # Build strictly grounded extractive response
    sections: list[str] = [f"### Grounded Sources for: {query}"]
    if statutory_cits:
        sections.append("\n**Statutory Law (Ordinance / Rules / Finance Acts):**")
        for cit in statutory_cits:
            pg = (
                f"p. {cit.page_start}"
                if cit.page_start == cit.page_end
                else f"pp. {cit.page_start}-{cit.page_end}"
            )
            ty = f", {cit.tax_year}" if cit.tax_year else ""
            sections.append(f"- `[STATUTORY LAW]` **{cit.citation_path}** ({pg}{ty}): {cit.excerpt}")

    if non_statutory_cits:
        sections.append("\n**Non-Statutory Reference Summaries (WHT / KPMG Card):**")
        for cit in non_statutory_cits:
            pg = (
                f"p. {cit.page_start}"
                if cit.page_start == cit.page_end
                else f"pp. {cit.page_start}-{cit.page_end}"
            )
            ty = f", {cit.tax_year}" if cit.tax_year else ""
            sections.append(
                f"- `[NON-STATUTORY SUMMARY]` **{cit.citation_path}** ({pg}{ty}): {cit.excerpt}"
            )

    if warnings:
        sections.append("\n**Verification Notes:**")
        for w in warnings:
            sections.append(f"- {w}")

    all_cits = statutory_cits + non_statutory_cits
    verified = verify_citations_against_hits(all_cits, strong_hits)

    return GroundedAnswer(
        query=query,
        answered=True,
        answer_text="\n".join(sections),
        statutory_citations=statutory_cits,
        non_statutory_citations=non_statutory_cits,
        warnings=warnings,
        verification_passed=verified,
        mode="extractive",
    )
