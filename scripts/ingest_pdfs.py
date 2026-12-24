"""CLI runner for Phase 1 PDF ingestion and extraction quality reporting."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from tax_lab.config import PROCESSED_DIR, RAW_DIR  # noqa: E402
from tax_lab.ingestion.pipeline import process_pdf  # noqa: E402
from tax_lab.reporting.quality_report import write_quality_reports  # noqa: E402


def discover_pdfs(input_dir: Path) -> list[Path]:
    """Find PDF files in input_dir (and PROJECT_ROOT if input_dir is RAW_DIR and empty)."""
    pdfs = sorted(input_dir.glob("*.pdf"))
    if not pdfs and input_dir == RAW_DIR:
        pdfs = sorted(PROJECT_ROOT.glob("*.pdf"))
    return pdfs


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Phase 1 document ingestion on Pakistan Income Tax PDFs."
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=RAW_DIR,
        help="Directory containing source PDFs (falls back to project root if data/raw is empty).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=PROCESSED_DIR,
        help="Directory where extracted JSON/JSONL and quality reports are written.",
    )
    parser.add_argument(
        "--enable-ocr",
        action="store_true",
        help="Enable Tesseract OCR fallback for scanned pages.",
    )
    parser.add_argument(
        "--skip-tables",
        action="store_true",
        help="Skip pdfplumber table extraction.",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=None,
        help="Optional page limit per PDF (useful for quick smoke tests).",
    )
    args = parser.parse_args()

    pdfs = discover_pdfs(args.input_dir)
    if not pdfs:
        print(f"No PDF files found in {args.input_dir} or {PROJECT_ROOT}.", file=sys.stderr)
        return 1

    print(f"Found {len(pdfs)} PDF(s):")
    for p in pdfs:
        print(f"  - {p.name}")

    reports = []
    for pdf_path in pdfs:
        print(f"\nProcessing: {pdf_path.name} ...")
        doc = process_pdf(
            pdf_path,
            args.output_dir,
            enable_ocr=args.enable_ocr,
            extract_tables=not args.skip_tables,
            max_pages=args.max_pages,
        )
        r = doc.quality_report
        reports.append(r)
        print(
            f"  Done in {r.elapsed_seconds:.2f}s | "
            f"pages={r.total_pages} (text={r.pages_with_text}, scanned={r.scanned_candidate_pages}) | "
            f"tables={r.table_count} | units={sum(r.unit_counts.values())} | "
            f"orphan={r.orphan_text_ratio:.1%}"
        )

    json_path, md_path = write_quality_reports(reports, args.output_dir)
    print(f"\nQuality reports written to:\n  - {json_path}\n  - {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
