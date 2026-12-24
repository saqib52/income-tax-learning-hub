"""Hybrid Retriever using Reciprocal Rank Fusion (RRF) over BM25 + Neon PgVector."""

from __future__ import annotations

from typing import Optional

from tax_lab.models.legal import DocumentType
from tax_lab.rag.keyword_index import KeywordBM25Index
from tax_lab.rag.models import RetrievalHit
from tax_lab.rag.vector_store import NeonPgVectorStore


class HybridRetriever:
    """Combines BM25+citation keyword search with optional Neon PgVector search."""

    def __init__(
        self,
        keyword_index: KeywordBM25Index,
        vector_store: Optional[NeonPgVectorStore] = None,
        *,
        rrf_k: int = 60,
        keyword_weight: float = 1.0,
        vector_weight: float = 1.0,
    ) -> None:
        self.keyword_index = keyword_index
        self.vector_store = vector_store
        self.rrf_k = rrf_k
        self.keyword_weight = keyword_weight
        self.vector_weight = vector_weight

    def retrieve(
        self,
        query: str,
        *,
        top_k: int = 8,
        source_ids: Optional[set[str]] = None,
        document_types: Optional[set[DocumentType]] = None,
        tax_year: Optional[str] = None,
        statutory_only: Optional[bool] = None,
        use_vector: bool = True,
    ) -> list[RetrievalHit]:
        """Retrieve ranked chunks using Reciprocal Rank Fusion (RRF)."""
        candidate_k = max(top_k * 2, 16)

        kw_hits = self.keyword_index.search(
            query,
            top_k=candidate_k,
            source_ids=source_ids,
            document_types=document_types,
            tax_year=tax_year,
            statutory_only=statutory_only,
        )

        vec_hits: list[RetrievalHit] = []
        if use_vector and self.vector_store is not None:
            vec_hits = self.vector_store.search(
                query,
                top_k=candidate_k,
                source_ids=source_ids,
                document_types=document_types,
                tax_year=tax_year,
                statutory_only=statutory_only,
            )

        # If only keyword index is available, return keyword hits directly
        if not vec_hits:
            return kw_hits[:top_k]

        fused: dict[str, RetrievalHit] = {}
        rrf_scores: dict[str, float] = {}

        for hit in kw_hits:
            cid = hit.chunk.chunk_id
            fused[cid] = hit.model_copy()
            rank = hit.keyword_rank or candidate_k
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + self.keyword_weight / (self.rrf_k + rank)

        for hit in vec_hits:
            cid = hit.chunk.chunk_id
            rank = hit.vector_rank or candidate_k
            if cid in fused:
                fused[cid].vector_rank = rank
                fused[cid].match_reason = f"{fused[cid].match_reason}+pgvector"
            else:
                fused[cid] = hit.model_copy()
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + self.vector_weight / (self.rrf_k + rank)

        merged = list(fused.values())
        for hit in merged:
            hit.score = round(rrf_scores[hit.chunk.chunk_id] + hit.citation_boost * 0.01, 6)

        merged.sort(key=lambda h: h.score, reverse=True)
        return merged[:top_k]
