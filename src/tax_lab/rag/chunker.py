"""Legal-aware chunker converting Phase 1 JSONL outputs into RAG ChunkRecords."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from tax_lab.models.legal import DocumentSource, ExtractedTable, LegalUnit
from tax_lab.rag.models import ChunkRecord

DEFAULT_MAX_CHUNK_CHARS = 1800
DEFAULT_OVERLAP_CHARS = 250


def split_text_with_overlap(
    text: str,
    max_chars: int = DEFAULT_MAX_CHUNK_CHARS,
    overlap_chars: int = DEFAULT_OVERLAP_CHARS,
) -> list[str]:
    """Split long legal text on paragraph/line boundaries with overlap."""
    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    n = len(cleaned)
    while start < n:
        end = min(start + max_chars, n)
        if end < n:
            # Prefer breaking at a newline or sentence boundary
            break_pos = cleaned.rfind("\n", start + max_chars // 2, end)
            if break_pos == -1:
                break_pos = cleaned.rfind(". ", start + max_chars // 2, end)
                if break_pos != -1:
                    break_pos += 1
            if break_pos != -1 and break_pos > start:
                end = break_pos
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= n:
            break
        start = max(end - overlap_chars, start + 1)
    return chunks


def chunk_legal_unit(
    unit: LegalUnit,
    *,
    max_chars: int = DEFAULT_MAX_CHUNK_CHARS,
    overlap_chars: int = DEFAULT_OVERLAP_CHARS,
) -> list[ChunkRecord]:
    """Convert one LegalUnit into one or more citation-preserving ChunkRecords."""
    parts = split_text_with_overlap(
        unit.text, max_chars=max_chars, overlap_chars=overlap_chars
    )
    if not parts:
        return []

    header_parts = [f"[{unit.citation_path}]"]
    if unit.title:
        header_parts.append(unit.title)
    header_line = " — ".join(header_parts)

    total = len(parts)
    records: list[ChunkRecord] = []
    for idx, body in enumerate(parts):
        chunk_text = f"{header_line}\n{body}" if idx == 0 else f"{header_line} (cont. {idx + 1}/{total})\n{body}"
        records.append(
            ChunkRecord(
                chunk_id=f"{unit.unit_id}:c{idx}",
                source_id=unit.source_id,
                document_type=unit.document_type,
                tax_year=unit.tax_year,
                is_statutory_law=unit.is_statutory_law,
                chunk_kind="legal_unit",
                unit_type=unit.unit_type.value,
                number=unit.number,
                title=unit.title,
                citation_path=unit.citation_path,
                page_start=unit.page_start,
                page_end=unit.page_end,
                text=chunk_text,
                chunk_index=idx,
                total_chunks=total,
                ocr_used=unit.ocr_used,
                metadata=dict(unit.metadata),
            )
        )
    return records


def chunk_table(table: ExtractedTable, source: DocumentSource) -> ChunkRecord | None:
    """Convert one ExtractedTable into a searchable Markdown ChunkRecord."""
    md = table.markdown.strip()
    if not md:
        return None
    citation = f"{source.source_id.upper()} > Table p.{table.page_number}#{table.table_index_on_page}"
    return ChunkRecord(
        chunk_id=f"{table.table_id}:c0",
        source_id=source.source_id,
        document_type=source.document_type,
        tax_year=source.tax_year,
        is_statutory_law=source.is_statutory_law,
        chunk_kind="table",
        unit_type="table",
        number=f"p{table.page_number}-t{table.table_index_on_page}",
        title=table.caption_or_context or f"Table on page {table.page_number}",
        citation_path=citation,
        page_start=table.page_number,
        page_end=table.page_number,
        text=f"[{citation}]\n{md}",
        chunk_index=0,
        total_chunks=1,
        ocr_used=False,
        metadata={
            "row_count": table.row_count,
            "col_count": table.col_count,
            "headers": table.headers,
        },
    )


def build_chunks_from_processed_dir(
    processed_dir: Path,
    *,
    source_ids: Iterable[str] | None = None,
    max_chars: int = DEFAULT_MAX_CHUNK_CHARS,
    overlap_chars: int = DEFAULT_OVERLAP_CHARS,
) -> list[ChunkRecord]:
    """Load all processed documents in processed_dir and emit ChunkRecords."""
    allowed = set(source_ids) if source_ids else None
    all_chunks: list[ChunkRecord] = []

    for doc_dir in sorted(processed_dir.iterdir()):
        if not doc_dir.is_dir():
            continue
        source_file = doc_dir / "source.json"
        if not source_file.exists():
            continue
        source = DocumentSource.model_validate_json(
            source_file.read_text(encoding="utf-8")
        )
        if allowed and source.source_id not in allowed:
            continue

        units_file = doc_dir / "units.jsonl"
        if units_file.exists():
            with units_file.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    unit = LegalUnit.model_validate_json(line)
                    all_chunks.extend(
                        chunk_legal_unit(
                            unit, max_chars=max_chars, overlap_chars=overlap_chars
                        )
                    )

        tables_file = doc_dir / "tables.jsonl"
        if tables_file.exists():
            with tables_file.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    table = ExtractedTable.model_validate_json(line)
                    rec = chunk_table(table, source)
                    if rec is not None:
                        all_chunks.append(rec)

    return all_chunks


def save_chunks_jsonl(chunks: list[ChunkRecord], output_path: Path) -> None:
    """Persist ChunkRecords to JSONL."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        for c in chunks:
            f.write(c.model_dump_json() + "\n")


def load_chunks_jsonl(input_path: Path) -> list[ChunkRecord]:
    """Load ChunkRecords from JSONL."""
    chunks: list[ChunkRecord] = []
    with input_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                chunks.append(ChunkRecord.model_validate_json(line))
    return chunks
