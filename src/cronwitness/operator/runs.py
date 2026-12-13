from collections.abc import Iterable, Sequence
from datetime import UTC
from typing import Literal, NotRequired, TypedDict

from pydantic import AwareDatetime, BaseModel, Field

from cronwitness.checks.base import Measurement, Verdict


class Owner(BaseModel):
    uid: str
    kind: str
    api_version: str = Field(alias="apiVersion")
    controller: bool = False


class JobMetadata(BaseModel):
    uid: str
    name: str
    owners: list[Owner] = Field(default_factory=list, alias="ownerReferences")
    created_at: AwareDatetime | None = Field(default=None, alias="creationTimestamp")
    annotations: dict[str, str] = Field(default_factory=dict)


class JobCondition(BaseModel):
    type: str
    status: str
    changed_at: AwareDatetime | None = Field(default=None, alias="lastTransitionTime")


class JobStatus(BaseModel):
    conditions: list[JobCondition] = Field(default_factory=list)
    started_at: AwareDatetime | None = Field(default=None, alias="startTime")


class Job(BaseModel):
    metadata: JobMetadata
    status: JobStatus = Field(default_factory=JobStatus)


class NamedCheckResult(TypedDict):
    name: str
    verdict: Verdict
    reason: str
    measurements: dict[str, Measurement]


class Baseline(TypedDict):
    samples: int
    median: float
    medianAbsoluteDeviation: float


class Anomaly(TypedDict):
    metric: str
    observed: float
    expectedMin: float
    expectedMax: float


class Run(TypedDict):
    jobName: str
    jobUid: str
    cronJobUid: str
    startedAt: str | None
    finishedAt: str
    kubernetesOutcome: Literal["Complete", "Failed"]
    verdict: NotRequired[Verdict]
    checks: NotRequired[list[NamedCheckResult]]
    verificationNote: NotRequired[str]
    witnessGeneration: NotRequired[int]
    baselines: NotRequired[dict[str, Baseline]]
    anomalies: NotRequired[list[Anomaly]]


def owned_by(job: Job, cron_job_uid: str) -> bool:
    return any(
        owner.controller
        and owner.kind == "CronJob"
        and owner.api_version == "batch/v1"
        and owner.uid == cron_job_uid
        for owner in job.metadata.owners
    )


def finished_run(job: Job, cron_job_uid: str) -> Run | None:
    if not owned_by(job, cron_job_uid):
        return None

    for condition in job.status.conditions:
        if (
            condition.status == "True"
            and condition.type in {"Complete", "Failed"}
            and condition.changed_at is not None
        ):
            started_at = job.status.started_at
            return Run(
                jobName=job.metadata.name,
                jobUid=job.metadata.uid,
                cronJobUid=cron_job_uid,
                startedAt=started_at.astimezone(UTC).isoformat() if started_at else None,
                finishedAt=condition.changed_at.astimezone(UTC).isoformat(timespec="microseconds"),
                kubernetesOutcome="Complete" if condition.type == "Complete" else "Failed",
            )
    return None


def run_history(jobs: Iterable[Job], cron_job_uid: str, previous: Sequence[Run]) -> list[Run]:
    runs = {run["jobUid"]: run for run in previous}
    for job in jobs:
        if job.metadata.uid not in runs and (run := finished_run(job, cron_job_uid)) is not None:
            runs[run["jobUid"]] = run
    return sorted(runs.values(), key=lambda run: (run["finishedAt"], run["jobUid"]))[-32:]
