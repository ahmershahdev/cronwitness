from collections import defaultdict
from collections.abc import Iterable
from datetime import datetime
from math import isfinite
from statistics import median

from cronwitness.operator.runs import Baseline, Run

HISTORY_LIMIT = 20


def measurements(run: Run, *, include_checks: bool = True) -> dict[str, float]:
    values = {}
    if started := run["startedAt"]:
        duration = (
            datetime.fromisoformat(run["finishedAt"]) - datetime.fromisoformat(started)
        ).total_seconds()
        if duration >= 0:
            values["durationSeconds"] = duration
    if include_checks:
        for check in run.get("checks", []):
            for name, value in check["measurements"].items():
                if (
                    isinstance(value, (float, int))
                    and not isinstance(value, bool)
                    and isfinite(value)
                ):
                    values[f"{check['name']}.{name}"] = float(value)
    return values


def calculate_baselines(
    current: Run, history: Iterable[Run], generation: int
) -> dict[str, Baseline]:
    target_end = datetime.fromisoformat(current["finishedAt"])
    preceding = sorted(
        (
            run
            for run in history
            if run["cronJobUid"] == current["cronJobUid"]
            and run["jobUid"] != current["jobUid"]
            and run["kubernetesOutcome"] == "Complete"
            and run.get("verdict") == "Confirmed"
            and datetime.fromisoformat(run["finishedAt"]) < target_end
        ),
        key=lambda run: datetime.fromisoformat(run["finishedAt"]),
        reverse=True,
    )[:HISTORY_LIMIT]
    available: dict[str, list[float]] = defaultdict(list)
    for run in preceding:
        for name, value in measurements(
            run, include_checks=run.get("witnessGeneration", 1) == generation
        ).items():
            available[name].append(value)

    baselines = {}
    for name, values in available.items():
        midpoint = median(values)
        baselines[name] = Baseline(
            samples=len(values),
            median=midpoint,
            medianAbsoluteDeviation=median(abs(value - midpoint) for value in values),
        )
    return baselines
