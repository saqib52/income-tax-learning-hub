"""End-to-end Phase 1 ingestion pipeline."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Optional

from tax_lab.ingestion.pdf_reader import build_document_source, extract_pages_from_pdf
from tax_lab.ingestion.table_extractor import extract_tables_from_pdf
from tax_lab.models.legal import ProcessedDocument
from tax_lab.parser.legal_parser import parse_document_structure
from tax_lab.reporting.quality_report import build_quality_report


def process_pdf(
    pdf_path: Path,
    output_dir: Path,
    *,
    enable_ocr: bool = False,
    extract_tables: bool = True,
    max_pages: Optional[int] = None,
) -> ProcessedDocument:
    """Ingest a single PDF, persist structured outputs, and return ProcessedDocument."""
    t0 = time.perf_counter()

    source = build_document_source(pdf_path)
    pages = extract_pages_from_pdf(
        pdf_path,
        source.source_id,
        enable_ocr=enable_ocr,
        max_pages=max_pages,
    )
    tables = (
        extract_tables_from_pdf(pdf_path, source, max_pages=max_pages)
        if extract_tables
        else []
    )
    units, orphan_chars = parse_document_structure(source, pages)
    elapsed = time.perf_counter() - t0

    report = build_quality_report(
        source=source,
        pages=pages,
        units=units,
        tables=tables,
        orphan_text_chars=orphan_chars,
        elapsed_seconds=elapsed,
    )

    doc = ProcessedDocument(
        source=source,
        pages=pages,
        units=units,
        tables=tables,
        quality_report=report,
    )

    doc_out_dir = output_dir / source.source_id
    doc_out_dir.mkdir(parents=True, exist_ok=True)

    (doc_out_dir / "source.json").write_text(
        source.model_dump_json(indent=2), encoding="utf-8"
    )
    with (doc_out_dir / "units.jsonl").open("w", encoding="utf-8") as f:
        for unit in units:
            f.write(unit.model_dump_json() + "\n")
    with (doc_out_dir / "tables.jsonl").open("w", encoding="utf-8") as f:
        for table in tables:
            f.write(table.model_dump_json() + "\n")
    (doc_out_dir / "quality_report.json").write_text(
        json.dumps(report.model_dump(mode="json"), indent=2), encoding="utf-8"
    )

    return doc
