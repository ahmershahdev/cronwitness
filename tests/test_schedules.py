from datetime import UTC, datetime

import pytest

from cronwitness.operator.schedules import expected_times


def test_uses_exclusive_start_and_inclusive_end() -> None:
    start = datetime(2026, 12, 13, 8, 0, tzinfo=UTC)
    end = start.replace(minute=20)
    assert expected_times("*/10 * * * *", start, end) == [start.replace(minute=10), end]


def test_interprets_schedule_in_the_cronjob_time_zone() -> None:
    start = datetime(2026, 12, 13, 18, tzinfo=UTC)
    end = start.replace(hour=20)
    assert expected_times("@daily", start, end, time_zone="Asia/Karachi") == [
        start.replace(hour=19)
    ]


def test_suspended_cronjob_has_no_expected_runs() -> None:
    start = datetime(2026, 12, 13, tzinfo=UTC)
    assert expected_times("* * * * *", start, start.replace(hour=1), suspended=True) == []


def test_rejects_local_boundaries_without_a_zone() -> None:
    start = datetime(2026, 12, 13)
    with pytest.raises(ValueError, match="time zone"):
        expected_times("* * * * *", start, start.replace(hour=1))
