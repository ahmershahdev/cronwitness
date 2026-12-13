# CronWitness roadmap

GitHub milestones use the same names and dates. A milestone is done when every item is ticked, CI is green on `main`
and the README describes what now works. Each item is one pull request, or several if it would pass the size limit.

## M1 MVP: confirm one job

Target: 2027-08-15. A job that exits 0 with no output is reported as contradicted.

- [x] Project skeleton with uv, ruff, mypy, pytest and CI
- [x] `Witness` resource with schema validation
- [x] Detect finished runs of a CronJob, including after an operator restart
- [x] SQL check for row counts and newest timestamp on PostgreSQL
- [x] Object storage check for existence, size and age
- [x] Verdict in the status and as a Kubernetes event, proven on kind

## M2 Missed, late and stuck runs

Target: 2027-08-29. Every way a schedule can go wrong.

- [x] Expected run times from the schedule, time zone and suspend flag
- [x] Missed, late, overlapping and stuck runs with clear reasons
- [x] HTTP and MySQL checks behind the same interface
- [x] Credentials from Secrets, with a test that they never reach logs
- [x] Time tests for daylight saving changes and controller downtime

## M3 History and anomalies

Target: 2027-09-12. Compare each run with the ones before it.

- [x] TimescaleDB store with migrations and retention
- [x] Duration and output baselines per job
- [x] Explainable anomaly verdicts with the numbers shown
- [x] FastAPI service with typed models, pagination and an OpenAPI document
- [x] Accuracy report on a labelled set of normal and broken runs

## M4 Headlamp plugin and alerts

Target: 2027-09-26. See it where you already look at the cluster.

- [x] Headlamp plugin: list of witnessed jobs with the latest verdict
- [x] Job page with run history, output trend and check details
- [x] A panel on the built-in CronJob page
- [x] Prometheus metrics and alert rules
- [x] Webhook notifications on a changed verdict
- [x] Component tests and a browser run against kind

## M5 Packaging and v1.0.0

Target: 2027-10-10. Someone else can install it from Artifact Hub.

- [x] Helm chart with a values schema and least-privilege RBAC
- [x] Signed multi-arch images with an SBOM
- [x] Packaged Headlamp plugin with a checksum
- [x] Guide for writing a custom check, with a working example
- [x] kind demo with a healthy job and a silently broken one
- [x] v1.0.0 release
- [x] Artifact Hub listings
- [x] Responsive project website with installation and maintainer information
