# CronWitness Helm chart

CronWitness checks the output of Kubernetes CronJobs after they finish. A successful exit and an empty export
can appear together in the same run, with Kubernetes showing `Complete` and CronWitness showing `Contradicted`.

## Install the operator

Install the chart in the namespace containing the CronJobs you want to observe.

```sh
helm upgrade --install cronwitness oci://ghcr.io/ahmershahdev/charts/cronwitness \
  --namespace default --wait
```

The chart installs the `Witness` CRD and a namespace-scoped operator. Create one Witness per CronJob you want
to observe and add expectations for the expected output. CronWitness supports PostgreSQL and MySQL row counts
and freshness, S3-compatible object size and age, and HTTP response status and size.

## Inspect verification results

```sh
kubectl get witnesses --namespace default
kubectl get witness nightly-export --namespace default -o yaml
```

The [kind demo](https://github.com/ahmershahdev/cronwitness/blob/main/docs/demo.md) creates the `nightly-export`
Witness and shows how two successful Jobs can produce different verdicts. The companion
[Headlamp plugin](https://artifacthub.io/packages/headlamp/cronwitness-headlamp/cronwitness) shows their run
history and the measurements behind each verdict.

![Headlamp showing a completed export with a Contradicted verdict][run-history]

## Stack and configuration

- Kubernetes and Helm install the Python 3.13 operator, built with Kopf and Pydantic.
- SQLAlchemy, Alembic and optional TimescaleDB support persistent history. FastAPI serves the read-only history API.
- Optional Prometheus metrics expose check results and schedule findings.
- The companion Headlamp plugin uses React, TypeScript and the Headlamp plugin SDK.

See the [installation guide](https://github.com/ahmershahdev/cronwitness/blob/main/docs/install.md) for history,
metrics and scoped access to credentials.

## Release notes

Chart v1.0.4 installs CronWitness v1.0.3. This release updates the Python and Debian runtime and removes
the unused Python installer. [Release notes and downloads](https://github.com/ahmershahdev/cronwitness/releases/tag/v1.0.3)

[run-history]: https://raw.githubusercontent.com/ahmershahdev/cronwitness/main/docs/assets/cronwitness-run-history.png
