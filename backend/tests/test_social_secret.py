"""/api/auth/social must require the shared secret whatever the database type."""


def _payload():
    return {"provider": "google", "provider_id": "abc123", "email": "someone@example.com", "name": "Someone"}


def test_social_login_rejects_missing_secret(client):
    res = client.post("/api/auth/social", json=_payload())
    assert res.status_code == 403


def test_social_login_rejects_wrong_secret(client):
    res = client.post("/api/auth/social", json=_payload(), headers={"X-Social-Secret": "wrong"})
    assert res.status_code == 403


def test_social_login_accepts_configured_secret(client):
    from app.core.config import settings
    res = client.post("/api/auth/social", json=_payload(), headers={"X-Social-Secret": settings.social_login_secret})
    assert res.status_code == 200
