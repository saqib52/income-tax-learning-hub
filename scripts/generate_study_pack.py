"""CLI script to generate and verify a Phase 3 StudyPack for any topic/chapter."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from tax_lab.config import DATA_DIR, PROCESSED_DIR  # noqa: E402
from tax_lab.learning.exporter import export_study_pack  # noqa: E402
from tax_lab.learning.study_pack_builder import generate_study_pack  # noqa: E402
from tax_lab.rag.chunker import load_chunks_jsonl  # noqa: E402
from tax_lab.rag.keyword_index import KeywordBM25Index  # noqa: E402
from tax_lab.rag.retriever import HybridRetriever, retrieve_balanced_sources  # noqa: E402


def _load_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    env_file = PROJECT_ROOT / ".env"
    if env_file.exists():
        load_dotenv(env_file)
    else:
        load_dotenv()


def main() -> int:
    _load_env()
    parser = argparse.ArgumentParser(
        description="Generate a verified Phase 3 StudyPack grounded in indexed PDF chunks."
    )
    parser.add_argument("topic", help="Topic or chapter, e.g. 'Heads of Income - Section 11 and Section 12'")
    parser.add_argument(
        "--query",
        action="append",
        dest="queries",
        default=None,
        help="Additional targeted retrieval query (can be repeated).",
    )
    parser.add_argument("--top-k", type=int, default=3, help="Chunks per source per query.")
    parser.add_argument(
        "--statutory-only",
        action="store_true",
        default=False,
        help="Exclude non-statutory KPMG/WHT Card chunks (default: include all 3 sources).",
    )
    parser.add_argument(
        "--chunks-file",
        type=Path,
        default=PROCESSED_DIR / "rag_index" / "chunks.jsonl",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DATA_DIR / "learning",
    )
    args = parser.parse_args()

    if not args.chunks_file.exists():
        print(f"Chunks file not found: {args.chunks_file}", file=sys.stderr)
        return 1

    chunks = load_chunks_jsonl(args.chunks_file)
    retriever = HybridRetriever(KeywordBM25Index(chunks))

    queries = args.queries or [args.topic]
    hits = retrieve_balanced_sources(
        retriever,
        queries,
        per_source_k=args.top_k,
        statutory_only=args.statutory_only,
        use_vector=False,
    )

    print(f"Retrieved {len(hits)} unique source chunk(s) for '{args.topic}'.")
    pack = generate_study_pack(args.topic, hits)
    out_dir = export_study_pack(pack, args.output_dir)

    v = pack.verification
    print(f"Exported StudyPack to: {out_dir}")
    print(
        f"Verification: passed={v.passed} | "
        f"citations={v.valid_references}/{v.total_references_checked} | "
        f"mermaid_valid={v.mermaid_valid}"
    )
    if v.invalid_references:
        print(f"Invalid refs: {v.invalid_references}")
    if v.mermaid_errors:
        print(f"Mermaid errors: {v.mermaid_errors}")
    if v.warnings:
        print(f"Warnings: {v.warnings}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
