"""Pydantic v2 models for Phase 3 educational content packs."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class DifficultyLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class FlashcardKind(str, Enum):
    CONCEPT = "concept"
    DEFINITION = "definition"
    SECTION_RECALL = "section_recall"
    TAX_RATE = "tax_rate"
    MNEMONIC = "mnemonic"
    EXCEPTION = "exception"


class QuestionType(str, Enum):
    MCQ = "mcq"
    SCENARIO = "scenario"
    SHORT_ANSWER = "short_answer"


def _coerce_difficulty(value: object) -> DifficultyLevel:
    if isinstance(value, DifficultyLevel):
        return value
    s = str(value or "").strip().lower()
    if "begin" in s or "easy" in s or "basic" in s:
        return DifficultyLevel.BEGINNER
    if "adv" in s or "hard" in s or "expert" in s:
        return DifficultyLevel.ADVANCED
    return DifficultyLevel.INTERMEDIATE


def _coerce_flashcard_kind(value: object) -> FlashcardKind:
    if isinstance(value, FlashcardKind):
        return value
    s = str(value or "").strip().lower().replace("-", "_").replace(" ", "_")
    for member in FlashcardKind:
        if s == member.value:
            return member
    if "except" in s or "exclud" in s:
        return FlashcardKind.EXCEPTION
    if "def" in s or "term" in s:
        return FlashcardKind.DEFINITION
    if "section" in s or "sec" in s or "recall" in s or "rule" in s:
        return FlashcardKind.SECTION_RECALL
    if "rate" in s or "percent" in s or "limit" in s or "slab" in s:
        return FlashcardKind.TAX_RATE
    if "mnemon" in s or "tip" in s or "memory" in s or "trick" in s:
        return FlashcardKind.MNEMONIC
    return FlashcardKind.CONCEPT


def _coerce_question_type(value: object) -> QuestionType:
    if isinstance(value, QuestionType):
        return value
    s = str(value or "").strip().lower().replace("-", "_").replace(" ", "_")
    if "mcq" in s or "multiple" in s or "choice" in s:
        return QuestionType.MCQ
    if "scenario" in s or "case" in s or "practical" in s:
        return QuestionType.SCENARIO
    return QuestionType.SHORT_ANSWER


class SourceRef(BaseModel):
    """Reference to an exact retrieved chunk supporting a learning item."""

    chunk_id: str
    citation_path: str
    page_start: int = Field(..., ge=1)
    page_end: int = Field(..., ge=1)
    authority_label: str = Field(
        default="STATUTORY LAW",
        description="'STATUTORY LAW' or 'NON-STATUTORY SUMMARY'.",
    )
    tax_year: Optional[str] = None


class SectionAnalysis(BaseModel):
    """Section-by-section breakdown for a chapter study pack."""

    section_number: str
    title: str
    summary: str = ""
    simple_english: str = ""
    urdu_explanation: str = ""
    key_conditions: list[str] = Field(default_factory=list)
    exceptions: list[str] = Field(default_factory=list)
    example: str = ""
    sources: list[SourceRef] = Field(default_factory=list)


class ComparisonTable(BaseModel):
    """Structured comparison table for revision."""

    title: str
    headers: list[str] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)
    sources: list[SourceRef] = Field(default_factory=list)


class LegalTerm(BaseModel):
    """Key legal definition or terminology entry."""

    term: str
    definition_english: str = ""
    definition_urdu: str = ""
    sources: list[SourceRef] = Field(default_factory=list)


class ChapterNotes(BaseModel):
    """Complete bilingual chapter/topic notes."""

    topic_title: str
    detailed_notes: str = ""
    simple_english_overview: str = ""
    urdu_overview: str = ""
    legal_terminology: list[LegalTerm] = Field(default_factory=list)
    section_analyses: list[SectionAnalysis] = Field(default_factory=list)
    comparison_tables: list[ComparisonTable] = Field(default_factory=list)
    revision_summary: list[str] = Field(default_factory=list)
    sources: list[SourceRef] = Field(default_factory=list)


class CaseStudy(BaseModel):
    """Interactive practical Pakistani income tax learning scenario."""

    case_id: str
    title: str
    difficulty: DifficultyLevel = DifficultyLevel.INTERMEDIATE
    scenario: str
    questions: list[str] = Field(default_factory=list)
    relevant_provisions: list[str] = Field(default_factory=list)
    hints: list[str] = Field(default_factory=list)
    detailed_solution: str = ""
    incorrect_approaches: list[str] = Field(default_factory=list)
    sources: list[SourceRef] = Field(default_factory=list)

    @field_validator("difficulty", mode="before")
    @classmethod
    def _normalize_difficulty(cls, v: object) -> DifficultyLevel:
        return _coerce_difficulty(v)


class Flashcard(BaseModel):
    """Memorization card (definition, section recall, mnemonic, rate, or exception)."""

    card_id: str
    kind: FlashcardKind = FlashcardKind.CONCEPT
    front: str
    back: str
    mnemonic_or_tip: Optional[str] = None
    sources: list[SourceRef] = Field(default_factory=list)

    @field_validator("kind", mode="before")
    @classmethod
    def _normalize_kind(cls, v: object) -> FlashcardKind:
        return _coerce_flashcard_kind(v)


class MermaidDiagram(BaseModel):
    """Validated Mermaid diagram for visual learning."""

    diagram_id: str
    title: str
    diagram_type: str = Field(
        ..., description="e.g., flowchart, decision_tree, concept_map, comparison."
    )
    mermaid_code: str
    caption: str = ""
    sources: list[SourceRef] = Field(default_factory=list)


class QuizQuestion(BaseModel):
    """Assessment item (MCQ, scenario, or short-answer)."""

    question_id: str
    question_type: QuestionType = QuestionType.SHORT_ANSWER
    difficulty: DifficultyLevel = DifficultyLevel.INTERMEDIATE
    prompt: str
    options: list[str] = Field(
        default_factory=list, description="Non-empty for MCQ questions."
    )
    correct_answer: str = ""
    explanation: str = ""
    sources: list[SourceRef] = Field(default_factory=list)

    @field_validator("question_type", mode="before")
    @classmethod
    def _normalize_question_type(cls, v: object) -> QuestionType:
        return _coerce_question_type(v)

    @field_validator("difficulty", mode="before")
    @classmethod
    def _normalize_difficulty(cls, v: object) -> DifficultyLevel:
        return _coerce_difficulty(v)


class VerificationResult(BaseModel):
    """Result of verifying generated study-pack citations against retrieved sources."""

    passed: bool
    total_references_checked: int
    valid_references: int
    invalid_references: list[str] = Field(default_factory=list)
    mermaid_valid: bool = True
    mermaid_errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class StudyPack(BaseModel):
    """Complete verified Phase 3 learning pack for a topic or chapter."""

    slug: str
    topic: str
    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    generation_mode: str = Field(
        default="gemini", description="'gemini' or 'extractive_fallback'."
    )
    notes: ChapterNotes
    case_studies: list[CaseStudy] = Field(default_factory=list)
    flashcards: list[Flashcard] = Field(default_factory=list)
    diagrams: list[MermaidDiagram] = Field(default_factory=list)
    quiz_questions: list[QuizQuestion] = Field(default_factory=list)
    verification: VerificationResult
