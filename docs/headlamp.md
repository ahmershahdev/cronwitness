# Install the Headlamp plugin

CronWitness was tested with Headlamp 0.46.0. Download the plugin archive and its SHA-256 checksum from the
[GitHub release](https://github.com/ahmershahdev/cronwitness/releases/tag/v1.0.0). Verify the archive before
extracting it. The Headlamp CI job also provides a ZIP with these two files.

```sh
sha256sum --check cronwitness-*.tar.gz.sha256
tar -xzf cronwitness-*.tar.gz --directory "$HEADLAMP_PLUGINS_DIR"
```

Set `HEADLAMP_PLUGINS_DIR` to your installation's plugin directory, then restart Headlamp. The CronWitness sidebar
entry lists Witnesses your Kubernetes credentials can read. Select a Witness to see its recent runs and checks.

To build the archive from a checkout, run these commands from the repository root.

```sh
npm --prefix headlamp ci --ignore-scripts
npm --prefix headlamp run build
bash scripts/package-headlamp.sh dist/headlamp
```
