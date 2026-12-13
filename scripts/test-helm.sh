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
  if [[ -v api_forward && -v metrics_forward ]]; then
    kill "$api_forward" "$metrics_forward" 2>/dev/null || true
  fi
}
trap diagnostics EXIT
kubectl label namespace "$namespace" pod-security.kubernetes.io/enforce=restricted
kubectl run chart-timescale --image=timescale/timescaledb:2.32.3-pg18 --restart=Never \
  --env=POSTGRES_HOST_AUTH_METHOD=trust
kubectl expose pod chart-timescale --port=5432
kubectl wait pod/chart-timescale --for=condition=Ready --timeout=120s
for attempt in {1..20}; do
  if kubectl exec chart-timescale -- pg_isready -h 127.0.0.1; then break; fi
  sleep 2
done
kubectl exec chart-timescale -- psql -h 127.0.0.1 -U postgres -v ON_ERROR_STOP=1 \
  -c 'CREATE ROLE history_reader LOGIN' \
  -c 'ALTER DEFAULT PRIVILEGES GRANT SELECT ON TABLES TO history_reader'
kubectl --namespace="$namespace" create secret generic chart-migration \
  --from-literal=CRONWITNESS_STORE_DSN=postgresql://postgres@chart-timescale.default.svc/postgres
kubectl --namespace="$namespace" create secret generic chart-api \
  --from-literal=CRONWITNESS_STORE_DSN=postgresql://history_reader@chart-timescale.default.svc/postgres
helm upgrade --install cronwitness "$chart" --namespace "$namespace" --wait --timeout 150s \
  --set image.repository=cronwitness --set image.tag=chart-test --set image.pullPolicy=Never \
  --set 'operator.secretNames={export-reader}' --set history.migrationSecret=chart-migration \
  --set history.apiSecret=chart-api --set metrics.enabled=true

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

kubectl --namespace="$namespace" create cronjob chart-export --image=busybox:1.37.0 \
  --schedule='0 0 1 1 *' -- /bin/true
kubectl --namespace="$namespace" patch cronjob chart-export --type=merge -p '{"spec":{"suspend":true}}'
kubectl --namespace="$namespace" apply -f - <<'YAML'
apiVersion: cronwitness.ahmershah.dev/v1alpha1
kind: Witness
metadata:
  name: chart-export
spec:
  cronJobName: chart-export
  expectations:
    - name: health
      type: http
      config:
        url: http://127.0.0.1:8081/healthz
YAML
kubectl --namespace="$namespace" wait --for='jsonpath={.status.schedule.observedAt}' \
  --timeout=60s witness/chart-export

kubectl --namespace="$namespace" port-forward service/cronwitness-api 18080:8080 &
api_forward=$!
kubectl --namespace="$namespace" port-forward service/cronwitness-metrics 19090:9090 &
metrics_forward=$!
curl --fail --silent --show-error --retry 5 --retry-connrefused \
  http://127.0.0.1:18080/v1/witnesses | jq -e '.items == [] and .nextCursor == null'
curl --fail --silent --show-error --retry 5 --retry-connrefused \
  http://127.0.0.1:19090/metrics | grep '^# TYPE cronwitness_latest_verdict gauge$'
