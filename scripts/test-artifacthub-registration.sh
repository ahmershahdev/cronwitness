#!/usr/bin/env bash
set -euo pipefail

fixture=$(mktemp -d)
trap 'rm -f -- "$fixture/curl" "$fixture/requests"; rmdir -- "$fixture"' EXIT
cat >"$fixture/curl" <<'BASH'
#!/usr/bin/env bash
set -euo pipefail

data=
for ((i=1; i<$#; i++)); do
  if [[ "${!i}" == --data || "${!i}" == --data-urlencode ]]; then
    next=$((i+1))
    data=${!next}
  fi
done
case "${!#}" in
  https://artifacthub.io/api/v1/users/profile)
    echo '{"alias":"fixture-owner"}'
    ;;
  https://artifacthub.io/api/v1/repositories/search)
    if [[ "$FIXTURE_MODE" == fresh ]]; then
      echo '[]'
    elif [[ "$FIXTURE_MODE" == conflict ]]; then
      echo '[{"kind":0,"user_alias":"another-owner"}]'
    elif [[ "$data" == url=oci:* ]]; then
      echo '[{"kind":0,"user_alias":"fixture-owner"}]'
    else
      echo '[{"kind":21,"user_alias":"fixture-owner","branch":"main"}]'
    fi
    ;;
  https://artifacthub.io/api/v1/repositories/user)
    echo "$data" >>"$FIXTURE_REQUESTS"
    echo 201
    ;;
  *)
    exit 1
    ;;
esac
BASH
chmod +x "$fixture/curl"
export PATH="$fixture:$PATH"
export FIXTURE_REQUESTS="$fixture/requests"
export ARTIFACTHUB_API_KEY_ID=fixture-id ARTIFACTHUB_API_KEY_SECRET=fixture-secret

FIXTURE_MODE=fresh bash scripts/register-artifacthub.sh
jq -es '
  length == 2
  and (.[0] | .kind == 0 and .name == "cronwitness"
    and .url == "oci://ghcr.io/ahmershahdev/charts/cronwitness")
  and (.[1] | .kind == 21 and .name == "cronwitness-headlamp" and .branch == "main"
    and .url == "https://github.com/ahmershahdev/cronwitness/catalog/headlamp")
' "$FIXTURE_REQUESTS"
: >"$FIXTURE_REQUESTS"

FIXTURE_MODE=owned bash scripts/register-artifacthub.sh
[[ ! -s "$FIXTURE_REQUESTS" ]]
if FIXTURE_MODE=conflict bash scripts/register-artifacthub.sh; then
  echo 'A conflicting registration should fail.' >&2
  exit 1
fi
[[ ! -s "$FIXTURE_REQUESTS" ]]
