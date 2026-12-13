from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal, NotRequired, TypedDict

from cronwitness.operator.schedules import expected_times

type Problem = Literal["Missed", "Late", "Overlapping", "Stuck", "Skipped"]


@dataclass(frozen=True)
class SchedulePolicy:
    key: str
    expression: str
    time_zone: str
    suspended: bool
    concurrency: str
    starting_deadline: int
    late_after: int
    stuck_after: int


@dataclass(frozen=True)
class ScheduledJob:
    name: str
    scheduled: datetime
    created: datetime
    finished: datetime | None = None

    def running_at(self, moment: datetime) -> bool:
        return self.created <= moment and (self.finished is None or moment < self.finished)


class Finding(TypedDict):
    type: Problem
    scheduledAt: str
    reason: str
    jobName: NotRequired[str]


class ScheduleStatus(TypedDict):
    policy: str
    observedAt: str
    pending: list[str]
    findings: list[Finding]


def finding(
    problem: Problem, when: datetime, reason: str, job: ScheduledJob | None = None
) -> Finding:
    result = Finding(type=problem, scheduledAt=when.isoformat(), reason=reason)
    if job is not None:
        result["jobName"] = job.name
    return result


def classify_slot(
    moment: datetime,
    job: ScheduledJob | None,
    jobs: list[ScheduledJob],
    policy: SchedulePolicy,
    now: datetime,
) -> tuple[bool, list[Finding]]:
    if job is not None:
        problems = []
        delay = (job.created - moment).total_seconds()
        if delay > policy.late_after:
            problems.append(
                finding("Late", moment, f"Job was created {delay:g}s after its schedule", job)
            )
        if any(other != job and other.running_at(job.created) for other in jobs):
            problems.append(
                finding(
                    "Overlapping",
                    moment,
                    f"Another Job was active at creation under {policy.concurrency}",
                    job,
                )
            )
        return True, problems

    wait = max(policy.late_after, policy.starting_deadline)
    if now - moment < timedelta(seconds=wait):
        return False, []
    if policy.concurrency == "Forbid" and any(
        other.scheduled < moment and other.running_at(moment) for other in jobs
    ):
        return True, [
            finding("Skipped", moment, "Forbid policy blocked scheduling while an earlier Job ran")
        ]
    return True, [finding("Missed", moment, f"No Job was observed within {wait}s of its schedule")]


def inspect_schedule(
    policy: SchedulePolicy,
    jobs: list[ScheduledJob],
    since: datetime,
    now: datetime,
    previous: ScheduleStatus | None = None,
) -> ScheduleStatus:
    cutoff = now - timedelta(days=1)
    after = max(since, cutoff)
    pending: set[datetime] = set()
    previous_findings = previous["findings"] if previous else []
    if previous:
        if previous["policy"] == policy.key:
            after = max(after, datetime.fromisoformat(previous["observedAt"]))
            pending.update(
                moment
                for value in previous["pending"]
                if (moment := datetime.fromisoformat(value)) >= cutoff
            )
        else:
            after = now
    if policy.suspended:
        pending.clear()
    else:
        pending.update(expected_times(policy.expression, after, now, time_zone=policy.time_zone))

    by_slot = {
        job.scheduled: job for job in sorted(jobs, key=lambda job: job.created, reverse=True)
    }
    findings = {
        (item["type"], item["scheduledAt"], item.get("jobName")): item for item in previous_findings
    }
    pending.update(
        moment
        for item in previous_findings
        if item["type"] == "Missed"
        and (moment := datetime.fromisoformat(item["scheduledAt"])) in by_slot
    )
    remaining = []
    for moment in sorted(pending):
        resolved, problems = classify_slot(moment, by_slot.get(moment), jobs, policy, now)
        if not resolved:
            remaining.append(moment.isoformat())
        for item in problems:
            findings[(item["type"], item["scheduledAt"], item.get("jobName"))] = item

    for job in jobs:
        if job.finished is None and now - job.created >= timedelta(seconds=policy.stuck_after):
            item = finding(
                "Stuck",
                job.scheduled,
                f"Job is still active {policy.stuck_after}s after creation",
                job,
            )
            findings[("Stuck", item["scheduledAt"], job.name)] = item

    return ScheduleStatus(
        policy=policy.key,
        observedAt=max(after, now.replace(second=0, microsecond=0)).isoformat(),
        pending=remaining[-100:],
        findings=sorted(findings.values(), key=lambda item: item["scheduledAt"])[-32:],
    )
