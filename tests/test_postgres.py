from asyncio import run
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic import SecretStr

from cronwitness.checks.base import CheckContext, run_check
from cronwitness.checks.postgres import postgres

NOW = datetime(2026, 12, 13, tzinfo=UTC)


@pytest.fixture
def database(monkeypatch: pytest.MonkeyPatch) -> tuple[AsyncMock, AsyncMock]:
    cursor = AsyncMock()
    connection = AsyncMock()
    connection.__aenter__.return_value = connection
    connection.cursor = MagicMock()
    connection.cursor.return_value.__aenter__.return_value = cursor
    connect = AsyncMock(return_value=connection)
    monkeypatch.setattr("cronwitness.checks.postgres.AsyncConnection.connect", connect)
    return connect, cursor


@pytest.mark.parametrize(
    ("count", "age", "verdict"),
    [(3, 59, "Confirmed"), (0, None, "Contradicted"), (1, 61, "Contradicted")],
)
def test_checks_row_count_and_freshness(
    database: tuple[AsyncMock, AsyncMock], count: int, age: int | None, verdict: str
) -> None:
    connect, cursor = database
    cursor.fetchone.return_value = (
        count,
        NOW - timedelta(seconds=age) if age is not None else None,
    )
    config = {"table": "nightly export", "timestampColumn": "created_at", "maxAgeSeconds": 60}
    context = CheckContext(NOW, 3, SecretStr("service=test"))

    result = run(run_check(postgres, config, context))

    assert result.verdict == verdict
    assert result.measurements["rowCount"] == count
    assert result.measurements.get("newestAgeSeconds") == age
    assert "default_transaction_read_only=on" in connect.call_args.kwargs["options"]
    assert "statement_timeout=3000" in connect.call_args.kwargs["options"]
    assert cursor.execute.call_args.args[0].as_string() == (
        'SELECT COUNT(*), MAX("created_at") FROM "public"."nightly export"'
    )


def test_invalid_configuration_never_connects(database: tuple[AsyncMock, AsyncMock]) -> None:
    connect, _ = database
    result = run(run_check(postgres, {"table": "t", "maxAgeSeconds": 60}, CheckContext(NOW, 1)))
    assert result.verdict == "Unverified"
    assert result.reason == "Invalid check configuration"
    connect.assert_not_awaited()
