"""Unit tests for resilient enum coercion in learning models."""

from tax_lab.learning.models import (
    CaseStudy,
    DifficultyLevel,
    Flashcard,
    FlashcardKind,
    QuestionType,
    QuizQuestion,
)


def test_flashcard_kind_accepts_exception_and_unknown():
    fc_exc = Flashcard(card_id="fc-1", kind="exception", front="Q", back="A")
    assert fc_exc.kind == FlashcardKind.EXCEPTION

    fc_unknown = Flashcard(card_id="fc-2", kind="special_note", front="Q", back="A")
    assert fc_unknown.kind == FlashcardKind.CONCEPT

    fc_rate = Flashcard(card_id="fc-3", kind="rate_limit", front="Q", back="A")
    assert fc_rate.kind == FlashcardKind.TAX_RATE


def test_quiz_and_case_enum_coercion():
    q = QuizQuestion(
        question_id="q-1",
        question_type="Multiple Choice",
        difficulty="easy",
        prompt="Test?",
    )
    assert q.question_type == QuestionType.MCQ
    assert q.difficulty == DifficultyLevel.BEGINNER

    c = CaseStudy(
        case_id="c-1",
        title="Case",
        difficulty="expert",
        scenario="Scenario text",
    )
    assert c.difficulty == DifficultyLevel.ADVANCED
