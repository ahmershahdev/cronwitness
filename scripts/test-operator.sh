#!/usr/bin/env bash
set -euo pipefail

operator_pid=
stop_operator() {
  if [[ -n "$operator_pid" ]]; then
    kill "$operator_pid" 2>/dev/null || true
    wait "$operator_pid" 2>/dev/null || true
    operator_pid=
  fi
}
trap stop_operator EXIT

start_operator() {
  env -u CRONWITNESS_POSTGRES_DSN \
    uv run --locked --no-build kopf run --standalone --namespace default -m cronwitness.operator.handlers &
  operator_pid=$!
}

kubectl create cronjob test-export --image=busybox:1.37.0 --schedule='0 0 1 1 *' -- /bin/true
kubectl patch cronjob test-export --type=merge -p '{"spec":{"suspend":true}}'
cron_uid=$(kubectl get cronjob test-export -o jsonpath='{.metadata.uid}')
kubectl create secret generic export-reader --from-literal="dsn=$CRONWITNESS_POSTGRES_DSN"
kubectl label secret export-reader cronwitness.ahmershah.dev/check-type=postgres

kubectl create -f - <<'YAML'
apiVersion: cronwitness.ahmershah.dev/v1alpha1
kind: Witness
metadata:
  name: test-export
spec:
  cronJobName: test-export
  expectations:
    - name: rows
      type: postgres
      secretKeyRef:
        name: export-reader
        key: dsn
      config:
        table: nightly_export
        minRows: 1
YAML

docker exec -i "$POSTGRES_CONTAINER_ID" psql -U postgres -v ON_ERROR_STOP=1 <<'SQL'
CREATE TABLE nightly_export (created_at timestamptz NOT NULL);
CREATE ROLE witness_reader LOGIN;
GRANT SELECT ON nightly_export TO witness_reader;
INSERT INTO nightly_export VALUES (now());
SQL

finish_job() {
  kubectl create job "$1" --from=cronjob/test-export --dry-run=client -o json \
    | jq --arg uid "$cron_uid" '.metadata.ownerReferences = [{
        apiVersion:"batch/v1",kind:"CronJob",name:"test-export",uid:$uid,controller:true
      }]' \
    | kubectl create -f -
  kubectl wait --for=condition=Complete --timeout=120s "job/$1"
}

finish_job test-export-healthy
start_operator
kubectl wait --for='jsonpath={.status.runs[-1].verdict}=Confirmed' --timeout=90s witness/test-export
stop_operator

docker exec "$POSTGRES_CONTAINER_ID" psql -U postgres -v ON_ERROR_STOP=1 -c 'TRUNCATE nightly_export'
finish_job test-export-silent-failure
start_operator
kubectl wait --for='jsonpath={.status.runs[-1].verdict}=Contradicted' --timeout=90s witness/test-export

kubectl get witness test-export -o json | jq -e '
  [.status.runs[] | [.jobName, .kubernetesOutcome, .verdict, .checks[0].measurements.rowCount]]
  == [["test-export-healthy","Complete","Confirmed",1],
      ["test-export-silent-failure","Complete","Contradicted",0]]'

witness_uid=$(kubectl get witness test-export -o jsonpath='{.metadata.uid}')
for reason in Confirmed Contradicted; do
  selector="involvedObject.uid=$witness_uid,reason=$reason"
  for attempt in {1..15}; do
    events=$(kubectl get events --field-selector "$selector" -o json)
    if jq -e '.items | length > 0' <<<"$events"; then break; fi
    sleep 1
  done
  jq -e '.items | length > 0' <<<"$events"
done
