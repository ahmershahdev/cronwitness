# Write a custom check

Install a trusted Python package in the operator's environment and register its entry point under
`cronwitness.checks`. The entry point's name is the Witness expectation's `type`. The operator accepts an async
function or an instance with an async `__call__`. Built-in names take precedence. If a name is unavailable or
several packages register it, the expectation reports `Unverified`.

A check takes its config mapping and a `CheckContext`. The context contains the verification time, the timeout,
and an optional `SecretStr` resolved from the expectation's `secretKeyRef`. Return an `Observation` with measured
values and any violated limits. The operator reports `Contradicted` when there are violations and `Confirmed` when
the limits are met. Invalid configuration, read errors, and timeouts produce `Unverified`.

Use read-only permissions for output sources. Keep credentials out of observations, error messages and logs.
Use async clients for network reads and pass the context's timeout to clients that support it.

## Example

The [manifest check](../examples/manifest-check) reads a JSON file with a `rowCount` field. The operator
administrator sets the file path. The Witness sets a minimum number of rows.

```sh
uv sync --locked --no-build
uv pip install --no-deps ./examples/manifest-check
printf '{"rowCount":12}\n' > export-manifest.json
export CRONWITNESS_MANIFEST_PATH="$PWD/export-manifest.json"
kubectl apply -f examples/manifest-check/witness.yaml
uv run --no-sync kopf run --standalone --namespace default -m cronwitness.operator.handlers
```

The example Witness refers to a CronJob named `nightly-export` in the operator's namespace. Have the CronJob
write the manifest to storage the operator can read. Install the package in the operator image and mount that
storage read-only when running in Kubernetes. Restart the operator after installing or upgrading a check.
