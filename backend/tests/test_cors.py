"""CORS: only the configured origins get credentialed access.

The API used to trust any https://savorymind-*.a.run.app origin with
credentials; anyone can name a Cloud Run service that way, so the pattern
is now off unless CORS_ORIGIN_REGEX is set explicitly.
"""


def _preflight(client, origin):
    return client.options(
        "/health",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
        },
    )


def test_cloud_run_lookalike_origin_is_not_allowed(client):
    r = _preflight(client, "https://savorymind-attacker-abc123-ew.a.run.app")
    assert r.headers.get("access-control-allow-origin") is None


def test_production_origin_is_allowed_with_credentials(client):
    r = _preflight(client, "https://savorymind.net")
    assert r.headers.get("access-control-allow-origin") == "https://savorymind.net"
    assert r.headers.get("access-control-allow-credentials") == "true"
