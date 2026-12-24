"""Neon PgVector backend for semantic search (LlamaIndex + psycopg/pgvector).

Requires DATABASE_URL pointing to a Neon Postgres instance with the `vector`
extension enabled, plus an embedding model API key (e.g., OPENAI_API_KEY or
GOOGLE_API_KEY) when generating/querying embeddings.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional
from urllib.parse import urlparse

from tax_lab.models.legal import DocumentType
from tax_lab.rag.models import ChunkRecord, RetrievalHit


@dataclass
class NeonVectorConfig:
    """Configuration for connecting to Neon Postgres + PgVector."""

    database_url: str
    table_name: str = "tax_lab_chunks"
    embed_dim: int = 1536
    schema_name: str = "public"

    @classmethod
    def from_env(cls) -> Optional["NeonVectorConfig"]:
        url = os.getenv("DATABASE_URL", "").strip()
        if not url:
            return None
        return cls(
            database_url=url,
            table_name=os.getenv("PGVECTOR_TABLE", "tax_lab_chunks"),
            embed_dim=int(os.getenv("PGVECTOR_EMBED_DIM", "1536")),
            schema_name=os.getenv("PGVECTOR_SCHEMA", "public"),
        )


class NeonPgVectorStore:
    """Wrapper around LlamaIndex PGVectorStore targeting Neon Postgres."""

    def __init__(self, config: NeonVectorConfig) -> None:
        self.config = config
        self._store = None

    def _check_dependencies(self) -> None:
        try:
            import llama_index.vector_stores.postgres  # noqa: F401
        except ImportError as exc:
            raise RuntimeError(
                "Neon PgVector dependencies are not installed. Install with: "
                'pip install -e ".[rag]"'
            ) from exc

    def _configure_embed_model(self) -> None:
        """Configure LlamaIndex Settings.embed_model using Google GenAI if GOOGLE_API_KEY is set."""
        api_key = os.getenv("GOOGLE_API_KEY", "").strip()
        if not api_key:
            return
        from llama_index.core import Settings

        try:
            from llama_index.embeddings.google_genai import GoogleGenAIEmbedding
        except ImportError as exc:
            raise RuntimeError(
                "llama-index-embeddings-google-genai is not installed. "
                "Install with: pip install llama-index-embeddings-google-genai"
            ) from exc

        model_name = os.getenv("GEMINI_EMBED_MODEL", "models/gemini-embedding-001")
        Settings.embed_model = GoogleGenAIEmbedding(
            model_name=model_name,
            api_key=api_key,
            embed_batch_size=32,
            embedding_config={"output_dimensionality": self.config.embed_dim},
        )

    def _build_pg_store(self):
        self._check_dependencies()
        self._configure_embed_model()
        from llama_index.vector_stores.postgres import PGVectorStore

        parsed = urlparse(self.config.database_url)
        if not parsed.hostname or not parsed.path:
            raise ValueError("DATABASE_URL is malformed.")

        return PGVectorStore.from_params(
            database=parsed.path.lstrip("/"),
            host=parsed.hostname,
            password=parsed.password or "",
            port=str(parsed.port or 5432),
            user=parsed.username or "",
            table_name=self.config.table_name,
            schema_name=self.config.schema_name,
            embed_dim=self.config.embed_dim,
            hybrid_search=False,
        )

    def upsert_chunks(
        self,
        chunks: list[ChunkRecord],
        *,
        batch_size: int = 50,
        sleep_seconds: float = 0.0,
    ) -> int:
        """Embed and upsert ChunkRecords into Neon PgVector in rate-limit-safe batches."""
        import time

        from llama_index.core import Document, StorageContext, VectorStoreIndex
        from llama_index.core.schema import TextNode

        if not chunks:
            return 0
        store = self._build_pg_store()
        from llama_index.core import Settings

        embed_model = Settings.embed_model
        total = len(chunks)
        inserted = 0

        for start in range(0, total, batch_size):
            batch = chunks[start : start + batch_size]
            texts = [c.text for c in batch]
            for attempt in range(1, 7):
                try:
                    embeddings = embed_model.get_text_embedding_batch(texts)
                    break
                except Exception as exc:  # noqa: BLE001
                    msg = str(exc)
                    if ("429" in msg or "RESOURCE_EXHAUSTED" in msg) and attempt < 6:
                        wait = 65
                        print(
                            f"  [neon] rate limit hit (attempt {attempt}/6), sleeping {wait}s...",
                            flush=True,
                        )
                        time.sleep(wait)
                    else:
                        raise

            nodes = [
                TextNode(
                    id_=c.chunk_id,
                    text=c.text,
                    embedding=emb,
                    metadata={
                        "chunk_id": c.chunk_id,
                        "source_id": c.source_id,
                        "document_type": c.document_type.value,
                        "tax_year": c.tax_year or "",
                        "is_statutory_law": c.is_statutory_law,
                        "unit_type": c.unit_type,
                        "number": c.number or "",
                        "title": c.title or "",
                        "citation_path": c.citation_path,
                        "page_start": c.page_start,
                        "page_end": c.page_end,
                    },
                )
                for c, emb in zip(batch, embeddings)
            ]
            store.add(nodes)
            inserted += len(nodes)
            print(f"  [neon] upserted {inserted}/{total} chunks", flush=True)

            if sleep_seconds > 0 and inserted < total:
                time.sleep(sleep_seconds)

        return inserted

    def search(
        self,
        query: str,
        *,
        top_k: int = 8,
        source_ids: Optional[set[str]] = None,
        document_types: Optional[set[DocumentType]] = None,
        tax_year: Optional[str] = None,
        statutory_only: Optional[bool] = None,
    ) -> list[RetrievalHit]:
        """Query Neon PgVector and return ranked RetrievalHits."""
        from llama_index.core import VectorStoreIndex
        from llama_index.core.vector_stores import (
            FilterOperator,
            MetadataFilter,
            MetadataFilters,
        )

        store = self._build_pg_store()
        index = VectorStoreIndex.from_vector_store(vector_store=store)

        filters_list: list[MetadataFilter] = []
        if tax_year:
            filters_list.append(
                MetadataFilter(key="tax_year", value=tax_year, operator=FilterOperator.EQ)
            )
        if statutory_only is not None:
            filters_list.append(
                MetadataFilter(
                    key="is_statutory_law",
                    value=statutory_only,
                    operator=FilterOperator.EQ,
                )
            )
        if source_ids and len(source_ids) == 1:
            filters_list.append(
                MetadataFilter(
                    key="source_id",
                    value=next(iter(source_ids)),
                    operator=FilterOperator.EQ,
                )
            )
        if document_types and len(document_types) == 1:
            filters_list.append(
                MetadataFilter(
                    key="document_type",
                    value=next(iter(document_types)).value,
                    operator=FilterOperator.EQ,
                )
            )

        retriever = index.as_retriever(
            similarity_top_k=top_k,
            filters=MetadataFilters(filters=filters_list) if filters_list else None,
        )
        nodes = retriever.retrieve(query)

        hits: list[RetrievalHit] = []
        for rank, node_with_score in enumerate(nodes, start=1):
            meta = node_with_score.node.metadata or {}
            doc_type = DocumentType(meta.get("document_type", "other"))
            chunk = ChunkRecord(
                chunk_id=str(meta.get("chunk_id") or node_with_score.node.node_id),
                source_id=str(meta.get("source_id", "unknown")),
                document_type=doc_type,
                tax_year=meta.get("tax_year") or None,
                is_statutory_law=bool(meta.get("is_statutory_law", False)),
                chunk_kind="table" if meta.get("unit_type") == "table" else "legal_unit",
                unit_type=str(meta.get("unit_type", "section")),
                number=meta.get("number") or None,
                title=meta.get("title") or None,
                citation_path=str(meta.get("citation_path", "")),
                page_start=int(meta.get("page_start", 1)),
                page_end=int(meta.get("page_end", 1)),
                text=node_with_score.node.get_content(),
            )
            hits.append(
                RetrievalHit(
                    chunk=chunk,
                    score=round(float(node_with_score.score or 0.0), 4),
                    vector_rank=rank,
                    match_reason="pgvector",
                )
            )
        return hits
