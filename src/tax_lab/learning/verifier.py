"""Verification gate checking all StudyPack citations against retrieved chunks."""

from __future__ import annotations

from tax_lab.learning.models import SourceRef, StudyPack, VerificationResult
from tax_lab.learning.visual_generator import validate_diagrams
from tax_lab.rag.models import RetrievalHit


def _collect_all_refs(pack: StudyPack) -> list[SourceRef]:
    refs: list[SourceRef] = []
    refs.extend(pack.notes.sources)
    for term in pack.notes.legal_terminology:
        refs.extend(term.sources)
    for sec in pack.notes.section_analyses:
        refs.extend(sec.sources)
    for tbl in pack.notes.comparison_tables:
        refs.extend(tbl.sources)
    for case in pack.case_studies:
        refs.extend(case.sources)
    for card in pack.flashcards:
        refs.extend(card.sources)
    for diag in pack.diagrams:
        refs.extend(diag.sources)
    for q in pack.quiz_questions:
        refs.extend(q.sources)
    return refs


def verify_study_pack(
    pack: StudyPack,
    retrieved_hits: list[RetrievalHit],
) -> VerificationResult:
    """Confirm every SourceRef in pack maps to a retrieved chunk and matching page range."""
    by_id = {h.chunk.chunk_id: h.chunk for h in retrieved_hits}
    refs = _collect_all_refs(pack)

    invalid: list[str] = []
    valid_count = 0
    for ref in refs:
        chunk = by_id.get(ref.chunk_id)
        if chunk is None:
            invalid.append(f"Unknown chunk_id: {ref.chunk_id}")
            continue
        if chunk.page_start != ref.page_start or chunk.page_end != ref.page_end:
            invalid.append(
                f"Page mismatch for {ref.chunk_id}: got {ref.page_start}-{ref.page_end}, "
                f"expected {chunk.page_start}-{chunk.page_end}"
            )
            continue
        valid_count += 1

    mermaid_ok, mermaid_errors = validate_diagrams(pack.diagrams)
    warnings: list[str] = []
    if not refs:
        warnings.append("StudyPack contains zero source citations.")
    if any(r.authority_label != "STATUTORY LAW" for r in refs):
        warnings.append(
            "StudyPack references non-statutory summaries (KPMG/WHT Card); verify rates against statutory law."
        )

    passed = len(invalid) == 0 and mermaid_ok and len(refs) > 0
    return VerificationResult(
        passed=passed,
        total_references_checked=len(refs),
        valid_references=valid_count,
        invalid_references=invalid,
        mermaid_valid=mermaid_ok,
        mermaid_errors=mermaid_errors,
        warnings=warnings,
    )
