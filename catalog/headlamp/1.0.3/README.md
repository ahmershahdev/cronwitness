# CronWitness for Headlamp

See what Kubernetes CronJobs produced after they finished. The CronWitness sidebar lists your Witnesses
and their latest verdicts. Search by CronJob, namespace or Witness name, and filter by output verdict.
Select a Witness to compare measurements over time, see the Kubernetes result alongside the output
verdict, and inspect each check. Headlamp's built-in CronJob page also shows a CronWitness panel.

![CronWitness overview with verdict counts and filters][overview]

## Requirements

- Headlamp 0.46.0, with access to the cluster running CronWitness.
- The [CronWitness Helm chart](https://artifacthub.io/packages/helm/cronwitness/cronwitness) and at least one Witness.
- Kubernetes permission to read Witness resources in the namespaces you want to view.

## Install the plugin

Download the archive, SHA-256 checksum and Sigstore bundle from the
[v1.0.3 release](https://github.com/ahmershahdev/cronwitness/releases/tag/v1.0.3).
Run the following in the download directory.

```sh
archive=cronwitness-1.0.3.tar.gz
workflow=https://github.com/ahmershahdev/cronwitness/.github/workflows/release-packages.yml
sha256sum --check "$archive.sha256"
cosign verify-blob --bundle "$archive.sigstore.json" \
  --certificate-identity "$workflow@refs/tags/v1.0.3" \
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

Version 1.0.3 adds a searchable overview, visible verdicts on narrow screens, clearer output charts
and a dedicated evidence panel for the selected run.
[Release notes](https://github.com/ahmershahdev/cronwitness/releases/tag/v1.0.3)

## Stack

The plugin uses TypeScript, React and the Headlamp plugin SDK. It reads the Kubernetes
`cronwitness.ahmershah.dev/v1alpha1` Witness API using the signed-in user's Kubernetes permissions.
The operator performs the checks and updates the Witness status.

[run-history]: https://raw.githubusercontent.com/ahmershahdev/cronwitness/main/docs/assets/cronwitness-run-history.png
[overview]: https://raw.githubusercontent.com/ahmershahdev/cronwitness/main/docs/assets/cronwitness-witnesses.png
