"""CLI Q&A runner backed by HybridRetriever (BM25 + optional Neon PgVector)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from tax_lab.config import PROCESSED_DIR  # noqa: E402
from tax_lab.rag.chunker import load_chunks_jsonl  # noqa: E402
from tax_lab.rag.keyword_index import KeywordBM25Index  # noqa: E402
from tax_lab.rag.qa_engine import answer_question  # noqa: E402
from tax_lab.rag.retriever import HybridRetriever  # noqa: E402
from tax_lab.rag.vector_store import NeonPgVectorStore, NeonVectorConfig  # noqa: E402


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
        description="Ask a grounded question against Pakistan Income Tax sources."
    )
    parser.add_argument("query", help="Question to search, e.g. 'Section 153 withholding rate'")
    parser.add_argument(
        "--chunks-file",
        type=Path,
        default=PROCESSED_DIR / "rag_index" / "chunks.jsonl",
        help="Path to chunks.jsonl built by scripts/build_index.py.",
    )
    parser.add_argument("--top-k", type=int, default=6)
    parser.add_argument("--source", action="append", dest="sources", default=None)
    parser.add_argument("--tax-year", default=None)
    parser.add_argument("--statutory-only", action="store_true")
    parser.add_argument(
        "--use-neon",
        action="store_true",
        help="Combine BM25 with Neon PgVector semantic search (requires DATABASE_URL).",
    )
    args = parser.parse_args()

    if not args.chunks_file.exists():
        print(
            f"Index not found at {args.chunks_file}. Run: python scripts/build_index.py",
            file=sys.stderr,
        )
        return 1

    chunks = load_chunks_jsonl(args.chunks_file)
    kw_index = KeywordBM25Index(chunks)

    vector_store = None
    if args.use_neon:
        cfg = NeonVectorConfig.from_env()
        if cfg is None:
            print("DATABASE_URL is not set; cannot query Neon PgVector.", file=sys.stderr)
            return 2
        vector_store = NeonPgVectorStore(cfg)

    retriever = HybridRetriever(kw_index, vector_store=vector_store)
    ans = answer_question(
        args.query,
        retriever,
        top_k=args.top_k,
        source_ids=set(args.sources) if args.sources else None,
        tax_year=args.tax_year,
        statutory_only=True if args.statutory_only else None,
        use_vector=args.use_neon,
    )
    print(ans.answer_text)
    print(f"\n[verification_passed={ans.verification_passed}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
