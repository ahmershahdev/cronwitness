from asyncio import run
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest
from botocore.exceptions import ClientError

from cronwitness.checks.base import CheckContext, run_check
from cronwitness.checks.object_storage import object_storage

NOW = datetime(2026, 12, 13, tzinfo=UTC)
CONFIG = {"bucket": "exports", "key": "nightly.csv", "maxAgeSeconds": 60}


@pytest.fixture
def head_object(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    session = MagicMock()
    client = session.create_client.return_value.__aenter__.return_value
    head = AsyncMock()
    client.head_object = head
    monkeypatch.setattr("cronwitness.checks.object_storage.get_session", lambda: session)
    return head


@pytest.mark.parametrize(
    ("size", "age", "verdict"),
    [(100, 40, "Confirmed"), (0, 40, "Contradicted"), (100, 61, "Contradicted")],
)
def test_checks_size_and_age(head_object: AsyncMock, size: int, age: int, verdict: str) -> None:
    head_object.return_value = {
        "ContentLength": size,
        "LastModified": NOW - timedelta(seconds=age),
    }
    result = run(run_check(object_storage, CONFIG, CheckContext(NOW, 1)))
    assert result.verdict == verdict
    assert result.measurements["exists"] is True
    assert result.measurements["sizeBytes"] == size
    assert result.measurements["ageSeconds"] == age
    head_object.assert_awaited_once_with(Bucket="exports", Key="nightly.csv")


@pytest.mark.parametrize(("status", "verdict"), [(404, "Contradicted"), (403, "Unverified")])
def test_missing_and_inaccessible_objects_are_distinct(
    head_object: AsyncMock, status: int, verdict: str
) -> None:
    head_object.side_effect = ClientError(
        {"Error": {"Code": str(status)}, "ResponseMetadata": {"HTTPStatusCode": status}},
        "HeadObject",
    )
    result = run(run_check(object_storage, CONFIG, CheckContext(NOW, 1)))
    assert result.verdict == verdict
    assert result.measurements.get("exists") is (False if status == 404 else None)
