"""Unit tests for Phase 4 dashboard progress store and data loaders."""

from pathlib import Path

from tax_lab.dashboard.data_loader import load_study_packs
from tax_lab.dashboard.progress_store import (
    LearningProgress,
    load_progress,
    save_progress,
)


def test_progress_roundtrip_and_scoring(tmp_path: Path):
    path = tmp_path / "progress.json"
    progress = LearningProgress()
    progress.mark_case_completed("heads:case-1")
    progress.set_flashcard_status("heads:fc-1", mastered=False)
    progress.set_flashcard_status("heads:fc-1", mastered=True)
    progress.record_quiz_attempt("heads", 3, 5)
    progress.record_quiz_attempt("heads", 4, 5)

    save_progress(progress, path)
    loaded = load_progress(path)

    assert "heads:case-1" in loaded.completed_cases
    assert "heads:fc-1" in loaded.mastered_flashcards
    assert "heads:fc-1" not in loaded.review_flashcards
    assert loaded.best_quiz_score("heads") == 80.0


def test_load_existing_study_packs():
    learning_dir = Path("data/learning")
    if learning_dir.exists():
        packs = load_study_packs(learning_dir)
        assert len(packs) >= 1
        assert packs[0].verification.passed is True
