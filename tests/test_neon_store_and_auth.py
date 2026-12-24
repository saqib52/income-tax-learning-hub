"""Unit tests for APP_ACCESS_KEY protection and NeonAppStore fallback."""

from fastapi.testclient import TestClient

from tax_lab.api import main as api_main
from tax_lab.db.neon_store import NeonAppStore


def test_access_key_protects_endpoints(monkeypatch):
    monkeypatch.setenv("APP_ACCESS_KEY", "secret-teacher-key")
    client = TestClient(api_main.app)

    # /api/health remains public and advertises auth_required=True
    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["auth_required"] is True

    # Protected route fails without key or with wrong key
    assert client.get("/api/packs").status_code == 401
    assert (
        client.get("/api/packs", headers={"X-Access-Key": "wrong"}).status_code == 401
    )

    # Verify endpoint rejects wrong key and accepts right key
    assert (
        client.post("/api/auth/verify", json={"access_key": "wrong"}).status_code == 401
    )
    assert (
        client.post(
            "/api/auth/verify", json={"access_key": "secret-teacher-key"}
        ).status_code
        == 200
    )

    # Protected route succeeds with right key
    assert (
        client.get(
            "/api/packs", headers={"X-Access-Key": "secret-teacher-key"}
        ).status_code
        == 200
    )


def test_neon_store_graceful_when_unconfigured(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    store = NeonAppStore(database_url="")
    assert store.is_configured is False
    assert store.list_study_packs() == []
    assert store.get_study_pack("any") is None
    assert store.load_progress() is None
