from asyncio import run
from datetime import UTC, datetime
from ssl import CERT_REQUIRED
from unittest.mock import AsyncMock, MagicMock, call

import pytest
from pydantic import SecretStr

from cronwitness.checks.base import CheckContext, run_check
from cronwitness.checks.mysql import mysql


def test_mysql_uses_read_only_tls_and_quotes_identifiers(monkeypatch: pytest.MonkeyPatch) -> None:
    cursor = AsyncMock()
    now = datetime(2026, 12, 13, tzinfo=UTC)
    cursor.fetchone.return_value = (2, now.replace(tzinfo=None))
    connection = MagicMock()
    connection.cursor.return_value.__aenter__.return_value = cursor
    connect = MagicMock()
    connect.return_value.__aenter__.return_value = connection
    monkeypatch.setattr("cronwitness.checks.mysql.connect", connect)

    result = run(
        run_check(
            mysql,
            {"table": "nightly`export", "timestampColumn": "created_at", "maxAgeSeconds": 60},
            CheckContext(now, 2, SecretStr("mysql://reader@example.test/exports")),
        )
    )

    assert result.verdict == "Confirmed"
    assert result.measurements["rowCount"] == 2
    assert result.measurements["newestAgeSeconds"] == 0
    tls = connect.call_args.kwargs["ssl"]
    assert tls.check_hostname and tls.verify_mode == CERT_REQUIRED
    cursor.execute.assert_has_awaits(
        [
            call("SET time_zone = '+00:00'"),
            call("START TRANSACTION READ ONLY"),
            call("SELECT COUNT(*), MAX(`created_at`) FROM `nightly``export`"),
        ]
    )
