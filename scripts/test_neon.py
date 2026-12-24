"""Safe connection test for Neon Postgres + pgvector (never prints secrets)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _load_env() -> str:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return "python-dotenv not installed"
    env_file = PROJECT_ROOT / ".env"
    if env_file.exists():
        load_dotenv(env_file)
        return f"loaded {env_file.name}"
    return "no .env file found"


def main() -> int:
    env_status = _load_env()
    print(f"[env] {env_status}")

    db_url = os.getenv("DATABASE_URL", "").strip()
    google_key = os.getenv("GOOGLE_API_KEY", "").strip()
    embed_dim = os.getenv("PGVECTOR_EMBED_DIM", "1536").strip()

    print(f"[check] DATABASE_URL set: {bool(db_url)}")
    print(f"[check] GOOGLE_API_KEY set: {bool(google_key)}")
    print(f"[check] PGVECTOR_EMBED_DIM: {embed_dim}")

    if not db_url:
        print(
            "\nERROR: DATABASE_URL is not set. Create a '.env' file in the project root "
            "with uncommented DATABASE_URL, PGVECTOR_TABLE, PGVECTOR_EMBED_DIM=768, "
            "and GOOGLE_API_KEY.",
            file=sys.stderr,
        )
        return 1

    try:
        import psycopg
    except ImportError:
        print("ERROR: psycopg is not installed.", file=sys.stderr)
        return 2

    try:
        with psycopg.connect(db_url, connect_timeout=15) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT version();")
                pg_ver = cur.fetchone()[0]
                cur.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector';")
                row = cur.fetchone()
                vec_ver = row[0] if row else None
        print(f"[neon] Connected! Postgres: {pg_ver.split(',')[0]}")
        if vec_ver:
            print(f"[neon] pgvector extension enabled: v{vec_ver}")
        else:
            print(
                "[neon] WARNING: pgvector extension is NOT enabled yet. "
                "Run in Neon SQL Editor: CREATE EXTENSION IF NOT EXISTS vector;"
            )
            return 3
    except Exception as exc:  # noqa: BLE001
        print(f"[neon] Connection failed: {exc}", file=sys.stderr)
        return 4

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
