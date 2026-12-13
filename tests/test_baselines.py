from datetime import UTC, datetime, timedelta

from cronwitness.operator.runs import Run
from cronwitness.verdicts.baselines import calculate_baselines

FIRST = datetime(2026, 12, 13, tzinfo=UTC)


def make_run(index: int, rows: int) -> Run:
    finished = FIRST + timedelta(minutes=index)
    return Run(
        jobName=f"job-{index}",
        jobUid=str(index),
        cronJobUid="cron",
        startedAt=(finished - timedelta(seconds=rows)).isoformat(),
        finishedAt=finished.isoformat(),
        kubernetesOutcome="Complete",
        verdict="Confirmed",
        checks=[
            {
                "name": "export",
                "verdict": "Confirmed",
                "reason": "Expected output",
                "measurements": {"rowCount": rows, "exists": True, "label": "fixture"},
            }
        ],
    )


def test_baselines_use_preceding_confirmed_runs_and_report_median_and_spread() -> None:
    good = [make_run(1, 8), make_run(2, 10), make_run(3, 15)]
    failed = make_run(4, 2)
    failed["verdict"] = "Contradicted"
    other_job = make_run(5, 100)
    other_job["cronJobUid"] = "unrelated"
    current = make_run(6, 2)
    future = make_run(7, 12)

    baselines = calculate_baselines(current, [*good, failed, other_job, current, future], 1)

    expected = {"samples": 3, "median": 10, "medianAbsoluteDeviation": 2}
    assert baselines == {"durationSeconds": expected, "export.rowCount": expected}


def test_configuration_change_resets_output_baseline() -> None:
    first = make_run(1, 8)
    latest = make_run(2, 10)
    assert set(calculate_baselines(latest, [first], 2)) == {"durationSeconds"}


def test_baseline_uses_at_most_twenty_preceding_runs() -> None:
    history = [make_run(value, value) for value in range(1, 26)]
    profile = calculate_baselines(make_run(26, 10), history, 1)
    assert profile["export.rowCount"] == {
        "samples": 20,
        "median": 15.5,
        "medianAbsoluteDeviation": 5,
    }
