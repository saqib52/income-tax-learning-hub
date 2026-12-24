"""Pydantic v2 models for Phase 3 educational content packs."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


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


class QuestionType(str, Enum):
    MCQ = "mcq"
    SCENARIO = "scenario"
    SHORT_ANSWER = "short_answer"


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
    difficulty: DifficultyLevel
    scenario: str
    questions: list[str] = Field(default_factory=list)
    relevant_provisions: list[str] = Field(default_factory=list)
    hints: list[str] = Field(default_factory=list)
    detailed_solution: str = ""
    incorrect_approaches: list[str] = Field(default_factory=list)
    sources: list[SourceRef] = Field(default_factory=list)


class Flashcard(BaseModel):
    """Memorization card (definition, section recall, mnemonic, or rate)."""

    card_id: str
    kind: FlashcardKind
    front: str
    back: str
    mnemonic_or_tip: Optional[str] = None
    sources: list[SourceRef] = Field(default_factory=list)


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
    question_type: QuestionType
    difficulty: DifficultyLevel
    prompt: str
    options: list[str] = Field(
        default_factory=list, description="Non-empty for MCQ questions."
    )
    correct_answer: str
    explanation: str
    sources: list[SourceRef] = Field(default_factory=list)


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
