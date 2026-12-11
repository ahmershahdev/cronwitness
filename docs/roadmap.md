# CronWitness roadmap

GitHub milestones use the same names and dates. A milestone is done when every item is ticked, CI is green on `main`
and the README describes what now works. Each item is one pull request, or several if it would pass the size limit.

## M1 MVP: confirm one job

Target: 2027-08-15. A job that exits 0 with no output is reported as contradicted.

- [ ] Project skeleton with uv, ruff, mypy, pytest and CI
- [ ] `Witness` resource with schema validation
- [ ] Detect finished runs of a CronJob, including after an operator restart
- [ ] SQL check for row counts and newest timestamp on PostgreSQL
- [ ] Object storage check for existence, size and age
- [ ] Verdict in the status and as a Kubernetes event, proven on kind

## M2 Missed, late and stuck runs

Target: 2027-08-29. Every way a schedule can go wrong.

- [ ] Expected run times from the schedule, time zone and suspend flag
- [ ] Missed, late, overlapping and stuck runs with clear reasons
- [ ] HTTP and MySQL checks behind the same interface
- [ ] Credentials from Secrets, with a test that they never reach logs
- [ ] Time tests for daylight saving changes and controller downtime

## M3 History and anomalies

Target: 2027-09-12. Compare each run with the ones before it.

- [ ] TimescaleDB store with migrations and retention
- [ ] Duration and output baselines per job
- [ ] Explainable anomaly verdicts with the numbers shown
- [ ] FastAPI service with typed models, pagination and an OpenAPI document
- [ ] Accuracy report on a labelled set of normal and broken runs

## M4 Headlamp plugin and alerts

Target: 2027-09-26. See it where you already look at the cluster.

- [ ] Headlamp plugin: list of witnessed jobs with the latest verdict
- [ ] Job page with run history, output trend and check details
- [ ] A panel on the built-in CronJob page
- [ ] Prometheus metrics and alert rules
- [ ] Webhook notifications on a changed verdict
- [ ] Component tests and a browser run against kind

## M5 Packaging and v1.0.0

Target: 2027-10-10. Someone else can install it from Artifact Hub.

- [ ] Helm chart with a values schema and least-privilege RBAC
- [ ] Signed multi-arch images with an SBOM
- [ ] Packaged Headlamp plugin with a checksum
- [ ] Guide for writing a custom check, with a working example
- [ ] kind demo with a healthy job and a silently broken one
- [ ] Artifact Hub listings and the v1.0.0 release
