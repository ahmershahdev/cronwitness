# Install CronWitness

The Helm chart installs the Witness CRD and one operator in the release namespace. Build the image locally and
load it into a running kind cluster.

```sh
docker build -t cronwitness:dev .
kind load docker-image cronwitness:dev
helm upgrade --install cronwitness charts/cronwitness --namespace default --wait \
  --set image.repository=cronwitness --set image.tag=dev --set image.pullPolicy=Never
```

Create Witnesses in the release namespace. The chart writes Witness status and Events and reads CronJobs and Jobs.
For checks that refer to Secrets, set `operator.secretNames` to the specific Secret names the operator can read.
Set `operator.envFromSecret` to an existing Secret name to supply environment settings to the operator.
The service account has no API access to that environment Secret unless it also appears in `operator.secretNames`.

Helm retains the Witness CRD and its resources on uninstall. Apply the CRD from the new chart before upgrading if
its schema changes.
