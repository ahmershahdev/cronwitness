import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path

from pydantic import BaseModel, Field, TypeAdapter

from cronwitness.checks.base import Verdict
from cronwitness.checks.table_output import TableConfig, table_observation
from cronwitness.operator.runs import Run
from cronwitness.verdicts.anomalies import with_anomaly_verdict
from cronwitness.verdicts.baselines import calculate_baselines

ROOT = Path(__file__).resolve().parents[1]
FINISHED = datetime(2026, 12, 13, 12, tzinfo=UTC)
LABELS: tuple[Verdict, ...] = ("Confirmed", "Doubtful", "Contradicted", "Unverified")
BASELINE_ROWS = (996, 1000, 1004, 1002, 997, 995, 1003, 999, 1001, 998)
LIMITS = TableConfig.model_validate(
    {"table": "output", "timestampColumn": "created_at", "minRows": 100, "maxAgeSeconds": 180}
)


class Case(BaseModel):
    scenario: str
    label: Verdict
    rows: int | None
    durationSeconds: int
    ageSeconds: int | None
    historySamples: int = Field(ge=0, le=len(BASELINE_ROWS))


def observe(
    uid: str,
    finished: datetime,
    rows: int | None,
    age_seconds: int | None,
    duration: int,
) -> Run:
    run = Run(
        jobName=uid,
        jobUid=uid,
        cronJobUid="fixture",
        startedAt=(finished - timedelta(seconds=duration)).isoformat(),
        finishedAt=finished.isoformat(),
        kubernetesOutcome="Complete",
        verdict="Unverified",
    )
    if rows is not None:
        timestamp = finished - timedelta(seconds=age_seconds) if age_seconds is not None else None
        result = table_observation(LIMITS, finished, rows, timestamp)
        verdict: Verdict = "Contradicted" if result.violations else "Confirmed"
        run["verdict"] = verdict
        run["checks"] = [
            {
                "name": "export",
                "verdict": verdict,
                "reason": ". ".join(result.violations),
                "measurements": result.measurements,
            }
        ]
    return run


def predict(case: Case) -> Verdict:
    history = [
        observe(f"baseline-{index}", FINISHED - timedelta(hours=index + 1), count, 90, 60)
        for index, count in enumerate(BASELINE_ROWS[: case.historySamples])
    ]
    run = observe("case", FINISHED, case.rows, case.ageSeconds, case.durationSeconds)
    run["baselines"] = calculate_baselines(run, history, 1)
    return with_anomaly_verdict(run)["verdict"]


def report(cases: list[Case]) -> str:
    results = [(case, predict(case)) for case in cases]
    matrix = Counter((case.label, predicted) for case, predicted in results)
    matches = sum(matrix[(label, label)] for label in LABELS)
    lines = [
        "# Verdict accuracy on synthetic runs",
        "",
        "Each case replays a labelled PostgreSQL export with its own healthy history.",
        "The operator rules require at least 100 rows and a newest row at most 180 seconds old.",
        "All fixture Jobs complete successfully.",
        "",
        f"Verdicts matched **{matches} of {len(cases)} labels ({matches / len(cases):.0%})**.",
        "",
        "| Label | Confirmed | Doubtful | Contradicted | Unverified |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for label in LABELS:
        values = " | ".join(str(matrix[(label, predicted)]) for predicted in LABELS)
        lines.append(f"| {label} | {values} |")
    lines.extend(
        ["", "## Disagreements", "", "| Scenario | Label | Verdict |", "| --- | --- | --- |"]
    )
    for case, predicted in results:
        if case.label != predicted:
            lines.append(f"| {case.scenario} | {case.label} | {predicted} |")
    lines.extend(
        [
            "",
            "The approved workload changes fell outside their historical ranges.",
            "During a cold start the detector uses configured limits until five samples exist.",
            "",
            "Regenerate with `uv run python scripts/report_accuracy.py`.",
            "The [fixture labels](../tests/fixtures/labelled-runs.json) are checked in.",
            "",
        ]
    )
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the CronWitness fixture accuracy report")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    fixture = ROOT / "tests/fixtures/labelled-runs.json"
    cases = TypeAdapter(list[Case]).validate_json(fixture.read_bytes())
    path = ROOT / "docs/accuracy.md"
    rendered = report(cases)
    if args.check:
        if path.read_text(encoding="utf-8") != rendered:
            raise SystemExit("docs/accuracy.md is stale; regenerate the accuracy report")
    else:
        path.write_text(rendered, encoding="utf-8", newline="\n")
