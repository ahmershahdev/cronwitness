from dataclasses import replace
from datetime import UTC, datetime, timedelta
from json import dumps, loads
from typing import cast

from cronwitness.operator.schedule_health import (
    ScheduledJob,
    SchedulePolicy,
    ScheduleStatus,
    inspect_schedule,
)

FIRST = datetime(2026, 12, 13, 2, tzinfo=UTC)
SECOND = FIRST + timedelta(minutes=2)
POLICY = SchedulePolicy("initial", "*/2 * * * *", "UTC", False, "Allow", 0, 30, 180)


def test_reports_missed_only_after_the_starting_deadline() -> None:
    policy = replace(POLICY, starting_deadline=60)
    pending = inspect_schedule(policy, [], FIRST - timedelta(seconds=1), FIRST)
    assert pending["pending"] == [FIRST.isoformat()]
    missed = inspect_schedule(policy, [], FIRST, FIRST + timedelta(seconds=60), pending)
    assert missed["pending"] == []
    assert missed["findings"] == [
        {
            "type": "Missed",
            "scheduledAt": FIRST.isoformat(),
            "reason": "No Job was observed within 60s of its schedule",
        }
    ]


def test_reports_late_overlapping_and_stuck_jobs() -> None:
    earlier = ScheduledJob("earlier", FIRST, FIRST)
    late = ScheduledJob("late", SECOND, SECOND + timedelta(seconds=40))
    result = inspect_schedule(POLICY, [earlier, late], FIRST, SECOND + timedelta(seconds=70))
    assert {item["type"] for item in result["findings"]} == {"Late", "Overlapping", "Stuck"}
    assert sum(item.get("jobName") == "late" for item in result["findings"]) == 2


def test_records_late_arrival_after_a_missed_slot() -> None:
    before = FIRST - timedelta(seconds=1)
    missed = inspect_schedule(POLICY, [], before, FIRST + timedelta(seconds=30))
    late = ScheduledJob("late", FIRST, FIRST + timedelta(seconds=45))
    result = inspect_schedule(POLICY, [late], before, FIRST + timedelta(seconds=50), missed)
    assert [item["type"] for item in result["findings"]] == ["Missed", "Late"]


def test_forbid_accounts_for_an_earlier_active_job() -> None:
    policy = replace(POLICY, concurrency="Forbid")
    earlier = ScheduledJob("earlier", FIRST, FIRST)
    result = inspect_schedule(policy, [earlier], FIRST, SECOND + timedelta(seconds=30))
    assert [item["type"] for item in result["findings"]] == ["Skipped"]


def test_schedule_edits_discard_pending_slots() -> None:
    pending = inspect_schedule(POLICY, [], FIRST - timedelta(seconds=1), FIRST)
    updated = replace(POLICY, key="updated", suspended=True)
    result = inspect_schedule(updated, [], FIRST, SECOND, pending)
    assert result["pending"] == []
    assert result["findings"] == []


def test_replays_schedule_after_controller_downtime() -> None:
    since = FIRST + timedelta(seconds=10)
    before = inspect_schedule(POLICY, [], since, FIRST + timedelta(minutes=1))
    persisted = cast(ScheduleStatus, loads(dumps(before)))
    job = ScheduledJob(
        "finished-while-offline",
        SECOND,
        SECOND + timedelta(seconds=3),
        SECOND + timedelta(seconds=20),
    )
    restarted_at = FIRST + timedelta(minutes=8, seconds=45)
    restarted = inspect_schedule(POLICY, [job], since, restarted_at, persisted)

    assert [item["type"] for item in restarted["findings"]] == ["Missed"] * 3
    assert [item["scheduledAt"] for item in restarted["findings"]] == [
        (FIRST + timedelta(minutes=minute)).isoformat() for minute in (4, 6, 8)
    ]
    unchanged = inspect_schedule(
        POLICY, [job], since, restarted_at + timedelta(seconds=5), restarted
    )
    assert restarted["findings"] == unchanged["findings"]
