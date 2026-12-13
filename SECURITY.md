# Security policy

Report a vulnerability through the
[private reporting form](https://github.com/ahmershahdev/cronwitness/security/advisories/new). Do not open a public issue.
Include the version, the affected behaviour and steps to reproduce, with credentials and private data removed.

If the form is unavailable, email [support@ahmershah.dev](mailto:support@ahmershah.dev) and ask for a private way to
report.

## Supported versions

Security fixes target the latest stable [CronWitness release](https://github.com/ahmershahdev/cronwitness/releases/latest)
and its current Helm chart and Headlamp plugin.

## Deployment boundaries

- Deploy the operator in the namespace it watches. Grant read access to individual credentials by Secret name.
- Use read-only credentials for SQL, object storage, and HTTP checks. Restrict who can create or edit Witnesses
  because their check definitions influence outbound requests.
- Keep the history API and metrics on private networks. The history API exposes the data available to its
  database role. Use an authenticating gateway and network controls for any external exposure.
- Headlamp uses the Kubernetes permissions of the signed-in identity. Use read-only roles for viewers.
- Reserve the bundled sample configuration and test credentials for disposable clusters.

## Verify downloads

Use the [Helm verification instructions](docs/install.md), [Headlamp archive instructions](docs/headlamp.md),
and [container image verification instructions](docs/images.md) before installing a release.
