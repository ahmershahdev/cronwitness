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


def test_spring_forward_does_not_create_a_nonexistent_wall_time() -> None:
    start = datetime(2026, 3, 8, 6, tzinfo=UTC)
    end = start.replace(hour=9)
    assert expected_times("30 2 * * *", start, end, time_zone="America/New_York") == []


def test_fall_back_runs_both_occurrences_of_a_repeated_wall_time() -> None:
    start = datetime(2026, 11, 1, 5, tzinfo=UTC)
    end = start.replace(hour=7)
    assert expected_times("30 1 * * *", start, end, time_zone="America/New_York") == [
        start.replace(minute=30),
        start.replace(hour=6, minute=30),
    ]


def test_fall_back_checks_a_window_across_the_local_clock_reversal() -> None:
    start = datetime(2026, 11, 1, 5, 45, tzinfo=UTC)
    end = start.replace(hour=6, minute=15)
    assert expected_times("*/10 1 * * *", start, end, time_zone="America/New_York") == [
        start.replace(minute=50),
        start.replace(hour=6, minute=0),
        start.replace(hour=6, minute=10),
    ]
