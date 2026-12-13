from datetime import datetime

from prometheus_client import CollectorRegistry, Gauge

from cronwitness.operator.runs import Run
from cronwitness.operator.schedule_health import ScheduleStatus
from cronwitness.verdicts.baselines import measurements

VERDICTS = ("Confirmed", "Doubtful", "Contradicted", "Unverified")
PROBLEMS = ("Missed", "Late", "Overlapping", "Stuck", "Skipped")
IDENTITY_LABELS = ("namespace", "witness")


class RunMetrics:
    def __init__(self, registry: CollectorRegistry) -> None:
        self.verdict = Gauge(
            "cronwitness_latest_verdict",
            "Latest recorded output verdict",
            (*IDENTITY_LABELS, "verdict"),
            registry=registry,
        )
        self.finished = Gauge(
            "cronwitness_last_verified_run_timestamp_seconds",
            "Unix timestamp of the latest run with a verdict",
            IDENTITY_LABELS,
            registry=registry,
        )
        self.duration = Gauge(
            "cronwitness_last_verified_run_duration_seconds",
            "Duration of the latest run with a verdict",
            IDENTITY_LABELS,
            registry=registry,
        )
        self.schedule = Gauge(
            "cronwitness_latest_schedule_issue_timestamp_seconds",
            "Scheduled time of the latest observed schedule issue",
            (*IDENTITY_LABELS, "problem"),
            registry=registry,
        )

    def observe(
        self,
        namespace: str,
        name: str,
        runs: list[Run],
        schedule: ScheduleStatus | None,
    ) -> None:
        latest = next((run for run in reversed(runs) if "verdict" in run), None)
        verdict = latest.get("verdict") if latest else None
        for value in VERDICTS:
            self.verdict.labels(namespace, name, value).set(float(verdict == value))
        if latest:
            self.finished.labels(namespace, name).set(
                datetime.fromisoformat(latest["finishedAt"]).timestamp()
            )
            duration = measurements(latest, include_checks=False).get("durationSeconds")
            if duration is not None:
                self.duration.labels(namespace, name).set(duration)
            else:
                self.duration.remove(namespace, name)
        else:
            self.finished.remove(namespace, name)
            self.duration.remove(namespace, name)

        issues = {}
        if schedule:
            for issue in schedule["findings"]:
                issues[issue["type"]] = datetime.fromisoformat(issue["scheduledAt"]).timestamp()
        for problem in PROBLEMS:
            if problem in issues:
                self.schedule.labels(namespace, name, problem).set(issues[problem])
            else:
                self.schedule.remove(namespace, name, problem)

    def remove(self, namespace: str, name: str) -> None:
        for verdict in VERDICTS:
            self.verdict.remove(namespace, name, verdict)
        for problem in PROBLEMS:
            self.schedule.remove(namespace, name, problem)
        self.finished.remove(namespace, name)
        self.duration.remove(namespace, name)
