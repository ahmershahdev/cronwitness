import asyncio
import logging
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from functools import partial
from typing import cast
from zoneinfo import ZoneInfoNotFoundError

import kopf
from kubernetes import client, config
from kubernetes.client.exceptions import ApiException
from kubernetes.config.config_exception import ConfigException
from prometheus_client import CollectorRegistry, start_http_server
from pydantic import SecretStr

from cronwitness.operator.credentials import read_secret
from cronwitness.operator.metrics import RunMetrics
from cronwitness.operator.runs import Job, Run, finished_run, owned_by, run_history
from cronwitness.operator.schedule_health import (
    ScheduledJob,
    SchedulePolicy,
    ScheduleStatus,
    inspect_schedule,
)
from cronwitness.operator.verification import verify_runs
from cronwitness.operator.webhook import NotificationCursor, WebhookTarget, notify_change
from cronwitness.store.database import RunStore, WitnessIdentity, database_engine
from cronwitness.verdicts.anomalies import with_anomaly_verdict
from cronwitness.verdicts.baselines import HISTORY_LIMIT, calculate_baselines

GROUP = "cronwitness.ahmershah.dev"
VERSION = "v1alpha1"
PLURAL = "witnesses"


@kopf.on.startup()
def configure(memo: kopf.Memo, settings: kopf.OperatorSettings, **_: object) -> None:
    if os.environ.get("CRONWITNESS_STATIC_DISCOVERY") == "true":
        settings.scanning.disabled = True
    for name in (
        "aiobotocore",
        "asyncmy",
        "botocore",
        "httpx",
        "httpcore",
        "kubernetes.client",
        "psycopg",
    ):
        logging.getLogger(name).setLevel(logging.WARNING)
    configuration = client.Configuration()
    try:
        config.load_incluster_config(client_configuration=configuration)
    except ConfigException:
        config.load_kube_config(client_configuration=configuration)
    api = client.ApiClient(configuration)
    memo.batch = client.BatchV1Api(api)
    memo.core = client.CoreV1Api(api)
    store_dsn = os.environ.get("CRONWITNESS_STORE_DSN")
    memo.run_store = RunStore(database_engine(store_dsn)) if store_dsn else None
    memo.webhook = None
    if url := os.environ.get("CRONWITNESS_WEBHOOK_URL"):
        token = os.environ.get("CRONWITNESS_WEBHOOK_TOKEN")
        memo.webhook = WebhookTarget(url, SecretStr(token) if token else None)
    memo.metrics = None
    if metrics_port := os.environ.get("CRONWITNESS_METRICS_PORT"):
        registry = CollectorRegistry()
        memo.metrics = RunMetrics(registry)
        memo.metrics_endpoint = start_http_server(
            int(metrics_port),
            addr=os.environ.get("CRONWITNESS_METRICS_ADDR", "127.0.0.1"),
            registry=registry,
        )


@kopf.on.cleanup()
def close_services(memo: kopf.Memo, **_: object) -> None:
    store: RunStore | None = memo.get("run_store")
    if store is not None:
        store.engine.dispose()
    if endpoint := memo.get("metrics_endpoint"):
        server, thread = endpoint
        server.shutdown()
        server.server_close()
        thread.join()


@kopf.on.delete(GROUP, VERSION, PLURAL, optional=True)
def remove_metrics(namespace: str | None, name: str, memo: kopf.Memo, **_: object) -> None:
    metrics: RunMetrics | None = memo.metrics
    if metrics is not None and namespace is not None:
        metrics.remove(namespace, name)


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


def scheduled_jobs(jobs: list[Job], cron_uid: str) -> list[ScheduledJob]:
    scheduled = []
    for job in jobs:
        created = job.metadata.created_at
        stamp = job.metadata.annotations.get("batch.kubernetes.io/cronjob-scheduled-timestamp")
        if created is None or stamp is None or not owned_by(job, cron_uid):
            continue
        try:
            slot = datetime.fromisoformat(stamp)
        except ValueError:
            continue
        if slot.utcoffset() is None:
            continue
        run = finished_run(job, cron_uid)
        finished = datetime.fromisoformat(run["finishedAt"]) if run else None
        scheduled.append(ScheduledJob(job.metadata.name, slot.astimezone(UTC), created, finished))
    return scheduled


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
    witness = WitnessIdentity(body.meta["uid"], namespace, body.meta["name"], spec["cronJobName"])
    cron_job_uid = cron_job.metadata.uid
    now = datetime.now(UTC)
    jobs = list(list_jobs(batch, namespace))
    cron_spec = cron_job.spec
    zone = cron_spec.time_zone or os.environ.get("CRONWITNESS_DEFAULT_TIME_ZONE", "UTC")
    policy = SchedulePolicy(
        key=f"{cron_job_uid}:{cron_job.metadata.generation}:{body.meta.get('generation')}:{zone}",
        expression=cron_spec.schedule,
        time_zone=zone,
        suspended=bool(cron_spec.suspend),
        concurrency=cron_spec.concurrency_policy or "Allow",
        starting_deadline=cron_spec.starting_deadline_seconds or 0,
        late_after=spec.get("lateAfterSeconds", 60),
        stuck_after=spec.get("stuckAfterSeconds", 3600),
    )
    since = max(
        datetime.fromisoformat(body.meta["creationTimestamp"]),
        cron_job.metadata.creation_timestamp,
    )
    previous_schedule = cast(ScheduleStatus | None, status.get("schedule"))
    schedule = previous_schedule
    try:
        schedule = inspect_schedule(
            policy, scheduled_jobs(jobs, cron_job_uid), since, now, previous_schedule
        )
    except (ValueError, ZoneInfoNotFoundError):
        patch.status["scheduleError"] = "Could not interpret the CronJob schedule or time zone"
    else:
        if schedule != previous_schedule:
            patch.status["schedule"] = schedule
        if "scheduleError" in status:
            patch.status["scheduleError"] = None

    runs = run_history(jobs, cron_job_uid, previous)
    runs = asyncio.run(
        verify_runs(runs, cron_job_uid, spec, now, partial(read_secret, memo.core, namespace)),
        loop_factory=asyncio.SelectorEventLoop,
    )
    reported = {run["jobUid"] for run in previous if "verdict" in run}
    store: RunStore | None = memo.run_store
    if runs != previous:
        generation = int(body.meta.get("generation", 1))
        for index, run in enumerate(runs):
            if "checks" not in run or run["jobUid"] in reported:
                continue
            history = previous
            if store is not None:
                history = store.history(
                    body.meta["uid"],
                    limit=HISTORY_LIMIT,
                    cron_job_uid=cron_job_uid,
                    before=datetime.fromisoformat(run["finishedAt"]),
                    confirmed_only=True,
                )
            run["witnessGeneration"] = generation
            run["baselines"] = calculate_baselines(run, history, generation)
            runs[index] = with_anomaly_verdict(run)
        if store is not None:
            runs = store.save(witness, runs)
        patch.status["runs"] = runs
    metrics: RunMetrics | None = memo.metrics
    if metrics is not None:
        metrics.observe(namespace, body.meta["name"], runs, schedule)
    webhook: WebhookTarget | None = memo.webhook
    if webhook is not None:
        cursor = cast(NotificationCursor | None, status.get("notificationCursor"))
        delivered, delivery_error = notify_change(webhook, witness, runs, cursor)
        if delivered != cursor:
            patch.status["notificationCursor"] = delivered
        if delivery_error != status.get("notificationError"):
            patch.status["notificationError"] = delivery_error
    for run in runs:
        if (verdict := run.get("verdict")) and run["jobUid"] not in reported:
            message = f"Job {run['jobName']} completed with output verdict {verdict}"
            if anomalies := run.get("anomalies"):
                first = anomalies[0]
                message += (
                    f". {first['metric']} was {first['observed']:g}, expected "
                    f"{first['expectedMin']:g} to {first['expectedMax']:g}"
                )
            kopf.event(
                body,
                type="Normal" if verdict == "Confirmed" else "Warning",
                reason=verdict,
                message=message,
            )
