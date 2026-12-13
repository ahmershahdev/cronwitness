<!-- markdownlint-disable MD033 -->
<h1 align="center">
  <img src="docs/assets/cronwitness-logo.png" width="128" alt="CronWitness clock and check mark"><br>
  CronWitness
</h1>
<!-- markdownlint-enable MD033 -->

Checks that scheduled jobs did their work, not only that they exited with zero.

[Website](https://ahmershahdev.github.io/cronwitness/) · [Installation](docs/install.md)
· [Latest release](https://github.com/ahmershahdev/cronwitness/releases/latest)
· [Wiki](https://github.com/ahmershahdev/cronwitness/wiki)

## The problem

A nightly export hits an empty table, writes a zero-byte file and exits 0. Kubernetes marks the Job complete and every
dashboard stays green. Monitoring usually watches for missed and failed runs, not for what the job was supposed to
produce, so silent failures are found by whoever needed the data.

## What makes it different

- Jobs declare what they should produce, and CronWitness checks it after every run
- Built-in checks for SQL results, object storage files, HTTP endpoints and data freshness
- Compares each run with that job's own history, so a 90% drop in rows stands out
- Works without changing the job's image or code
- Results appear in the cluster status, in metrics and in Headlamp

## Status

Kubernetes validates namespaced `Witness` resources in the `cronwitness.ahmershah.dev/v1alpha1` API. The operator
records the Kubernetes result and output verdict separately in `status.runs` and publishes a Kubernetes Event for
each verdict. Milestone tasks are in [docs/roadmap.md](docs/roadmap.md).

Install the resource definition on a development cluster with
`kubectl apply -f charts/cronwitness/crds/cronwitness.ahmershah.dev_witnesses.yaml`. A Witness references a CronJob
in its own namespace by `spec.cronJobName`. Each entry in `spec.expectations` has a unique name, plugin type, and plugin
configuration. The timeout defaults to 10 seconds and the run's grace period defaults to zero.

Run the operator against the default namespace of a development cluster with
`uv run kopf run --standalone --namespace default -m cronwitness.operator.handlers`. On startup it reconciles
Jobs that Kubernetes still retains and deduplicates them by UID using the 32 most recent runs in the Witness status.

Use the [Helm installation guide](docs/install.md) to deploy a namespace-scoped operator and enable the history API,
database migrations, or metrics.
See the [image verification guide](docs/images.md) for platform support, signatures, and SBOMs.
The [Headlamp guide](docs/headlamp.md) covers the plugin archive and its checksum.
Use the [custom check guide](docs/custom-checks.md) to register an async Python check.
The [kind demo](docs/demo.md) runs two successful Jobs and shows how CronWitness catches the empty export.

After each Job finishes, the operator waits for the grace period and runs the expectations:

- `postgres` reads the row count and optionally the newest timestamp. Set `CRONWITNESS_POSTGRES_DSN` on the operator
  for a PostgreSQL role with `SELECT` access to the table. Configure `table`, `minRows`, and optionally
  `timestampColumn` and `maxAgeSeconds`. The timestamp column must include a time zone.
- `object-storage` reads S3 object metadata. Configure `bucket`, `key`, `minBytes`, and optionally `maxAgeSeconds`.
  The operator uses the AWS credential chain and supports an S3-compatible endpoint through
  `CRONWITNESS_S3_ENDPOINT_URL`. An S3 response of 403 leaves the check unverified.
- `http` compares the status code of a GET request with `expectedStatus` (default 200). Set `url` and optionally
  `minBytes` to require a minimum response size. Redirects stay visible as their original status code.
- `mysql` checks the same row-count and age limits as PostgreSQL. Set `CRONWITNESS_MYSQL_DSN` to a `mysql://`
  connection string for a SELECT-only account. Connections verify the server's TLS certificate and hostname.
  Use `CRONWITNESS_MYSQL_CA_FILE` for a private CA. Store date-time values in UTC.

To supply an individual check credential, set `secretKeyRef.name` and `secretKeyRef.key` on its expectation.
Create the Secret in the Witness namespace and label it `cronwitness.ahmershah.dev/check-type` with the check type.
Grant the operator `get` on those Secret names through `resourceNames` in a namespaced Role. The value is a
connection string for SQL, JSON with `accessKeyId`, `secretAccessKey`, and optional `sessionToken` for S3, or JSON
with the exact HTTPS `url` and a bearer `token` for HTTP.

When several Jobs finish between polls, the operator checks the latest one. Earlier runs without a verdict are
marked `Unverified` because the configured outputs can change between runs.

The operator records missed, late, overlapping, and stuck runs in `status.schedule.findings` with reasons. It checks
the CronJob schedule, time zone, suspend flag, starting deadline, and concurrency policy. On clusters where the
controller uses a default time zone other than UTC, set `CRONWITNESS_DEFAULT_TIME_ZONE` to match it when CronJobs
omit `spec.timeZone`. The operator uses a Job's scheduled timestamp annotation, available in Kubernetes 1.32 onward,
and recovers up to 24 hours of schedule history. Set `lateAfterSeconds` or `stuckAfterSeconds` on the Witness
to override the defaults of 60 and 3,600 seconds.

To keep persistent history, set `CRONWITNESS_STORE_DSN` to a PostgreSQL connection URL for a TimescaleDB database.
Run `uv run alembic upgrade head` with a migration role that can create the extension, table, and retention policy.
Run the operator with a separate role that can `SELECT` and `INSERT` on `witness_runs`. The store retains run results
under a 90-day TimescaleDB retention policy and preserves the first saved result across retries.

Run results include baselines for duration and numeric check measurements. Each baseline shows the sample count,
median, and median absolute deviation for up to 20 preceding confirmed runs of the same CronJob. Editing a Witness
starts a new output baseline for its checks.

With at least five samples, a measurement outside the median's expected range makes an otherwise confirmed run
`Doubtful`. The margin is the greater of three median absolute deviations and 10% of the median's magnitude, with
a small numerical floor for zero baselines. Status shows the observed value and both bounds.

Start the read-only history API with `uv run uvicorn cronwitness.api.app:app` and a `CRONWITNESS_STORE_DSN` for a
role with `SELECT` on `witness_runs`. Use `GET /v1/witnesses` for latest results and
`GET /v1/witnesses/{witness_uid}/runs` for run history. Pass each page's `nextCursor` as `cursor` to fetch more.
The live schema is available at `/openapi.json` and checked in as [OpenAPI JSON](docs/generated/openapi.json).

The [fixture accuracy report](docs/accuracy.md) shows how verdicts compare with a labelled synthetic export workload.

The CronWitness plugin extends [Headlamp](https://headlamp.dev/), the Kubernetes dashboard. It adds **CronWitness**
to the cluster sidebar and lists witnessed CronJobs and their latest verdicts
using the signed-in user's Kubernetes permissions. Build it from `headlamp/` with `npm ci` and `npm run build`.
Select a CronJob to view the recent runs in its Witness status, plot recorded numeric measurements, and inspect
individual checks and anomalies.
The built-in CronJob detail page also links to matching Witnesses in the same namespace and shows their verdicts.
CI exercises the plugin components and visits the list, history, and built-in CronJob pages in Headlamp on kind.

Set `CRONWITNESS_METRICS_PORT` to enable the operator's Prometheus endpoint at `/metrics`. The listener binds to
`127.0.0.1` unless `CRONWITNESS_METRICS_ADDR` is set. The [alert rules](monitoring/alerts.yaml) cover
contradicted or doubtful output, unavailable checks, and missed schedules.

Set `CRONWITNESS_WEBHOOK_URL` to receive verdict changes. The first recorded verdict establishes the starting state.
Each change carries a stable `Idempotency-Key`; unsuccessful deliveries are retried. An optional bearer credential
in `CRONWITNESS_WEBHOOK_TOKEN` requires an HTTPS endpoint.

| Milestone | Target | Result |
| --- | --- | --- |
| M1 MVP: confirm one job | 2027-08-15 | A job that exits 0 with no output is reported as contradicted. |
| M2 Missed, late and stuck runs | 2027-08-29 | Every way a schedule can go wrong. |
| M3 History and anomalies | 2027-09-12 | Compare each run with the ones before it. |
| M4 Headlamp plugin and alerts | 2027-09-26 | See it where you already look at the cluster. |
| M5 Packaging and v1.0.0 | 2027-10-10 | Someone else can install it from Artifact Hub. |

## Stack

| Component | Stack |
| --- | --- |
| Controller and checks | Python 3.13, Kopf, Pydantic, PostgreSQL, MySQL, S3, HTTP |
| History and API | TimescaleDB, SQLAlchemy, Alembic, FastAPI |
| Headlamp plugin | TypeScript, React, Headlamp plugin SDK, Playwright |
| Packaging and verification | Helm, kind, uv, npm, GitHub Actions, Sigstore |

## Headlamp screenshots

<!-- markdownlint-disable MD033 -->
<table>
  <tr><th>Witnessed CronJobs</th><th>Run history</th></tr>
  <tr>
    <td><img src="docs/assets/cronwitness-witnesses.png" width="480" alt="Witness list and most recent verdict"></td>
    <td><img src="docs/assets/cronwitness-run-history.png" width="480" alt="Run history for a zero-row export"></td>
  </tr>
  <tr><th>Confirmed check</th><th>CronJob detail panel</th></tr>
  <tr>
    <td><img src="docs/assets/cronwitness-confirmed.png" width="480" alt="Confirmed run check with three rows"></td>
    <td><img src="docs/assets/cronwitness-cronjob.png" width="480" alt="Verdict on the built-in CronJob page"></td>
  </tr>
</table>
<!-- markdownlint-enable MD033 -->

The screenshots use a local sample export with synthetic data.

## Architecture

```mermaid
flowchart LR
    CronJob --> Job
    Job --> Operator
    Witness --> Operator
    Operator --> Checks[SQL, object storage, HTTP]
    Checks --> Operator
    Operator --> Status[Witness status and Kubernetes events]
    Operator --> History[(Optional TimescaleDB)]
    Operator --> Metrics[Metrics and webhook]
    Status --> Headlamp
    History --> API[Read-only history API]
```

The TimescaleDB hypertable uses the Witness UID, completion time, and Job UID as its composite key.
The operator records the Kubernetes object identities with the serialized run result.

```mermaid
erDiagram
    WITNESS_RUNS {
        text witness_uid PK
        timestamp finished_at PK
        text job_uid PK
        text namespace
        text witness_name
        text cron_job_name
        text cron_job_uid
        jsonb result
    }
```

## Packages

Find the [CronWitness Helm chart](https://artifacthub.io/packages/helm/cronwitness/cronwitness) and
[Headlamp plugin](https://artifacthub.io/packages/headlamp/cronwitness-headlamp/cronwitness) on Artifact Hub.

## Out of scope

Scheduling or running jobs, replacing workflow engines, log storage, general pod monitoring.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) first. Report security problems as described in [SECURITY.md](SECURITY.md).

## Maintainer

[Syed Ahmer Shah](https://ahmershah.dev) · [support@ahmershah.dev](mailto:support@ahmershah.dev)

## License

Copyright © 2026 Syed Ahmer Shah. Licensed under [Apache-2.0](LICENSE).
