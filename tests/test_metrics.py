from prometheus_client import CollectorRegistry

from cronwitness.operator.metrics import RunMetrics
from cronwitness.operator.runs import Run
from cronwitness.operator.schedule_health import ScheduleStatus


def test_exports_current_witness_metrics_and_removes_deleted_series() -> None:
    registry = CollectorRegistry()
    metrics = RunMetrics(registry)
    run = Run(
        jobName="export",
        jobUid="job",
        cronJobUid="cron",
        startedAt="2026-12-13T04:00:00Z",
        finishedAt="2026-12-13T04:01:00Z",
        kubernetesOutcome="Complete",
        verdict="Contradicted",
    )
    schedule = ScheduleStatus(
        policy="cron",
        observedAt="2026-12-13T04:05:00Z",
        pending=[],
        findings=[{"type": "Missed", "scheduledAt": "2026-12-13T04:04:00Z", "reason": "No Job"}],
    )
    labels = {"namespace": "exports", "witness": "daily"}
    metrics.observe("exports", "daily", [run], schedule)
    assert (
        registry.get_sample_value(
            "cronwitness_latest_verdict", {**labels, "verdict": "Contradicted"}
        )
        == 1
    )
    assert registry.get_sample_value("cronwitness_last_verified_run_duration_seconds", labels) == 60
    assert (
        registry.get_sample_value(
            "cronwitness_latest_schedule_issue_timestamp_seconds", {**labels, "problem": "Missed"}
        )
        is not None
    )

    run["verdict"] = "Confirmed"
    metrics.observe("exports", "daily", [run], None)
    assert (
        registry.get_sample_value("cronwitness_latest_verdict", {**labels, "verdict": "Confirmed"})
        == 1
    )
    assert (
        registry.get_sample_value(
            "cronwitness_latest_verdict", {**labels, "verdict": "Contradicted"}
        )
        == 0
    )
    metrics.remove("exports", "daily")
    assert (
        registry.get_sample_value("cronwitness_last_verified_run_duration_seconds", labels) is None
    )
