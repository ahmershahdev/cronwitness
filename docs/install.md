# Install CronWitness

The Helm chart installs the Witness CRD and one operator in the release namespace.

```sh
helm upgrade --install cronwitness oci://ghcr.io/ahmershahdev/charts/cronwitness \
  --version 1.0.4 --namespace default --wait
```

Verify the chart with Cosign and the identity of the GitHub Actions workflow that published it. Chart v1.0.4
was published from the CronWitness v1.0.3 release workflow.

```sh
version=1.0.3
chart_version=1.0.4
workflow=https://github.com/ahmershahdev/cronwitness/.github/workflows/release-packages.yml
cosign verify --certificate-identity "$workflow@refs/tags/v$version" \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  "ghcr.io/ahmershahdev/charts/cronwitness:$chart_version"
```

On a development checkout, build the image locally and load it into a running kind cluster.

```sh
docker build -t cronwitness:dev .
kind load docker-image cronwitness:dev
helm upgrade --install cronwitness charts/cronwitness --namespace default --wait \
  --set image.repository=cronwitness --set image.tag=dev --set image.pullPolicy=Never
```

Create Witnesses in the release namespace. The chart writes Witness status and Events and reads CronJobs and Jobs.
For checks that refer to Secrets, set `operator.secretNames` to the specific Secret names the operator can read.
Set `operator.envFromSecret` to an existing Secret name to supply environment settings to the operator.
The service account has no API access to that environment Secret unless it also appears in `operator.secretNames`.

Helm retains the Witness CRD and its resources on uninstall. Apply the CRD from the new chart before upgrading if
its schema changes.

## History and metrics

Use an existing TimescaleDB database. Each of the following Secrets belongs in the release namespace and contains
a `CRONWITNESS_STORE_DSN` key with a PostgreSQL connection URL.

| Value | Database access |
| --- | --- |
| `history.migrationSecret` | Owns the history schema and can run Alembic during install and upgrade |
| `operator.envFromSecret` | Can read and insert rows in `witness_runs` |
| `history.apiSecret` | Can read rows in `witness_runs` |

The migration installs TimescaleDB if needed. An administrator can install the extension before granting the
migration role schema access. Set the migration Secret or run `alembic upgrade head` before starting persistent
history. Set `history.apiSecret` to deploy the read-only API as a ClusterIP Service at `<release>-api:8080`.
Use your own authentication and authorization before exposing the API outside the cluster.

Set `metrics.enabled=true` to serve Prometheus metrics at `<release>-metrics:9090/metrics` within the cluster.
Use the [example alert rules](../monitoring/alerts.yaml) with your Prometheus configuration.
