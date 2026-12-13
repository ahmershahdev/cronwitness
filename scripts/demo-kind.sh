#!/usr/bin/env bash
set -euo pipefail

cluster=cronwitness-demo
mkdir -p dist/kind-demo
export KUBECONFIG="$PWD/dist/kind-demo/kubeconfig"
kind create cluster --name "$cluster" --wait 120s
docker build --tag cronwitness:demo .
kind load docker-image cronwitness:demo --name "$cluster"

kubectl run demo-postgres --image=postgres:18.7-alpine --restart=Never \
  --env=POSTGRES_HOST_AUTH_METHOD=trust
kubectl expose pod demo-postgres --port=5432
kubectl wait pod/demo-postgres --for=condition=Ready --timeout=120s
for attempt in {1..20}; do
  if kubectl exec demo-postgres -- pg_isready -h 127.0.0.1; then break; fi
  sleep 2
done
kubectl exec -i demo-postgres -- psql -U postgres -v ON_ERROR_STOP=1 <<'SQL'
CREATE TABLE export_rows (id integer PRIMARY KEY);
CREATE ROLE export_writer LOGIN;
CREATE ROLE export_reader LOGIN;
GRANT INSERT, TRUNCATE ON export_rows TO export_writer;
GRANT SELECT ON export_rows TO export_reader;
SQL
kubectl create secret generic export-reader \
  --from-literal=dsn='host=demo-postgres dbname=postgres user=export_reader'
kubectl label secret export-reader cronwitness.ahmershah.dev/check-type=postgres

helm upgrade --install cronwitness charts/cronwitness --wait --timeout 120s \
  --set image.repository=cronwitness --set image.tag=demo --set image.pullPolicy=Never \
  --set 'operator.secretNames={export-reader}'
kubectl apply -f examples/kind/export.yaml
cron_uid=$(kubectl get cronjob nightly-export -o 'jsonpath={.metadata.uid}')

run_export() {
  local job=$1 rows=$2 verdict=$3
  kubectl create job "$job" --from=cronjob/nightly-export --dry-run=client -o json \
    | jq --arg uid "$cron_uid" --arg rows "$rows" '
        .metadata.ownerReferences = [{
          apiVersion:"batch/v1", kind:"CronJob", name:"nightly-export", uid:$uid, controller:true
        }]
        | .spec.template.spec.containers[0].env[0].value = $rows' \
    | kubectl create -f -
  kubectl wait --for=condition=Complete --timeout=90s "job/$job"
  kubectl wait --for="jsonpath={.status.runs[-1].verdict}=$verdict" --timeout=90s witness/nightly-export
}

run_export export-healthy 3 Confirmed
run_export export-empty 0 Contradicted
kubectl get witness nightly-export -o json | jq -er '
  [.status.runs[] | [.jobName, .kubernetesOutcome, .verdict, .checks[0].measurements.rowCount]]
  | select(. == [["export-healthy","Complete","Confirmed",3], ["export-empty","Complete","Contradicted",0]])
  | .[] | @tsv'
witness_uid=$(kubectl get witness nightly-export -o 'jsonpath={.metadata.uid}')
for reason in Confirmed Contradicted; do
  selector="involvedObject.uid=$witness_uid,reason=$reason"
  for attempt in {1..15}; do
    events=$(kubectl get events --field-selector "$selector" -o json)
    if jq -e '.items | length > 0' <<<"$events"; then break; fi
    sleep 1
  done
  jq -e '.items | length > 0' <<<"$events"
done
