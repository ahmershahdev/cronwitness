import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from cronwitness.checks.base import CheckContext, Observation
from cronwitness.operator.runs import Run
from cronwitness.operator.verification import CHECKS, verify_runs

NOW = datetime(2026, 12, 13, tzinfo=UTC)


def make_run(uid: str, finished: datetime) -> Run:
    return Run(
        jobUid=uid,
        jobName=uid,
        cronJobUid="cron",
        startedAt=None,
        finishedAt=finished.isoformat(),
        kubernetesOutcome="Complete",
    )


def test_verifies_latest_after_grace_and_preserves_result(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = 0

    async def observe(config: object, context: CheckContext) -> Observation:
        nonlocal calls
        calls += 1
        return Observation({"sizeBytes": 0}, ("Object is empty",))

    monkeypatch.setitem(CHECKS, "fixture", observe)
    spec = {
        "gracePeriodSeconds": 5,
        "expectations": [{"name": "output", "type": "fixture", "config": {}}],
    }
    runs = [make_run("old", NOW - timedelta(minutes=1)), make_run("new", NOW)]
    waiting = asyncio.run(verify_runs(runs, "cron", spec, NOW))
    assert waiting[0]["verdict"] == "Unverified"
    assert "verdict" not in waiting[1]
    assert calls == 0

    verified = asyncio.run(verify_runs(waiting, "cron", spec, NOW + timedelta(seconds=5)))
    assert verified[1]["verdict"] == "Contradicted"
    assert verified[1]["kubernetesOutcome"] == "Complete"
    assert verified[1]["checks"][0]["measurements"] == {"sizeBytes": 0}
    assert asyncio.run(verify_runs(verified, "cron", spec, NOW)) == verified
    assert calls == 1
