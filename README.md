<!-- markdownlint-disable MD033 -->
<p align="center">
  <img src="docs/assets/cronwitness-logo.png" width="96" alt="CronWitness clock and check mark">
</p>
<h1 align="center">CronWitness</h1>
<p align="center">Verify what your Kubernetes CronJobs produce.</p>
<p align="center">
  <a href="https://cronwitness.ahmershah.dev/">Website</a> ·
  <a href="docs/install.md">Installation</a> ·
  <a href="https://github.com/ahmershahdev/cronwitness/wiki">Wiki</a> ·
  <a href="https://github.com/ahmershahdev/cronwitness/releases/latest">Latest release</a>
</p>
<!-- markdownlint-enable MD033 -->

## What it does

CronWitness is a Kubernetes operator for checking scheduled job output. A nightly export can exit successfully
and still write zero rows. A `Witness` tells CronWitness what the job should produce. After the job finishes,
the operator checks its output and records a verdict alongside the Kubernetes job result.

- Check PostgreSQL and MySQL rows, S3-compatible objects, and HTTP responses without changing job code.
- Detect missed, late, overlapping, and stuck runs. Compare numeric output and run duration with recent history.
- Read verdicts from Kubernetes, explore them in the optional Headlamp plugin, or alert through Prometheus
  and a webhook.

## Quick start

Install chart `1.0.3` in the namespace containing the CronJobs you want to observe. It runs CronWitness `1.0.2`.

```sh
helm upgrade --install cronwitness oci://ghcr.io/ahmershahdev/charts/cronwitness \
  --version 1.0.3 --namespace default --wait
```

Create a `Witness` in the release namespace and inspect its status with `kubectl get witnesses -n default`.
The [kind demo](docs/demo.md) shows two successful jobs whose output earns different verdicts.
See the [installation guide](docs/install.md) for chart verification, credentials, history, and metrics.

### Get the signed Headlamp plugin

Install CronWitness `1.0.2` from the Headlamp catalog or download the archive to verify it yourself.
CronWitness was tested with Headlamp `0.46.0`.

[Artifact Hub][headlamp-catalog] · [Signed archive][headlamp-archive] · [Sigstore bundle][headlamp-bundle] ·
[SHA-256 checksum][headlamp-checksum] · [Verification and installation](docs/headlamp.md)

## Operator configuration

Install the resource definition on a development cluster with
`kubectl apply -f charts/cronwitness/crds/cronwitness.ahmershah.dev_witnesses.yaml`. A Witness references a CronJob
in its own namespace by `spec.cronJobName`. Each entry in `spec.expectations` has a unique name, plugin type, and plugin
configuration. The timeout defaults to 10 seconds and the run's grace period defaults to zero.

Run the operator against the default namespace of a development cluster with
`uv run kopf run --standalone --namespace default -m cronwitness.operator.handlers`. On startup it reconciles
Jobs that Kubernetes still retains and deduplicates them by UID using the 32 most recent runs in the Witness status.

Kubernetes validates namespaced `Witness` resources in the `cronwitness.ahmershah.dev/v1alpha1` API. The operator
records the Kubernetes result and output verdict separately in `status.runs` and publishes an Event for each verdict.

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

![A CronJob creates a Job. The CronWitness operator reads finished Jobs and Witness definitions, runs
checks, and publishes verdicts to Kubernetes, observability outputs, and optional TimescaleDB history.](docs/assets/cronwitness-architecture.png)

[Architecture diagram source](docs/diagrams/architecture.mmd)

The TimescaleDB hypertable uses the Witness UID, completion time, and Job UID as its composite key.
The operator records the Kubernetes object identities with the serialized run result.

![Witness runs table with its three-column primary key, Kubernetes object identifiers, and JSON result.](docs/assets/cronwitness-history-erd.png)

[History data model source](docs/diagrams/history.mmd)

## Release status

CronWitness has shipped v1 and completed all five milestones in the [roadmap](docs/roadmap.md).
Find the [Helm chart](https://artifacthub.io/packages/helm/cronwitness/cronwitness) and
[Headlamp plugin][headlamp-catalog] on Artifact Hub. See the [image guide](docs/images.md) for signed container
images and SBOMs.

## Out of scope

Scheduling or running jobs, replacing workflow engines, log storage, general pod monitoring.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) first. Report security problems as described in [SECURITY.md](SECURITY.md).

## Maintainer

[Syed Ahmer Shah](https://ahmershah.dev) · [support@ahmershah.dev](mailto:support@ahmershah.dev)

## License

Copyright © 2026 Syed Ahmer Shah. Licensed under [Apache-2.0](LICENSE).

[headlamp-catalog]: https://artifacthub.io/packages/headlamp/cronwitness-headlamp/cronwitness
[headlamp-archive]: https://github.com/ahmershahdev/cronwitness/releases/download/v1.0.2/cronwitness-1.0.2.tar.gz
[headlamp-bundle]: https://github.com/ahmershahdev/cronwitness/releases/download/v1.0.2/cronwitness-1.0.2.tar.gz.sigstore.json
[headlamp-checksum]: https://github.com/ahmershahdev/cronwitness/releases/download/v1.0.2/cronwitness-1.0.2.tar.gz.sha256
