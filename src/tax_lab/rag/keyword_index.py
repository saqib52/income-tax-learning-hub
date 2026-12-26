"""Pure-Python BM25 + exact legal citation booster (zero external dependencies)."""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Optional

from tax_lab.models.legal import DocumentType
from tax_lab.rag.models import ChunkRecord, RetrievalHit

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset(
    {
        "the", "of", "and", "or", "to", "in", "a", "an", "for", "is", "are",
        "was", "were", "be", "been", "by", "on", "at", "with", "as", "that",
        "this", "from", "it", "under", "shall", "may", "what", "how", "who",
        "when", "where", "which", "does", "do", "can", "about",
    }
)

_RE_QUERY_SECTION = re.compile(
    r"\b(?:section|sec\.?|s\.?)\s*(\d{1,3}[a-z]{0,2})\b", re.IGNORECASE
)
_RE_QUERY_RULE = re.compile(r"\brule\s*(\d{1,3}[a-z]{0,2})\b", re.IGNORECASE)
_RE_QUERY_SCHEDULE = re.compile(
    r"\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|thirteenth|fourteenth)\s+schedule\b",
    re.IGNORECASE,
)


def tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokenization with lightweight stopword removal."""
    return [
        t for t in _TOKEN_RE.findall(text.lower()) if t not in _STOPWORDS and len(t) > 1 or t.isdigit()
    ]


def extract_query_citations(query: str) -> dict[str, set[str]]:
    """Extract explicit section, rule, and schedule numbers from a user query."""
    return {
        "sections": {m.upper() for m in _RE_QUERY_SECTION.findall(query)},
        "rules": {m.upper() for m in _RE_QUERY_RULE.findall(query)},
        "schedules": {m.upper() for m in _RE_QUERY_SCHEDULE.findall(query)},
    }


def _compute_citation_boost(chunk: ChunkRecord, q_cits: dict[str, set[str]]) -> tuple[float, str]:
    boost = 0.0
    reasons: list[str] = []
    chunk_num = (chunk.number or "").upper()
    cit_upper = chunk.citation_path.upper()
    wants_schedule = bool(q_cits["schedules"])
    in_schedule = "SCH. " in cit_upper

    for sec in q_cits["sections"]:
        exact_sec_heading = bool(
            re.search(rf"(?m)^\s*{re.escape(sec)}\.\s+[A-Z]", chunk.text)
        )
        if chunk.unit_type in ("section", "kpmg_section") and chunk_num.startswith(sec):
            if in_schedule and not wants_schedule:
                boost += 3.0
                reasons.append(f"schedule_section:{sec}")
            else:
                boost += 12.0
                reasons.append(f"exact_section:{sec}")
        elif re.search(rf"\b(?:SEC\.?|SECTION)\s*{re.escape(sec)}\b", cit_upper):
            if in_schedule and not wants_schedule:
                boost += 2.0
                reasons.append(f"schedule_citation:{sec}")
            else:
                boost += 8.0
                reasons.append(f"citation_section:{sec}")
        elif exact_sec_heading and not wants_schedule:
            boost += 10.0 if not in_schedule else 6.0
            reasons.append(f"heading_section:{sec}")
        elif chunk.chunk_kind == "table" and re.search(rf"\b{re.escape(sec)}\b", chunk.text):
            boost += 2.5
            reasons.append(f"table_section:{sec}")

    # Prefer KPMG/WHT rate tables (containing Rate % / Active / Status) over plain exemption lists
    if chunk.document_type == DocumentType.KPMG_CARD and chunk.chunk_kind == "table":
        text_lower = chunk.text.lower()
        rate_signals = sum(
            1
            for kw in ("rate", "%", "in-active", "active", "adjustable", "minimum", "final")
            if kw in text_lower
        )
        if rate_signals >= 3:
            boost += 4.5
            reasons.append("wht_rate_table")

    for rule in q_cits["rules"]:
        if chunk.unit_type == "rule" and chunk_num == rule:
            boost += 8.0
            reasons.append(f"exact_rule:{rule}")
        elif re.search(rf"\bRULE\s*{re.escape(rule)}\b", cit_upper):
            boost += 5.0
            reasons.append(f"citation_rule:{rule}")

    for sch in q_cits["schedules"]:
        if chunk.unit_type == "schedule" and chunk_num == sch:
            boost += 6.0
            reasons.append(f"exact_schedule:{sch}")
        elif f"SCH. {sch}" in cit_upper:
            boost += 3.0
            reasons.append(f"citation_schedule:{sch}")

    return boost, ", ".join(reasons)


class KeywordBM25Index:
    """In-memory BM25 index over ChunkRecords with exact legal citation boosting."""

    def __init__(self, chunks: list[ChunkRecord], k1: float = 1.5, b: float = 0.75) -> None:
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self.doc_freqs: Counter[str] = Counter()
        self.term_counts: list[Counter[str]] = []
        self.doc_lengths: list[int] = []

        for chunk in chunks:
            tokens = tokenize(f"{chunk.citation_path} {chunk.title or ''} {chunk.text}")
            counts = Counter(tokens)
            self.term_counts.append(counts)
            self.doc_lengths.append(len(tokens))
            for term in counts:
                self.doc_freqs[term] += 1

        self.n_docs = len(chunks)
        self.avg_dl = (
            sum(self.doc_lengths) / self.n_docs if self.n_docs > 0 else 1.0
        )

    def _matches_filters(
        self,
        chunk: ChunkRecord,
        *,
        source_ids: Optional[set[str]] = None,
        document_types: Optional[set[DocumentType]] = None,
        tax_year: Optional[str] = None,
        statutory_only: Optional[bool] = None,
    ) -> bool:
        if source_ids and chunk.source_id not in source_ids:
            return False
        if document_types and chunk.document_type not in document_types:
            return False
        if tax_year and chunk.tax_year != tax_year:
            return False
        if statutory_only is True and not chunk.is_statutory_law:
            return False
        if statutory_only is False and chunk.is_statutory_law:
            return False
        return True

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
        """Score chunks using BM25 + exact section/rule/schedule boosting."""
        q_tokens = tokenize(query)
        q_cits = extract_query_citations(query)
        if not q_tokens and not any(q_cits.values()):
            return []

        scored: list[RetrievalHit] = []
        for idx, chunk in enumerate(self.chunks):
            if not self._matches_filters(
                chunk,
                source_ids=source_ids,
                document_types=document_types,
                tax_year=tax_year,
                statutory_only=statutory_only,
            ):
                continue

            tf_map = self.term_counts[idx]
            dl = self.doc_lengths[idx]
            bm25 = 0.0
            for term in q_tokens:
                tf = tf_map.get(term, 0)
                if tf == 0:
                    continue
                df = self.doc_freqs.get(term, 0)
                idf = math.log(1.0 + (self.n_docs - df + 0.5) / (df + 0.5))
                denom = tf + self.k1 * (1.0 - self.b + self.b * (dl / self.avg_dl))
                bm25 += idf * ((tf * (self.k1 + 1.0)) / denom)

            cit_boost, reason = _compute_citation_boost(chunk, q_cits)
            total_score = bm25 + cit_boost
            if total_score > 0.0:
                scored.append(
                    RetrievalHit(
                        chunk=chunk,
                        score=round(total_score, 4),
                        citation_boost=round(cit_boost, 4),
                        match_reason=reason or "bm25",
                    )
                )

        scored.sort(key=lambda h: h.score, reverse=True)
        results = scored[:top_k]
        for rank, hit in enumerate(results, start=1):
            hit.keyword_rank = rank
        return results
