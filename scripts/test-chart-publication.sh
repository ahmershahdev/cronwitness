#!/usr/bin/env bash
set -euo pipefail

work=$(mktemp -d)
trap 'rm -f -- "$work/archive.tgz" "$work/calls" "$work/published"; rmdir -- "$work"' EXIT
touch "$work/archive.tgz"
export CALLS="$work/calls" PUBLISHED="$work/published"
export TEST_DIGEST="sha256:$(printf '%064d' 1)"
export GITHUB_REPOSITORY_OWNER=ahmershahdev GITHUB_RUN_ID=1 GITHUB_RUN_ATTEMPT=1
export GITHUB_WORKFLOW_REF=ahmershahdev/cronwitness/.github/workflows/release-packages.yml@refs/heads/main

oras() {
  printf 'oras %s\n' "$1" >> "$CALLS"
  case "$1" in
    resolve)
      if [[ "$2" == *:staged-* || -f "$PUBLISHED" ]]; then
        printf '%s\n' "$TEST_DIGEST"
      else
        return 1
      fi
      ;;
    tag)
      [[ "$2" == "ghcr.io/ahmershahdev/charts/cronwitness@$TEST_DIGEST" && "$3" == 1.0.2 ]]
      touch "$PUBLISHED"
      ;;
  esac
}

cosign() {
  printf 'cosign %s\n' "$1" >> "$CALLS"
  [[ "$1" != verify || "${FAIL_VERIFY:-0}" == 0 ]]
}

helm() { printf 'version: 1.0.2\n'; }
yq() { cat >/dev/null; printf '{"version":"1.0.2"}\n'; }
export -f oras cosign helm yq

if FAIL_VERIFY=1 bash scripts/publish-signed-chart.sh "$work/archive.tgz" 1.0.2; then
  echo 'A failed signature check must stop publication.' >&2
  exit 1
fi
[[ ! -e "$PUBLISHED" ]]

: > "$CALLS"
bash scripts/publish-signed-chart.sh "$work/archive.tgz" 1.0.2
diff -u <(printf '%s\n' 'oras resolve' 'oras push' 'oras resolve' 'cosign sign' 'cosign verify' 'oras tag' 'oras resolve') "$CALLS"

: > "$CALLS"
if bash scripts/publish-signed-chart.sh "$work/archive.tgz" 1.0.2; then
  echo 'An existing release tag must stay immutable.' >&2
  exit 1
fi
diff -u <(printf '%s\n' 'oras resolve') "$CALLS"
