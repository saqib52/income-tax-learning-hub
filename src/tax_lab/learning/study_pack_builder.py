"""Orchestrates grounded StudyPack generation from Phase 2 RetrievalHits."""

from __future__ import annotations

import re
from typing import Any

from tax_lab.learning.llm_client import GeminiJSONClient
from tax_lab.learning.models import (
    CaseStudy,
    ChapterNotes,
    Flashcard,
    MermaidDiagram,
    QuizQuestion,
    SourceRef,
    StudyPack,
    VerificationResult,
)
from tax_lab.learning.verifier import verify_study_pack
from tax_lab.rag.models import RetrievalHit

_SYSTEM_PROMPT = """You are an expert Pakistan Income Tax Law educator creating an educational study pack.
STRICT RULES:
1. Educational use ONLY. Do NOT act as a tax calculator or give professional advisory.
2. Rely ONLY on the provided source chunks. NEVER invent legal provisions, section numbers, or tax rates.
3. Every `sources` list MUST contain objects referencing exact `chunk_id`, `citation_path`, `page_start`, `page_end`, `authority_label`, and `tax_year` copied verbatim from the provided chunks.
4. Synthesize ALL provided sources (Income Tax Ordinance 2001, Income Tax Rules 2002, and KPMG/WHT Card rates) whenever relevant chunks are present. Distinguish clearly between `[STATUTORY LAW]` (Ordinance/Rules/Finance Acts) and `[NON-STATUTORY SUMMARY]` (KPMG/WHT Card) — never present a KPMG summary rate as statutory law without tagging it.
5. Whenever ANY KPMG / WHT Card chunk contains withholding tax rates (`%`, Active/In-Active, Final/Minimum/Adjustable), ALWAYS extract those exact rates verbatim into a dedicated `comparison_tables` entry titled `"Withholding Tax Rates (KPMG WHT Card - Non-Statutory Summary)"` AND create `tax_rate` flashcards for the key rates. NEVER omit or round rates that appear in the provided chunks; if a topic has NO rate table in the provided chunks, explicitly state that no rate was found in the retrieved WHT Card excerpt (never guess).
6. Write clear, accurate Urdu explanations alongside simple English explanations. Keep statutory section numbers and key legal terms accurate.
7. All Mermaid diagram node labels containing parentheses or brackets MUST be wrapped in double quotes, e.g. A["Salary (Sec. 12)"].
8. Return ONLY valid JSON matching the requested schema.
"""


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:64] or "study-pack"


def _hits_to_context(hits: list[RetrievalHit]) -> str:
    blocks: list[str] = []
    for h in hits:
        c = h.chunk
        # Never truncate WHT/KPMG rate tables mid-row
        char_limit = 5000 if c.chunk_kind == "table" else 2500
        blocks.append(
            f"CHUNK_ID: {c.chunk_id}\n"
            f"AUTHORITY: {c.authority_label}\n"
            f"SOURCE_ID: {c.source_id}\n"
            f"KIND: {c.chunk_kind}\n"
            f"CITATION: {c.citation_path}\n"
            f"PAGES: {c.page_start}-{c.page_end}\n"
            f"TAX_YEAR: {c.tax_year or 'null'}\n"
            f"TEXT:\n{c.text[:char_limit]}\n"
            "---"
        )
    return "\n".join(blocks)


def _hit_to_ref(h: RetrievalHit) -> SourceRef:
    c = h.chunk
    return SourceRef(
        chunk_id=c.chunk_id,
        citation_path=c.citation_path,
        page_start=c.page_start,
        page_end=c.page_end,
        authority_label=c.authority_label,
        tax_year=c.tax_year,
    )


def _build_user_prompt(topic: str, context: str) -> str:
    return f"""Create a complete educational StudyPack JSON for the topic: "{topic}"

SOURCE CHUNKS (use ONLY these exact chunk IDs and page numbers in every `sources` field):
{context}

Return a single JSON object with EXACTLY these top-level keys:
{{
  "notes": {{
    "topic_title": "{topic}",
    "detailed_notes": "Detailed statutory notes grounded in the chunks...",
    "simple_english_overview": "Beginner-friendly plain English overview...",
    "urdu_overview": "Clear Urdu explanation of the topic...",
    "legal_terminology": [
      {{"term": "...", "definition_english": "...", "definition_urdu": "...", "sources": [...]}}
    ],
    "section_analyses": [
      {{
        "section_number": "11",
        "title": "...",
        "summary": "...",
        "simple_english": "...",
        "urdu_explanation": "...",
        "key_conditions": ["..."],
        "exceptions": ["..."],
        "example": "Conceptual educational example...",
        "sources": [...]
      }}
    ],
    "comparison_tables": [
      {{"title": "...", "headers": ["..."], "rows": [["..."]], "sources": [...]}}
    ],
    "revision_summary": ["Bullet 1...", "Bullet 2..."],
    "sources": [...]
  }},
  "case_studies": [
    {{
      "case_id": "case-1",
      "title": "...",
      "difficulty": "beginner",
      "scenario": "Practical Pakistani income tax scenario (no calculator required)...",
      "questions": ["..."],
      "relevant_provisions": ["Section 11(1)", "..."],
      "hints": ["Hint 1..."],
      "detailed_solution": "...",
      "incorrect_approaches": ["Common mistake..."],
      "sources": [...]
    }}
  ],
  "flashcards": [
    {{
      "card_id": "fc-1",
      "kind": "definition",
      "front": "...",
      "back": "...",
      "mnemonic_or_tip": "...",
      "sources": [...]
    }}
  ],
  "diagrams": [
    {{
      "diagram_id": "diag-1",
      "title": "...",
      "diagram_type": "flowchart",
      "mermaid_code": "flowchart TD\\n  A[\\"Start\\"] --> B[\\"Next\\"]",
      "caption": "...",
      "sources": [...]
    }}
  ],
  "quiz_questions": [
    {{
      "question_id": "q-1",
      "question_type": "mcq",
      "difficulty": "beginner",
      "prompt": "...",
      "options": ["A) ...", "B) ...", "C) ...", "D) ..."],
      "correct_answer": "A) ...",
      "explanation": "...",
      "sources": [...]
    }}
  ]
}}

Minimum counts requested:
- 2+ section_analyses (one for each major section in the topic)
- 3+ legal_terminology entries
- 1+ comparison_table (and MANDATORY extra table titled "Withholding Tax Rates (KPMG WHT Card - Non-Statutory Summary)" containing exact % rates, Active vs In-Active, and Status whenever any KPMG/WHT rate chunk appears above)
- 3 case_studies (1 beginner, 1 intermediate, 1 advanced)
- 6+ flashcards (mix of concept, definition, section_recall, tax_rate, exception, mnemonic)
- 5+ quiz_questions (mix of mcq, scenario, short_answer)
- MAXIMUM DECISION TREES in `diagrams` (target **5 to 8+ Mermaid diagrams** per pack, depending on topic depth):
  - Generate as many practical `decision_tree` Mermaid diagrams as the source chunks justify — one decision tree for EACH distinct rule, classification test, taxability check, eligibility condition, deduction/credit limit, or exception!
  - Use `flowchart TD` with diamond decision nodes `Q{{"Question?"}}` and labeled `-->|Yes|` / `-->|No|` branches.
  - Wrap EVERY node label containing parentheses, brackets, or special characters in double quotes, e.g. `A["Salary (Sec. 12)"]` or `D{{"Exempt under 2nd Sch.?"}}`.
  - Also include at least 1 `concept_map` or overview `flowchart` linking the sections together.
  - Only diagram rules directly supported by the retrieved source chunks (never invent provisions or rates).
"""


def _filter_valid_refs(
    items: list[dict[str, Any]], by_id: dict[str, SourceRef]
) -> None:
    """Normalize any source ref in-place if the model returned a matching chunk_id."""
    for item in items:
        raw_sources = item.get("sources") or []
        clean: list[dict[str, Any]] = []
        for s in raw_sources:
            cid = s.get("chunk_id") if isinstance(s, dict) else None
            if cid and cid in by_id:
                clean.append(by_id[cid].model_dump())
        item["sources"] = clean


def _normalize_payload(payload: dict[str, Any], hits: list[RetrievalHit]) -> dict[str, Any]:
    by_id = {h.chunk.chunk_id: _hit_to_ref(h) for h in hits}
    notes = payload.get("notes", {})
    _filter_valid_refs([notes], by_id)
    _filter_valid_refs(notes.get("legal_terminology", []), by_id)
    _filter_valid_refs(notes.get("section_analyses", []), by_id)
    _filter_valid_refs(notes.get("comparison_tables", []), by_id)
    _filter_valid_refs(payload.get("case_studies", []), by_id)
    _filter_valid_refs(payload.get("flashcards", []), by_id)
    _filter_valid_refs(payload.get("diagrams", []), by_id)
    _filter_valid_refs(payload.get("quiz_questions", []), by_id)
    return payload


def generate_study_pack(
    topic: str,
    hits: list[RetrievalHit],
    *,
    client: GeminiJSONClient | None = None,
) -> StudyPack:
    """Generate and verify a complete StudyPack for `topic` from `hits`."""
    if not hits:
        raise ValueError("Cannot generate StudyPack without retrieved source chunks.")

    llm = client or GeminiJSONClient()
    context = _hits_to_context(hits)
    raw_payload = llm.generate_json(_SYSTEM_PROMPT, _build_user_prompt(topic, context))
    normalized = _normalize_payload(raw_payload, hits)

    notes = ChapterNotes.model_validate(normalized["notes"])
    cases = [CaseStudy.model_validate(c) for c in normalized.get("case_studies", [])]
    cards = [Flashcard.model_validate(fc) for fc in normalized.get("flashcards", [])]
    diagrams = [MermaidDiagram.model_validate(d) for d in normalized.get("diagrams", [])]
    quizzes = [QuizQuestion.model_validate(q) for q in normalized.get("quiz_questions", [])]

    pack = StudyPack(
        slug=slugify(topic),
        topic=topic,
        generation_mode="gemini",
        notes=notes,
        case_studies=cases,
        flashcards=cards,
        diagrams=diagrams,
        quiz_questions=quizzes,
        verification=VerificationResult(
            passed=False, total_references_checked=0, valid_references=0
        ),
    )
    pack.verification = verify_study_pack(pack, hits)
    return pack
