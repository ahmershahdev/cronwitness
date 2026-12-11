# AGENTS.md: CronWitness

Brief for coding agents and contributors. Read it before any work. The README is the public summary and
`docs/roadmap.md` holds the tasks.

## What we are building

Checks that scheduled jobs did their work, not only that they exited with zero.

A nightly export hits an empty table, writes a zero-byte file and exits 0. Kubernetes marks the Job complete and every
dashboard stays green. Monitoring usually watches for missed and failed runs, not for what the job was supposed to
produce, so silent failures are found by whoever needed the data.

## Design

- API group `cronwitness.ahmershah.dev`, version `v1alpha1`
- `Witness`: the CronJob it watches, a list of expectations, a grace period. Results go to the status and the store
- A run has two separate results: did Kubernetes finish it, and did it produce what was expected
- Verdicts: `Confirmed`, `Doubtful` (unusual but inside the limits), `Contradicted`, `Unverified` (the check could not
  run)
- Checks are plugins with one interface, a timeout and read-only credentials
- Anomaly rules are simple and explainable (median and spread of past runs). Always show the numbers behind a verdict
- No anomaly verdict before a job has enough history
- Expected times follow the CronJob's schedule, time zone, concurrency policy and suspend flag
- Layers: `checks/`, `verdicts/` (pure functions), `operator/` (Kopf), `api/` (FastAPI), `store/`, `headlamp/`
  (TypeScript)

## Stack

Python 3.13, FastAPI, Kopf, Pydantic, SQLAlchemy, Alembic, TimescaleDB, uv, TypeScript, React, Headlamp plugin SDK,
Helm, kind, GitHub Actions.

Out of scope: scheduling or running jobs, replacing workflow engines, log storage, general pod monitoring.

## How to work

1. Take the first open item in the current milestone in `docs/roadmap.md`. Do not start a later milestone early.
2. Check the current docs and stable versions of every library and Kubernetes API you touch. Do not rely on memory.
3. Create a branch from an up-to-date `main`: `feat/`, `fix/`, `docs/`, `test/`, `ci/` or `chore/` plus a short name.
4. Write the change and its tests, then run `uv run ruff check`, `uv run ruff format --check`, `uv run mypy` and `uv
   run pytest`.
5. Open a pull request, tick the roadmap item in it, and update the README if behaviour changed.

## Rules

- Every commit reaches `main` through a pull request. Never push to `main`. Squash merge only, linear history, threads
  resolved.
- Keep pull requests small to medium: one roadmap item, at most 400 changed lines. Keep each commit to one coherent
  change of at most 250 lines. Lock files and generated files do not count. CI enforces both limits.
- Split a larger item into several pull requests that each leave `main` working.
- Commit subjects are short and imperative, at most 72 characters, with no full stop. No `Co-Authored-By` lines and no
  tool attribution lines.
- No redundant comments. Comment only a non-obvious reason or constraint, never what the code already says. No
  commented-out code, banner comments or TODO notes; use an issue.
- Every behaviour change ships with tests. A bug fix starts with a test that fails.
- Tests never call a real external service. Use containers, kind or small fixtures.
- Add a dependency only when it saves real work, and say why in the pull request.
- Grant the least permission that works, and explain each new permission in the pull request.
- No secrets, tokens, real customer data or personal notes in the repository.
- Claim only what works. Do not describe a planned feature as finished.
- Do not open issues, pull requests or comments on any upstream project unless the owner asks for that exact action.
