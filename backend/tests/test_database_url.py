"""Database URL normalization is pure and shared by Alembic and the app."""
import pytest

from app.core.database_url import normalize_database_url


@pytest.mark.parametrize("bare", ["postgres://", "postgresql://"])
def test_bare_postgres_url_uses_pinned_psycopg2_driver(bare):
    rest = "synthetic:percent%25encoded@127.0.0.1:5432/disposable?sslmode=disable"
    normalized = normalize_database_url(bare + rest)
    assert normalized == "postgresql+psycopg2://" + rest
    assert normalize_database_url(normalized) == normalized


@pytest.mark.parametrize("url", ["sqlite:///test.db", "postgresql+psycopg://localhost/test"])
def test_explicit_and_unrelated_url_schemes_are_preserved(url):
    assert normalize_database_url(url) == url
