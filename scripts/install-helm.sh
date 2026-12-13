#!/usr/bin/env bash
set -euo pipefail

archive="$RUNNER_TEMP/helm-v4.3.3-linux-amd64.tar.gz"
curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
  https://get.helm.sh/helm-v4.3.3-linux-amd64.tar.gz --output "$archive"
echo "6cdf79e68da335e67f615c89c9ff090ff4733dbfef5ee8fd5f93ffbdd7460656  $archive" | sha256sum --check
tar -xzf "$archive" --directory "$RUNNER_TEMP" linux-amd64/helm
echo "$RUNNER_TEMP/linux-amd64" >> "$GITHUB_PATH"
