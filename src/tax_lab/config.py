"""Configuration and path settings for Phase 1 ingestion."""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"

# OCR & scanned page detection thresholds
MIN_TEXT_CHARS_FOR_NON_SCANNED = 40
DEFAULT_OCR_DPI = 200
DEFAULT_OCR_LANG = "eng"

# Default table extraction settings
MAX_TABLES_PER_DOC_WARNING = 500
