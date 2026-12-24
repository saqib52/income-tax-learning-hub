"""Permanent Neon Postgres JSONB storage for StudyPacks and LearningProgress.

Falls back cleanly when DATABASE_URL is not configured or unavailable, so local
development and unit tests continue to work without network access.
"""

from __future__ import annotations

import json
import os
from typing import Optional

from tax_lab.dashboard.progress_store import LearningProgress
from tax_lab.learning.models import StudyPack

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS tax_lab_study_packs (
    slug TEXT PRIMARY KEY,
    topic TEXT NOT NULL,
    payload JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tax_lab_progress (
    user_key TEXT PRIMARY KEY,
    payload JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""


class NeonAppStore:
    """Thin psycopg JSONB store targeting Neon Postgres."""

    def __init__(self, database_url: Optional[str] = None) -> None:
        self.database_url = (database_url or os.getenv("DATABASE_URL", "")).strip()
        self._schema_ready = False

    @property
    def is_configured(self) -> bool:
        return bool(self.database_url)

    def _connect(self):
        import psycopg

        return psycopg.connect(self.database_url, connect_timeout=15)

    def ensure_schema(self) -> None:
        if not self.is_configured or self._schema_ready:
            return
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(_SCHEMA_SQL)
            conn.commit()
        self._schema_ready = True

    # --- Study Packs ---

    def list_study_packs(self) -> list[StudyPack]:
        if not self.is_configured:
            return []
        self.ensure_schema()
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT payload FROM tax_lab_study_packs ORDER BY LOWER(topic) ASC;"
                )
                rows = cur.fetchall()
        packs: list[StudyPack] = []
        for (payload,) in rows:
            data = payload if isinstance(payload, dict) else json.loads(payload)
            packs.append(StudyPack.model_validate(data))
        return packs

    def get_study_pack(self, slug: str) -> Optional[StudyPack]:
        if not self.is_configured:
            return None
        self.ensure_schema()
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT payload FROM tax_lab_study_packs WHERE slug = %s;",
                    (slug,),
                )
                row = cur.fetchone()
        if not row:
            return None
        data = row[0] if isinstance(row[0], dict) else json.loads(row[0])
        return StudyPack.model_validate(data)

    def save_study_pack(self, pack: StudyPack) -> None:
        if not self.is_configured:
            return
        self.ensure_schema()
        payload_json = pack.model_dump_json()
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO tax_lab_study_packs (slug, topic, payload, updated_at)
                    VALUES (%s, %s, %s::jsonb, NOW())
                    ON CONFLICT (slug) DO UPDATE
                    SET topic = EXCLUDED.topic,
                        payload = EXCLUDED.payload,
                        updated_at = NOW();
                    """,
                    (pack.slug, pack.topic, payload_json),
                )
            conn.commit()

    def seed_missing_packs(self, local_packs: list[StudyPack]) -> int:
        """Insert any local StudyPack not already present in Neon."""
        if not self.is_configured or not local_packs:
            return 0
        self.ensure_schema()
        inserted = 0
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT slug FROM tax_lab_study_packs;")
                existing = {row[0] for row in cur.fetchall()}
                for pack in local_packs:
                    if pack.slug in existing:
                        continue
                    cur.execute(
                        """
                        INSERT INTO tax_lab_study_packs (slug, topic, payload, updated_at)
                        VALUES (%s, %s, %s::jsonb, NOW())
                        ON CONFLICT (slug) DO NOTHING;
                        """,
                        (pack.slug, pack.topic, pack.model_dump_json()),
                    )
                    inserted += 1
            conn.commit()
        return inserted

    # --- Learner Progress ---

    def load_progress(self, user_key: str = "default") -> Optional[LearningProgress]:
        if not self.is_configured:
            return None
        self.ensure_schema()
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT payload FROM tax_lab_progress WHERE user_key = %s;",
                    (user_key,),
                )
                row = cur.fetchone()
        if not row:
            return None
        data = row[0] if isinstance(row[0], dict) else json.loads(row[0])
        return LearningProgress.model_validate(data)

    def save_progress(
        self, progress: LearningProgress, user_key: str = "default"
    ) -> None:
        if not self.is_configured:
            return
        self.ensure_schema()
        payload_json = progress.model_dump_json()
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO tax_lab_progress (user_key, payload, updated_at)
                    VALUES (%s, %s::jsonb, NOW())
                    ON CONFLICT (user_key) DO UPDATE
                    SET payload = EXCLUDED.payload,
                        updated_at = NOW();
                    """,
                    (user_key, payload_json),
                )
            conn.commit()
