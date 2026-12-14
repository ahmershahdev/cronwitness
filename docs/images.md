# Container images

The image workflow builds for `linux/amd64` and `linux/arm64`. It attaches an SPDX SBOM and SLSA provenance to
each platform and signs the multi-platform digest with Sigstore. A version tag publishes the matching image tag.
Running the workflow on `main` publishes a build under the commit's `sha-` tag.

Verify a versioned image by digest with Cosign and inspect its attached SBOM. Substitute the release version and
the digest from the image workflow's summary.

```sh
version=1.0.3
digest='<sha256 digest from the workflow>'
reference="ghcr.io/ahmershahdev/cronwitness@$digest"
cosign verify \
  --certificate-identity "https://github.com/ahmershahdev/cronwitness/.github/workflows/images.yml@refs/tags/v$version" \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com "$reference"
docker buildx imagetools inspect "$reference" --format '{{json .SBOM}}'
```
