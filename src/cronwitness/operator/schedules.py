from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from croniter import CroniterBadDateError, croniter


def expected_times(
    schedule: str,
    after: datetime,
    through: datetime,
    *,
    time_zone: str = "UTC",
    suspended: bool = False,
) -> list[datetime]:
    """Return UTC schedule occurrences in (after, through]."""
    if after.utcoffset() is None or through.utcoffset() is None:
        raise ValueError("Schedule boundaries must include a time zone")
    after, through = after.astimezone(UTC), through.astimezone(UTC)
    if suspended or after >= through:
        return []

    zone = ZoneInfo(time_zone)
    # Iterate wall times, then round-trip each fold to exclude times skipped by offset changes.
    padding = timedelta(days=1) if time_zone != "UTC" else timedelta()
    wall_stop = through.replace(tzinfo=None) + padding
    iterator = croniter(schedule, after.replace(tzinfo=None) - padding)
    expected = set()
    while True:
        try:
            wall_time = iterator.get_next(datetime)
        except CroniterBadDateError:
            break
        if wall_time > wall_stop:
            break
        for fold in (0, 1):
            scheduled = wall_time.replace(tzinfo=zone, fold=fold).astimezone(UTC)
            if (
                after < scheduled <= through
                and scheduled.astimezone(zone).replace(tzinfo=None) == wall_time
            ):
                expected.add(scheduled)
    return sorted(expected)
