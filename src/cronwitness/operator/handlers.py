import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import cast

import kopf
from kubernetes import client, config
from kubernetes.client.exceptions import ApiException
from kubernetes.config.config_exception import ConfigException

from cronwitness.operator.runs import Job, Run, run_history
from cronwitness.operator.verification import verify_runs

GROUP = "cronwitness.ahmershah.dev"
VERSION = "v1alpha1"
PLURAL = "witnesses"


@kopf.on.startup()
def configure(memo: kopf.Memo, **_: object) -> None:
    configuration = client.Configuration()
    try:
        config.load_incluster_config(client_configuration=configuration)
    except ConfigException:
        config.load_kube_config(client_configuration=configuration)
    memo.batch = client.BatchV1Api(client.ApiClient(configuration))


def list_jobs(batch: client.BatchV1Api, namespace: str) -> Iterator[Job]:
    token = ""
    while True:
        page = batch.list_namespaced_job(
            namespace, limit=500, _continue=token or None, _request_timeout=15
        )
        for item in page.items:
            yield Job.model_validate(batch.api_client.sanitize_for_serialization(item))
        token = page.metadata._continue or "" if page.metadata else ""
        if not token:
            return


@kopf.timer(GROUP, VERSION, PLURAL, interval=10)
def detect_runs(
    body: kopf.Body,
    spec: kopf.Spec,
    status: kopf.Status,
    namespace: str | None,
    memo: kopf.Memo,
    patch: kopf.Patch,
    **_: object,
) -> None:
    if namespace is None:
        return
    batch: client.BatchV1Api = memo.batch
    try:
        cron_job = batch.read_namespaced_cron_job(
            spec["cronJobName"], namespace, _request_timeout=15
        )
    except ApiException as error:
        if error.status == 404:
            return
        raise

    previous = cast(list[Run], status.get("runs", []))
    cron_job_uid = cron_job.metadata.uid
    runs = run_history(list_jobs(batch, namespace), cron_job_uid, previous)
    runs = asyncio.run(
        verify_runs(runs, cron_job_uid, spec, datetime.now(UTC)),
        loop_factory=asyncio.SelectorEventLoop,
    )
    if runs != previous:
        patch.status["runs"] = runs
    reported = {run["jobUid"] for run in previous if "verdict" in run}
    for run in runs:
        if (verdict := run.get("verdict")) and run["jobUid"] not in reported:
            kopf.event(
                body,
                type="Normal" if verdict == "Confirmed" else "Warning",
                reason=verdict,
                message=f"Job {run['jobName']} completed with output verdict {verdict}",
            )
