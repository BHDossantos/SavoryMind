"""Normalize database URLs without opening a connection or reading settings."""


def normalize_database_url(url: str) -> str:
    """Choose the installed psycopg2 driver for bare PostgreSQL URLs.

    Preserve explicitly selected drivers and other database schemes unchanged.
    """
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg2://" + url[len(prefix):]
    return url
