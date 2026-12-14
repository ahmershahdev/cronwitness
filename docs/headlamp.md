# Install the Headlamp plugin

CronWitness was tested with Headlamp 0.46.0. Download the plugin archive and its SHA-256 checksum from the
[GitHub release](https://github.com/ahmershahdev/cronwitness/releases/latest). For v1.0.1 and later, also download
the corresponding `.tar.gz.sigstore.json` verification bundle.

```sh
version=1.0.4
archive="cronwitness-$version.tar.gz"
workflow=https://github.com/ahmershahdev/cronwitness/.github/workflows/release-packages.yml
sha256sum --check "$archive.sha256"
cosign verify-blob --bundle "$archive.sigstore.json" \
  --certificate-identity "$workflow@refs/tags/v$version" \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com "$archive"
tar -xzf "$archive" --directory "$HEADLAMP_PLUGINS_DIR"
```

Set `HEADLAMP_PLUGINS_DIR` to your installation's plugin directory, then restart Headlamp. The CronWitness sidebar
entry lists Witnesses your Kubernetes credentials can read. Select a Witness to see its recent runs and checks.

To build the archive from a checkout, run these commands from the repository root.

```sh
npm --prefix headlamp ci --ignore-scripts
npm --prefix headlamp run build
bash scripts/package-headlamp.sh dist/headlamp
```
