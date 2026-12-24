"""Loaders for Phase 1 quality reports, Phase 2 RAG chunks, and Phase 3 StudyPacks."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tax_lab.learning.models import StudyPack
from tax_lab.rag.chunker import load_chunks_jsonl
from tax_lab.rag.models import ChunkRecord


def load_quality_reports(processed_dir: Path) -> list[dict[str, Any]]:
    """Load aggregate Phase 1 extraction quality report JSON."""
    report_path = processed_dir / "quality_report.json"
    if not report_path.exists():
        return []
    return json.loads(report_path.read_text(encoding="utf-8"))


def load_study_packs(learning_dir: Path) -> list[StudyPack]:
    """Load all verified Phase 3 StudyPacks sorted by topic title."""
    if not learning_dir.exists():
        return []
    packs: list[StudyPack] = []
    for pack_file in sorted(learning_dir.glob("*/study_pack.json")):
        try:
            packs.append(StudyPack.model_validate_json(pack_file.read_text(encoding="utf-8")))
        except Exception:  # noqa: BLE001
            continue
    packs.sort(key=lambda p: p.topic.lower())
    return packs


def load_rag_chunks(chunks_path: Path) -> list[ChunkRecord]:
    """Load indexed RAG chunks for BM25 keyword retrieval."""
    if not chunks_path.exists():
        return []
    return load_chunks_jsonl(chunks_path)
