"""Build Phase 2 RAG chunks and optionally upsert embeddings into Neon PgVector."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from tax_lab.config import PROCESSED_DIR  # noqa: E402
from tax_lab.rag.chunker import (  # noqa: E402
    build_chunks_from_processed_dir,
    save_chunks_jsonl,
)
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
        description="Build legal-aware chunks from Phase 1 outputs and optionally push to Neon PgVector."
    )
    parser.add_argument(
        "--processed-dir",
        type=Path,
        default=PROCESSED_DIR,
        help="Directory containing Phase 1 processed document folders.",
    )
    parser.add_argument(
        "--index-dir",
        type=Path,
        default=PROCESSED_DIR / "rag_index",
        help="Directory to write chunks.jsonl for BM25 keyword search.",
    )
    parser.add_argument(
        "--push-neon",
        action="store_true",
        help="Embed and upsert chunks into Neon PgVector (requires DATABASE_URL).",
    )
    parser.add_argument(
        "--neon-offset",
        type=int,
        default=0,
        help="Skip the first N chunks when pushing to Neon (useful for resuming).",
    )
    parser.add_argument(
        "--neon-limit",
        type=int,
        default=None,
        help="Optional max number of chunks to push to Neon (useful for smoke tests).",
    )
    parser.add_argument(
        "--neon-batch-size",
        type=int,
        default=50,
        help="Batch size per Neon upsert (default: 50 to respect Gemini Free Tier limits).",
    )
    parser.add_argument(
        "--neon-sleep",
        type=float,
        default=35.0,
        help="Seconds to pause between batches (default: 35.0 for Gemini Free Tier 100 req/min).",
    )
    args = parser.parse_args()

    print(f"Building chunks from {args.processed_dir} ...")
    chunks = build_chunks_from_processed_dir(args.processed_dir)
    if not chunks:
        print("No chunks produced. Run Phase 1 ingestion first.", file=sys.stderr)
        return 1

    chunks_path = args.index_dir / "chunks.jsonl"
    save_chunks_jsonl(chunks, chunks_path)

    by_source: dict[str, int] = {}
    by_kind: dict[str, int] = {}
    for c in chunks:
        by_source[c.source_id] = by_source.get(c.source_id, 0) + 1
        by_kind[c.chunk_kind] = by_kind.get(c.chunk_kind, 0) + 1

    print(f"Saved {len(chunks)} chunks to {chunks_path}")
    print(f"  By source: {by_source}")
    print(f"  By kind:   {by_kind}")

    if args.push_neon:
        cfg = NeonVectorConfig.from_env()
        if cfg is None:
            print(
                "DATABASE_URL is not set. Add it to your environment or .env to push to Neon PgVector.",
                file=sys.stderr,
            )
            return 2
        store = NeonPgVectorStore(cfg)
        start = max(0, args.neon_offset)
        target = chunks[start : start + args.neon_limit] if args.neon_limit else chunks[start:]
        count = store.upsert_chunks(
            target,
            batch_size=args.neon_batch_size,
            sleep_seconds=args.neon_sleep,
        )
        print(f"Upserted {count} chunk(s) into Neon PgVector table '{cfg.table_name}'.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
