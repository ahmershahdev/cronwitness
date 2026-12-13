#!/usr/bin/env bash
set -euo pipefail

chart=${1:?Supply the chart archive}
version=${2:?Supply the chart version}
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
repository="ghcr.io/${GITHUB_REPOSITORY_OWNER,,}/charts/cronwitness"
release="$repository:$version"
identity="https://github.com/$GITHUB_WORKFLOW_REF"
issuer=https://token.actions.githubusercontent.com

if published=$(oras resolve "$release" 2>/dev/null); then
  printf '%s already points to %s.\n' "$release" "$published" >&2
  exit 1
fi

cd "$(dirname "$chart")"
archive=$(basename "$chart")
config=$(mktemp chart-config.XXXXXX)
trap 'rm -f -- "$config"' EXIT
helm show chart "$archive" | yq -o=json '.' > "$config"

# Artifact Hub indexes SemVer tags, so publish the version only after verification.
staging="$repository:staged-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
oras push "$staging" --config "$config:application/vnd.cncf.helm.config.v1+json" \
  "$archive:application/vnd.cncf.helm.chart.content.v1.tar+gzip"
digest=$(oras resolve "$staging")
[[ "$digest" =~ ^sha256:[0-9a-f]{64}$ ]]
reference="$repository@$digest"
helm show chart "oci://$reference" | grep -Fx "version: $version"
cosign sign --yes "$reference"
cosign verify --certificate-identity "$identity" --certificate-oidc-issuer "$issuer" "$reference"
oras tag "$reference" "$version"
[[ "$(oras resolve "$release")" == "$digest" ]]
