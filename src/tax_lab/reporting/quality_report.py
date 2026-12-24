"""Generate per-document and aggregate extraction quality reports (JSON + Markdown)."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from tax_lab.config import MAX_TABLES_PER_DOC_WARNING
from tax_lab.models.legal import (
    DocumentSource,
    ExtractedPage,
    ExtractedTable,
    ExtractionQualityReport,
    LegalUnit,
)


def build_quality_report(
    source: DocumentSource,
    pages: list[ExtractedPage],
    units: list[LegalUnit],
    tables: list[ExtractedTable],
    orphan_text_chars: int,
    elapsed_seconds: float,
) -> ExtractionQualityReport:
    """Compute extraction quality metrics and warnings for one document."""
    total_chars = sum(p.char_count for p in pages)
    pages_with_text = sum(1 for p in pages if p.char_count > 0)
    empty_pages = len(pages) - pages_with_text
    scanned_candidates = sum(1 for p in pages if p.is_scanned_candidate)
    ocr_ok = sum(1 for p in pages if p.ocr_used)
    ocr_fail = sum(1 for p in pages if p.ocr_error is not None)

    unit_counts = dict(Counter(u.unit_type.value for u in units))
    orphan_ratio = round(orphan_text_chars / total_chars, 4) if total_chars > 0 else 0.0

    warnings: list[str] = []
    if empty_pages > 0:
        warnings.append(f"{empty_pages} page(s) yielded zero extracted text.")
    if scanned_candidates > ocr_ok:
        warnings.append(
            f"{scanned_candidates - ocr_ok} scanned-candidate page(s) were not OCR'd."
        )
    if orphan_ratio > 0.25:
        warnings.append(
            f"High orphan text ratio ({orphan_ratio:.1%}); consider refining parser headings."
        )
    if len(tables) > MAX_TABLES_PER_DOC_WARNING:
        warnings.append(
            f"High table count ({len(tables)}); verify table boundaries manually."
        )
    if not units:
        warnings.append("Zero legal units were parsed from this document.")

    sample_citations = [u.citation_path for u in units[:8]]

    return ExtractionQualityReport(
        source_id=source.source_id,
        file_name=source.file_name,
        document_type=source.document_type,
        tax_year=source.tax_year,
        total_pages=len(pages),
        pages_with_text=pages_with_text,
        empty_pages=empty_pages,
        scanned_candidate_pages=scanned_candidates,
        ocr_pages_succeeded=ocr_ok,
        ocr_pages_failed=ocr_fail,
        total_characters=total_chars,
        table_count=len(tables),
        unit_counts=unit_counts,
        orphan_text_chars=orphan_text_chars,
        orphan_text_ratio=orphan_ratio,
        sample_citations=sample_citations,
        warnings=warnings,
        elapsed_seconds=round(elapsed_seconds, 2),
    )


def render_quality_report_markdown(reports: list[ExtractionQualityReport]) -> str:
    """Render one or more quality reports into a readable Markdown summary."""
    lines = [
        "# Phase 1 Extraction Quality Report",
        "",
        f"Documents processed: **{len(reports)}**",
        "",
        "| Source ID | Type | Tax Year | Pages | Text Pages | Scanned | OCR OK | Tables | Units | Orphan % | Time (s) |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in reports:
        total_units = sum(r.unit_counts.values())
        lines.append(
            f"| `{r.source_id}` | {r.document_type.value} | {r.tax_year or '-'} "
            f"| {r.total_pages} | {r.pages_with_text} | {r.scanned_candidate_pages} "
            f"| {r.ocr_pages_succeeded} | {r.table_count} | {total_units} "
            f"| {r.orphan_text_ratio:.1%} | {r.elapsed_seconds:.2f} |"
        )

    for r in reports:
        lines.extend(
            [
                "",
                f"## `{r.source_id}` — {r.file_name}",
                f"- **Total characters extracted:** {r.total_characters:,}",
                f"- **Empty pages:** {r.empty_pages}",
                f"- **OCR failed pages:** {r.ocr_pages_failed}",
                f"- **Unit breakdown:** {r.unit_counts or 'None'}",
            ]
        )
        if r.sample_citations:
            lines.append("- **Sample citations:**")
            for c in r.sample_citations:
                lines.append(f"  - `{c}`")
        if r.warnings:
            lines.append("- **Warnings:**")
            for w in r.warnings:
                lines.append(f"  - {w}")
        else:
            lines.append("- **Warnings:** None")

    lines.append("")
    return "\n".join(lines)


def write_quality_reports(
    reports: list[ExtractionQualityReport],
    output_dir: Path,
) -> tuple[Path, Path]:
    """Write aggregate quality_report.json and quality_report.md."""
    import json

    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "quality_report.json"
    md_path = output_dir / "quality_report.md"

    json_path.write_text(
        json.dumps([r.model_dump(mode="json") for r in reports], indent=2),
        encoding="utf-8",
    )
    md_path.write_text(render_quality_report_markdown(reports), encoding="utf-8")
    return json_path, md_path
