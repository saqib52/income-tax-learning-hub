"""Unit tests for the Phase 5 FastAPI backend layer."""

from pathlib import Path

from fastapi.testclient import TestClient

from tax_lab.api import main as api_main


def test_health_and_overview():
    client = TestClient(api_main.app)
    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    body = r_health.json()
    assert body["status"] == "ok"
    assert "chunk_count" in body

    r_overview = client.get("/api/overview")
    assert r_overview.status_code == 200
    ov = r_overview.json()
    assert "sources" in ov
    assert "packs" in ov
    assert "stats" in ov


def test_list_and_get_pack():
    client = TestClient(api_main.app)
    r_list = client.get("/api/packs")
    assert r_list.status_code == 200
    packs = r_list.json()
    if packs:
        slug = packs[0]["slug"]
        r_pack = client.get(f"/api/packs/{slug}")
        assert r_pack.status_code == 200
        assert r_pack.json()["slug"] == slug

    r_missing = client.get("/api/packs/does-not-exist")
    assert r_missing.status_code == 404


def test_qa_endpoint_bm25():
    client = TestClient(api_main.app)
    r = client.post(
        "/api/qa",
        json={"query": "Section 11 heads of income", "top_k": 3, "statutory_only": True},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["verification_passed"] is True
    assert "answered" in data


def test_progress_endpoints_isolated(tmp_path: Path, monkeypatch):
    temp_progress = tmp_path / "progress.json"
    monkeypatch.setattr(api_main, "PROGRESS_PATH", temp_progress)
    client = TestClient(api_main.app)

    r1 = client.post("/api/progress/case", json={"case_key": "test:case-1"})
    assert r1.status_code == 200
    assert "test:case-1" in r1.json()["completed_cases"]

    r2 = client.post(
        "/api/progress/flashcard", json={"card_key": "test:fc-1", "mastered": True}
    )
    assert r2.status_code == 200
    assert "test:fc-1" in r2.json()["mastered_flashcards"]

    r3 = client.post(
        "/api/progress/quiz", json={"slug": "test", "score": 4, "total": 5}
    )
    assert r3.status_code == 200
    assert r3.json()["best_score"] == 80.0
