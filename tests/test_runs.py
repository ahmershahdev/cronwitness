from copy import deepcopy
from typing import Any

import pytest

from cronwitness.operator.runs import Job, run_history


@pytest.fixture
def resource() -> dict[str, Any]:
    return {
        "metadata": {
            "uid": "job-1",
            "name": "export-1234",
            "ownerReferences": [
                {"kind": "CronJob", "apiVersion": "batch/v1", "uid": "cron-1", "controller": True}
            ],
        },
        "status": {
            "startTime": "2026-12-13T04:00:00Z",
            "conditions": [
                {"type": "Complete", "status": "True", "lastTransitionTime": "2026-12-13T04:01:00Z"}
            ],
        },
    }


def test_recovers_finished_jobs_and_deduplicates_against_status(resource: dict[str, Any]) -> None:
    old_job = Job.model_validate(resource)
    previous = run_history([old_job], "cron-1", [])
    assert previous == [
        {
            "jobUid": "job-1",
            "jobName": "export-1234",
            "cronJobUid": "cron-1",
            "startedAt": "2026-12-13T04:00:00+00:00",
            "finishedAt": "2026-12-13T04:01:00.000000+00:00",
            "kubernetesOutcome": "Complete",
        }
    ]
    next_resource = deepcopy(resource)
    next_resource["metadata"]["uid"] = "job-2"
    next_resource["status"]["conditions"][0] = {
        "type": "Failed",
        "status": "True",
        "lastTransitionTime": "2026-12-13T05:01:00Z",
    }
    next_job = Job.model_validate(next_resource)
    updated = run_history([next_job, old_job], "cron-1", previous)
    assert [run["jobUid"] for run in updated] == ["job-1", "job-2"]
    assert updated[-1]["kubernetesOutcome"] == "Failed"
    assert run_history([], "cron-1", updated) == updated


def test_ignores_jobs_from_replaced_cronjobs(resource: dict[str, Any]) -> None:
    assert run_history([Job.model_validate(resource)], "cron-2", []) == []


@pytest.mark.parametrize(
    ("condition", "status"), [("SuccessCriteriaMet", "True"), ("Failed", "False")]
)
def test_ignores_nonterminal_conditions(
    resource: dict[str, Any], condition: str, status: str
) -> None:
    resource["status"]["conditions"][0].update(type=condition, status=status)
    assert run_history([Job.model_validate(resource)], "cron-1", []) == []
