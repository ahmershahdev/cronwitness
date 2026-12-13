# CronWitness for Headlamp

See what Kubernetes CronJobs produced after they finished. The CronWitness sidebar lists each Witness and its
latest verdict. Select a Witness to inspect run history, compare output measurements and see why a check
passed or failed. The built-in CronJob details page also shows a CronWitness panel when a Witness exists.

## Requirements

- Headlamp 0.46.0, with access to the cluster running CronWitness.
- The [CronWitness Helm chart](https://artifacthub.io/packages/helm/cronwitness/cronwitness) and at least one Witness.
- Kubernetes permission to read Witness resources in the namespaces you want to view.

## Install the plugin

Download the archive, SHA-256 checksum and Sigstore bundle from the
[v1.0.2 release](https://github.com/ahmershahdev/cronwitness/releases/tag/v1.0.2).
Run the following in the download directory.

```sh
archive=cronwitness-1.0.2.tar.gz
workflow=https://github.com/ahmershahdev/cronwitness/.github/workflows/release-packages.yml
sha256sum --check "$archive.sha256"
cosign verify-blob --bundle "$archive.sigstore.json" \
  --certificate-identity "$workflow@refs/tags/v1.0.2" \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com "$archive"
tar -xzf "$archive" --directory "$HEADLAMP_PLUGINS_DIR"
```

Set `HEADLAMP_PLUGINS_DIR` to your Headlamp installation's plugin directory, then restart Headlamp.
See the [installation guide](https://github.com/ahmershahdev/cronwitness/blob/main/docs/headlamp.md) for details.

## Run history

The sample export completed successfully in Kubernetes. Its check found zero rows, so CronWitness reported
`Contradicted` and showed the observed count next to the configured minimum.

![CronWitness output measurements and run history in Headlamp][run-history]

## Release notes

Version 1.0.2 updates the Headlamp build dependencies, adds a dedicated catalog icon and documents
installation from the Headlamp catalog. [Release notes](https://github.com/ahmershahdev/cronwitness/releases/tag/v1.0.2)

## Stack

The plugin uses TypeScript, React and the Headlamp plugin SDK. It reads the Kubernetes
`cronwitness.ahmershah.dev/v1alpha1` Witness API using the signed-in user's Kubernetes permissions.
The operator performs the checks and updates the Witness status.

[run-history]: https://raw.githubusercontent.com/ahmershahdev/cronwitness/main/docs/assets/cronwitness-run-history.png
