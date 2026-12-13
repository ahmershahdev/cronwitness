# CronWitness

Checks that scheduled jobs did their work, not only that they exited with zero.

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
records recent completed and failed Jobs in `status.runs`. Milestone tasks are in [docs/roadmap.md](docs/roadmap.md).

Install the resource definition on a development cluster with
`kubectl apply -f deploy/crds/cronwitness.ahmershah.dev_witnesses.yaml`. A Witness references a CronJob in its own
namespace by `spec.cronJobName`. Each entry in `spec.expectations` has a unique name, plugin type, and plugin
configuration. The timeout defaults to 10 seconds and the run's grace period defaults to zero.

Run the operator against the default namespace of a development cluster with
`uv run kopf run --standalone --namespace default -m cronwitness.operator.handlers`. On startup it reconciles
Jobs that Kubernetes still retains and deduplicates them by UID using the 32 most recent runs in the Witness status.

The Python package includes a PostgreSQL check for a table's row count and newest timestamp. It takes a connection
credential for a role with only `SELECT` access to the configured table. The operator's check execution is in development.

The Python package also includes an S3 metadata check for object existence, size, and age. It uses the AWS credential
chain and can use an S3-compatible endpoint configured through `CRONWITNESS_S3_ENDPOINT_URL`.

| Milestone | Target | Result |
| --- | --- | --- |
| M1 MVP: confirm one job | 2027-08-15 | A job that exits 0 with no output is reported as contradicted. |
| M2 Missed, late and stuck runs | 2027-08-29 | Every way a schedule can go wrong. |
| M3 History and anomalies | 2027-09-12 | Compare each run with the ones before it. |
| M4 Headlamp plugin and alerts | 2027-09-26 | See it where you already look at the cluster. |
| M5 Packaging and v1.0.0 | 2027-10-10 | Someone else can install it from Artifact Hub. |

## Stack

Python 3.13, FastAPI, Kopf, Pydantic, SQLAlchemy, Alembic, TimescaleDB, uv, TypeScript, React, Headlamp plugin SDK,
Helm, kind, GitHub Actions.

Planned [Artifact Hub](https://artifacthub.io) listings: Helm chart, Headlamp plugin.

## Out of scope

Scheduling or running jobs, replacing workflow engines, log storage, general pod monitoring.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) first. Report security problems as described in [SECURITY.md](SECURITY.md).

## License

[Apache-2.0](LICENSE).
