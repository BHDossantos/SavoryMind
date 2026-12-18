"""Every migration must also run on PostgreSQL, not only on SQLite.

The test suite migrates SQLite, which accepts `BOOLEAN DEFAULT 0`.
PostgreSQL rejects it ("column ... is of type boolean but default
expression is of type integer"), so a fresh Postgres database stopped at
that migration, startup swallowed the error, the schema stayed empty and
every request that reads a table (for example Mood-to-Meal's "going out"
restaurant matching) answered 500.

This test runs each migration's upgrade() against a recording stand-in
for `alembic.op`, collects every Boolean column it adds or creates, and
renders its server default with the PostgreSQL DDL compiler.
"""
import importlib.util
import re
from pathlib import Path
from unittest.mock import MagicMock

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"

# Literals PostgreSQL accepts as a boolean column default.
_PG_BOOL_DEFAULT = re.compile(r"^(true|false|'(0|1|t|f|true|false|y|n|yes|no|on|off)')$", re.I)


def _columns_in(value):
    if isinstance(value, sa.Column):
        yield value
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _columns_in(v)
    elif isinstance(value, dict):
        for v in value.values():
            yield from _columns_in(v)


def _boolean_columns_added_by(path: Path):
    spec = importlib.util.spec_from_file_location(f"_mig_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    recorder = MagicMock()
    recorder.get_bind.return_value.dialect.name = "postgresql"
    module.op = recorder
    module.upgrade()
    for call in recorder.mock_calls:
        _name, args, kwargs = call
        for col in _columns_in((args, kwargs)):
            if isinstance(col.type, sa.Boolean) and col.server_default is not None:
                yield col


def _pg_default(col: sa.Column) -> str:
    dialect = postgresql.dialect()
    return dialect.ddl_compiler(dialect, None).get_column_default_string(col)


def test_boolean_server_defaults_are_valid_postgres_literals():
    bad = []
    checked = 0
    for path in sorted(VERSIONS.glob("*.py")):
        for col in _boolean_columns_added_by(path):
            checked += 1
            rendered = _pg_default(col)
            if not _PG_BOOL_DEFAULT.match(rendered or ""):
                bad.append(f"{path.name}: {col.name} DEFAULT {rendered}")
    assert checked > 0, "found no Boolean columns with defaults; the scan is broken"
    assert not bad, "Boolean defaults PostgreSQL rejects:\n" + "\n".join(bad)
