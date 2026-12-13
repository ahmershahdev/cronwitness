#!/usr/bin/env bash
set -euo pipefail

chart=charts/cronwitness
helm lint --strict "$chart"
if helm template cronwitness "$chart" --set image.pullPolicy=Invalid >/dev/null 2>&1; then
  echo "The values schema accepted an invalid image pull policy." >&2
  exit 1
fi

context=$(kubectl config current-context)
if [[ "$context" != kind-* ]]; then
  echo "Helm tests require a disposable kind cluster." >&2
  exit 1
fi
docker build --tag cronwitness:chart-test .
kind load docker-image cronwitness:chart-test --name "${context#kind-}"
namespace=cw-chart-test
kubectl create namespace "$namespace"
diagnostics() {
  if [[ "$?" != 0 ]]; then
    kubectl --namespace="$namespace" describe pods >&2 || true
    kubectl --namespace="$namespace" logs deployment/cronwitness --tail=80 >&2 || true
  fi
}
trap diagnostics EXIT
kubectl label namespace "$namespace" pod-security.kubernetes.io/enforce=restricted
helm upgrade --install cronwitness "$chart" --namespace "$namespace" --wait --timeout 120s \
  --set image.repository=cronwitness --set image.tag=chart-test --set image.pullPolicy=Never \
  --set 'operator.secretNames={export-reader}'

identity="system:serviceaccount:$namespace:cronwitness"
kubectl auth can-i --as="$identity" --namespace="$namespace" get secrets/export-reader
kubectl auth can-i --as="$identity" --namespace="$namespace" patch witnesses --subresource=status
for permission in 'get secrets/unlisted' 'list secrets' 'create jobs'; do
  read -r verb resource <<<"$permission"
  if kubectl auth can-i --as="$identity" --namespace="$namespace" "$verb" "$resource"; then
    echo "Unexpected permission: $permission" >&2
    exit 1
  fi
done
if kubectl auth can-i --as="$identity" --namespace=default get cronjobs; then
  echo "The chart granted access outside the release namespace." >&2
  exit 1
fi
