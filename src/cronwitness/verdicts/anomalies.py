from cronwitness.operator.runs import Anomaly, Run
from cronwitness.verdicts.baselines import measurements

MINIMUM_SAMPLES = 5


def with_anomaly_verdict(run: Run) -> Run:
    if run.get("verdict") != "Confirmed":
        return run

    observed = measurements(run)
    anomalies = []
    for metric, baseline in sorted(run.get("baselines", {}).items()):
        if baseline["samples"] < MINIMUM_SAMPLES or metric not in observed:
            continue
        midpoint = baseline["median"]
        margin = max(3 * baseline["medianAbsoluteDeviation"], abs(midpoint) * 0.1, 1e-9)
        lower, upper = midpoint - margin, midpoint + margin
        if not lower <= observed[metric] <= upper:
            anomalies.append(
                Anomaly(
                    metric=metric, observed=observed[metric], expectedMin=lower, expectedMax=upper
                )
            )

    if not anomalies:
        return run
    assessed = run.copy()
    assessed["verdict"] = "Doubtful"
    assessed["anomalies"] = anomalies
    return assessed
