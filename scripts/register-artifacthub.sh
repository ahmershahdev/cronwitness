#!/usr/bin/env bash
set -euo pipefail
if [[ -z "$ARTIFACTHUB_API_KEY_ID" || -z "$ARTIFACTHUB_API_KEY_SECRET" ]]; then
  echo 'Both Artifact Hub API key secrets are required.' >&2
  exit 1
fi

api='https://artifacthub.io/api/v1'
request() {
  curl --fail --silent --show-error --proto '=https' --max-time 30 \
    --header "X-API-KEY-ID: $ARTIFACTHUB_API_KEY_ID" \
    --header "X-API-KEY-SECRET: $ARTIFACTHUB_API_KEY_SECRET" "$@"
}

profile=$(request "$api/users/profile")
owner=$(jq -er '.alias | select(type == "string" and length > 0)' <<<"$profile")

register() {
  local kind=$1 name=$2 display_name=$3 url=$4 branch=$5
  local existing payload result
  existing=$(curl --fail --silent --show-error --proto '=https' --max-time 30 \
    --get --data-urlencode "url=$url" "$api/repositories/search")
  if jq -e '(. // []) | length > 0' <<<"$existing" >/dev/null; then
    if jq -e --arg owner "$owner" --argjson kind "$kind" --arg branch "$branch" \
      'any(.[]; .user_alias == $owner and .kind == $kind and (.branch // "") == $branch)' \
      <<<"$existing" >/dev/null; then
      echo "$name is already registered to this account."
      return
    fi
    echo "$name has a conflicting Artifact Hub registration." >&2
    return 1
  fi

  payload=$(jq -cn --argjson kind "$kind" --arg name "$name" --arg display_name "$display_name" \
    --arg url "$url" --arg branch "$branch" \
    '{kind: $kind, name: $name, display_name: $display_name, url: $url}
     + (if $branch == "" then {} else {branch: $branch} end)')
  result=$(request --header 'Content-Type: application/json' --data "$payload" \
    --output /dev/null --write-out '%{http_code}' "$api/repositories/user")
  if [[ "$result" != 201 ]]; then
    echo "Artifact Hub returned HTTP $result while registering $name." >&2
    return 1
  fi
  echo "Registered $name on Artifact Hub."
}

register 0 cronwitness CronWitness 'oci://ghcr.io/ahmershahdev/charts/cronwitness' ''
register 21 cronwitness-headlamp 'CronWitness for Headlamp' \
  'https://github.com/ahmershahdev/cronwitness/catalog/headlamp' main
