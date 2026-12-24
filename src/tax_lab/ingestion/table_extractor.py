"""Structured table extraction using pdfplumber with exact page preservation."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pdfplumber

from tax_lab.models.legal import DocumentSource, ExtractedTable


def _clean_cell(value: object) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def _rows_to_markdown(headers: list[str], rows: list[list[str]]) -> str:
    if not headers and not rows:
        return ""
    col_count = max(len(headers), max((len(r) for r in rows), default=0))
    if col_count == 0:
        return ""

    norm_headers = headers + [""] * (col_count - len(headers))
    if not any(norm_headers) and rows:
        norm_headers = [f"Col {i + 1}" for i in range(col_count)]

    lines = [
        "| " + " | ".join(h.replace("|", "\\|") for h in norm_headers) + " |",
        "| " + " | ".join("---" for _ in range(col_count)) + " |",
    ]
    for row in rows:
        padded = row + [""] * (col_count - len(row))
        lines.append("| " + " | ".join(c.replace("|", "\\|") for c in padded) + " |")
    return "\n".join(lines)


def extract_tables_from_pdf(
    file_path: Path,
    source: DocumentSource,
    *,
    max_pages: Optional[int] = None,
) -> list[ExtractedTable]:
    """Extract structured tables from a PDF preserving 1-indexed page numbers."""
    extracted: list[ExtractedTable] = []

    with pdfplumber.open(file_path) as pdf:
        limit = min(len(pdf.pages), max_pages) if max_pages is not None else len(pdf.pages)
        for idx in range(limit):
            page = pdf.pages[idx]
            page_num = idx + 1
            raw_tables = page.extract_tables() or []

            for t_idx, raw_table in enumerate(raw_tables):
                cleaned_rows = [
                    [_clean_cell(cell) for cell in row]
                    for row in raw_table
                    if row and any(_clean_cell(cell) for cell in row)
                ]
                if len(cleaned_rows) < 2:
                    continue

                headers = cleaned_rows[0]
                data_rows = cleaned_rows[1:]
                col_count = max(len(headers), max((len(r) for r in data_rows), default=0))

                table_id = f"{source.source_id}:p{page_num}:t{t_idx}"
                extracted.append(
                    ExtractedTable(
                        table_id=table_id,
                        source_id=source.source_id,
                        document_type=source.document_type,
                        tax_year=source.tax_year,
                        page_number=page_num,
                        table_index_on_page=t_idx,
                        headers=headers,
                        rows=data_rows,
                        row_count=len(data_rows),
                        col_count=col_count,
                        markdown=_rows_to_markdown(headers, data_rows),
                    )
                )
    return extracted
