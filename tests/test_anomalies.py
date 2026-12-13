import pytest

from cronwitness.operator.runs import Run
from cronwitness.verdicts.anomalies import with_anomaly_verdict


def make_run(rows: int, samples: int, deviation: float = 0) -> Run:
    return Run(
        jobName="job",
        jobUid="1",
        cronJobUid="cron",
        startedAt=None,
        finishedAt="2026-12-13T12:00:00+00:00",
        kubernetesOutcome="Complete",
        verdict="Confirmed",
        checks=[
            {
                "name": "export",
                "verdict": "Confirmed",
                "reason": "Expected output",
                "measurements": {"rowCount": rows},
            }
        ],
        baselines={
            "export.rowCount": {
                "samples": samples,
                "median": 100,
                "medianAbsoluteDeviation": deviation,
            }
        },
    )


@pytest.mark.parametrize(("rows", "samples", "deviation"), [(20, 4, 0), (90, 5, 0), (75, 5, 9)])
def test_keeps_confirmed_verdict_when_history_or_deviation_is_insufficient(
    rows: int, samples: int, deviation: float
) -> None:
    run = make_run(rows, samples, deviation)
    assert with_anomaly_verdict(run) == run


def test_doubtful_verdict_reports_observed_value_and_expected_range() -> None:
    run = make_run(10, 5)
    assessed = with_anomaly_verdict(run)
    assert assessed["verdict"] == "Doubtful"
    assert assessed["anomalies"] == [
        {"metric": "export.rowCount", "observed": 10, "expectedMin": 90, "expectedMax": 110}
    ]
    assert assessed["baselines"] == run["baselines"]
    assert run["verdict"] == "Confirmed"


def test_never_replaces_a_contradicted_verdict() -> None:
    run = make_run(0, 20)
    run["verdict"] = "Contradicted"
    assert with_anomaly_verdict(run) == run
