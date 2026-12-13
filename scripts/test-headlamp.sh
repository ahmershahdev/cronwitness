#!/usr/bin/env bash
set -euo pipefail

fixture=$(mktemp -d)
container=cronwitness-headlamp-browser
cleanup() {
  if [[ "$?" != 0 ]]; then
    docker logs --tail 60 "$container" >&2 || true
  fi
  docker stop "$container" >/dev/null 2>&1 || true
  rm -r -- "$fixture"
}
trap cleanup EXIT

context=$(kubectl config current-context)
if [[ "$context" != kind-* ]]; then
  echo "Headlamp browser tests require a disposable kind cluster." >&2
  exit 1
fi
kubectl create serviceaccount cronwitness-browser
kubectl create clusterrole cronwitness-browser --verb=get,list,watch \
  --resource=cronjobs.batch,jobs.batch,witnesses.cronwitness.ahmershah.dev,namespaces,events
kubectl create clusterrolebinding cronwitness-browser \
  --clusterrole=cronwitness-browser --serviceaccount=default:cronwitness-browser
token=$(kubectl create token cronwitness-browser --duration=10m)

kubectl config view --raw --minify --flatten -o json | jq 'del(.users)' >"$fixture/kubeconfig"
kubectl --kubeconfig="$fixture/kubeconfig" config set-credentials fixture-viewer --token="$token"
kubectl --kubeconfig="$fixture/kubeconfig" config set-context "$context" --user=fixture-viewer

mkdir -p "$fixture/plugins"
bash scripts/package-headlamp.sh "$fixture/archive"
tar -xzf "$fixture"/archive/*.tar.gz -C "$fixture/plugins"
docker run --detach --rm --name "$container" --network host \
  --user "$(id -u):$(id -g)" --env HOME=/tmp \
  --mount "type=bind,source=$fixture,target=/fixture,readonly" \
  ghcr.io/headlamp-k8s/headlamp:v0.46.0 \
  -listen-addr=127.0.0.1 -port=4467 -kubeconfig=/fixture/kubeconfig -plugins-dir=/fixture/plugins

for attempt in {1..30}; do
  if curl --fail --silent http://127.0.0.1:4467/ >/dev/null; then break; fi
  sleep 2
done
curl --fail --silent --show-error http://127.0.0.1:4467/ >/dev/null
CRONWITNESS_BROWSER_CONTEXT="$context" CRONWITNESS_BROWSER_TOKEN="$token" \
  npm --prefix headlamp run browser:test
