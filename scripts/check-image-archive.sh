#!/usr/bin/env bash
set -euo pipefail

archive=$1
index=$(tar -xOf "$archive" index.json)
index_digest=$(jq -r '.manifests[] | select(.mediaType == "application/vnd.oci.image.index.v1+json") | .digest' <<<"$index")
if [[ -n "$index_digest" ]]; then
  index=$(tar -xOf "$archive" "blobs/sha256/${index_digest#sha256:}")
fi
for architecture in amd64 arm64; do
  image=$(jq -er --arg arch "$architecture" \
    '.manifests[] | select(.platform.os == "linux" and .platform.architecture == $arch) | .digest' <<<"$index")
  attestation=$(jq -er --arg image "$image" \
    '.manifests[] | select(.annotations["vnd.docker.reference.digest"] == $image) | .digest' <<<"$index")
  manifest=$(tar -xOf "$archive" "blobs/sha256/${attestation#sha256:}")
  jq -e '
    [.layers[].annotations["in-toto.io/predicate-type"] | strings]
    | any(. == "https://spdx.dev/Document") and any(startswith("https://slsa.dev/provenance/"))
  ' <<<"$manifest"
  sbom=$(jq -er '.layers[] | select(.annotations["in-toto.io/predicate-type"] == "https://spdx.dev/Document") | .digest' <<<"$manifest")
  tar -xOf "$archive" "blobs/sha256/${sbom#sha256:}" | jq -e '
    .predicate.packages
    | any(.[]; any(.externalRefs[]?; .referenceLocator | startswith("pkg:apk/alpine/")))
      and any(.[]; .name == "cronwitness")
      and all(.[]; (.name | ascii_downcase) != "pip")
  '
done
