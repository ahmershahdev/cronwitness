#!/usr/bin/env bash
set -euo pipefail

kubectl apply -f charts/cronwitness/crds/cronwitness.ahmershah.dev_witnesses.yaml
kubectl wait --for=condition=Established --timeout=60s crd/witnesses.cronwitness.ahmershah.dev

witness() {
  cat <<YAML
apiVersion: cronwitness.ahmershah.dev/v1alpha1
kind: Witness
metadata:
  name: test-export
spec:
  cronJobName: "$1"
  expectations:
    - name: export-size
      type: object-storage
      config:
        bucket: exports
        key: nightly.csv
$2
YAML
}

actual=$(witness nightly-export '' | kubectl create --dry-run=server -f - \
  -o 'jsonpath={.spec.gracePeriodSeconds},{.spec.expectations[0].timeoutSeconds},{.spec.expectations[0].config.key}')
[[ "$actual" == "0,10,nightly.csv" ]]

expect_rejected() {
  local expected="$1" output
  if output=$(kubectl create --dry-run=server -f - 2>&1); then
    echo "Expected Kubernetes to reject $expected" >&2
    return 1
  fi
  if [[ "$output" != *"$expected"* ]]; then
    echo "$output" >&2
    return 1
  fi
}

witness 'Invalid_CronJob' '' | expect_rejected 'spec.cronJobName'
witness nightly-export '      timeoutSeconds: 0' | expect_rejected 'timeoutSeconds'
witness nightly-export '  gracePeriodSeconds: -1' | expect_rejected 'gracePeriodSeconds'
witness nightly-export $'    - name: export-size\n      type: custom\n      config: {}' \
  | expect_rejected 'Duplicate value'
