"""Local JSON persistence for learner progress (flashcards, cases, quizzes)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class QuizAttempt(BaseModel):
    slug: str
    score: int
    total: int
    percentage: float
    taken_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class LearningProgress(BaseModel):
    completed_cases: list[str] = Field(default_factory=list)
    mastered_flashcards: list[str] = Field(default_factory=list)
    review_flashcards: list[str] = Field(default_factory=list)
    quiz_attempts: list[QuizAttempt] = Field(default_factory=list)

    def mark_case_completed(self, case_key: str) -> None:
        if case_key not in self.completed_cases:
            self.completed_cases.append(case_key)

    def set_flashcard_status(self, card_key: str, mastered: bool) -> None:
        if mastered:
            if card_key not in self.mastered_flashcards:
                self.mastered_flashcards.append(card_key)
            if card_key in self.review_flashcards:
                self.review_flashcards.remove(card_key)
        else:
            if card_key not in self.review_flashcards:
                self.review_flashcards.append(card_key)
            if card_key in self.mastered_flashcards:
                self.mastered_flashcards.remove(card_key)

    def record_quiz_attempt(self, slug: str, score: int, total: int) -> QuizAttempt:
        pct = round((score / total) * 100.0, 1) if total > 0 else 0.0
        attempt = QuizAttempt(slug=slug, score=score, total=total, percentage=pct)
        self.quiz_attempts.append(attempt)
        return attempt

    def best_quiz_score(self, slug: str) -> float | None:
        scores = [a.percentage for a in self.quiz_attempts if a.slug == slug]
        return max(scores) if scores else None


def load_progress(path: Path) -> LearningProgress:
    """Load LearningProgress from JSON file, returning empty defaults if missing."""
    if not path.exists():
        return LearningProgress()
    try:
        raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        return LearningProgress.model_validate(raw)
    except Exception:  # noqa: BLE001
        return LearningProgress()


def save_progress(progress: LearningProgress, path: Path) -> None:
    """Persist LearningProgress atomically to JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(progress.model_dump_json(indent=2), encoding="utf-8")
