# CronWitness Helm chart

CronWitness verifies the output of Kubernetes CronJobs. Install the chart into the namespace containing the
CronJobs you want to verify, then create Witness resources in that namespace.

See the [installation guide](https://github.com/ahmershahdev/cronwitness/blob/main/docs/install.md) for Secret
permissions, history storage and Prometheus metrics. The
[kind demo](https://github.com/ahmershahdev/cronwitness/blob/main/docs/demo.md) checks a healthy and an empty export.
