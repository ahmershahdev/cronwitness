# Run the kind demo

From the repository root, use Docker, kind, kubectl, Helm, jq, and Bash to run the demo.

```sh
bash scripts/demo-kind.sh
```

The script creates a dedicated cluster called `cronwitness-demo`, installs the Helm chart, and runs two Jobs
from the same suspended CronJob. Both Jobs commit their SQL transaction and exit successfully.

| Job | Kubernetes result | Rows written | CronWitness verdict |
| --- | --- | ---: | --- |
| `export-healthy` | Complete | 3 | Confirmed |
| `export-empty` | Complete | 0 | Contradicted |

The Witness uses a PostgreSQL role with `SELECT` access. The disposable database accepts connections inside the
demo cluster. The script checks both verdict Events and leaves the cluster available for inspection.

```sh
kubectl --kubeconfig dist/kind-demo/kubeconfig get witness nightly-export -o yaml
kubectl --kubeconfig dist/kind-demo/kubeconfig get events --field-selector involvedObject.name=nightly-export
kind delete cluster --name cronwitness-demo
```
