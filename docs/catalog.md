# Artifact Hub catalog

The Helm chart is published to an OCI repository. Headlamp metadata points to its versioned release archive
and its SHA-256 checksum. From v1.0.1, the chart has a Sigstore signature and the plugin has a downloadable
Sigstore verification bundle.

| Artifact Hub listing | Repository URL | Branch |
| --- | --- | --- |
| [Helm chart](https://artifacthub.io/packages/helm/cronwitness/cronwitness) | `oci://ghcr.io/ahmershahdev/charts/cronwitness` | Chart version tag |
| [Headlamp plugin](https://artifacthub.io/packages/headlamp/cronwitness-headlamp/cronwitness) | `https://github.com/ahmershahdev/cronwitness/catalog/headlamp` | `main` |

The [installation guide](install.md) and [Headlamp guide](headlamp.md) cover direct installation.

The manual [registration workflow](../.github/workflows/register-artifacthub.yml) registers both repositories
on the Artifact Hub account that owns the API key. It reads the repository Actions secrets
`ARTIFACTHUB_API_KEY_ID` and `ARTIFACTHUB_API_KEY_SECRET` when run from `main`.
