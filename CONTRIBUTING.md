# Contributing to CronWitness

The plan is in [docs/roadmap.md](docs/roadmap.md), and the design and full rules are in [AGENTS.md](AGENTS.md). For a
change that is not on the roadmap, open an issue first.

1. Branch from `main` with a name such as `feat/short-name` or `fix/short-name`.
2. Make one coherent change and add tests for it.
3. Run `uv sync --locked --no-build` to install the development dependencies, then run `uv run ruff check`,
   `uv run ruff format --check`, `uv run mypy` and `uv run pytest`.
4. Run `bash scripts/check-pr.sh origin/main` to check the size and commit rules.
5. Open a pull request and fill in the template. It is squash merged when the checks pass and all threads are resolved.

## Headlamp plugin checks

Use Node.js 24 and npm 11 to match CI. From the repository root, run:

```sh
npm --prefix headlamp ci --ignore-scripts
npm --prefix headlamp run typecheck
npm --prefix headlamp test
npm --prefix headlamp run build
```

The [kind demo](docs/demo.md) provides synthetic exports. The CI browser test exercises the compiled plugin in
Headlamp with Kubernetes read-only permissions. Keep credentials, production data, and logs out of fixtures.

## Docs and releases

Install instructions and configuration examples belong in [docs](docs). Update the README and catalog
documentation when an interface changes. Release scripts verify checksums and Sigstore signatures before
publishing package versions. Use a [private report](SECURITY.md) for suspected security issues.

## Limits

| Rule | Limit |
| --- | --- |
| Changed lines in a pull request | 400 |
| Changed lines in a commit | 250 |
| Commit subject | 72 characters, imperative, no full stop |

Lock files and generated files do not count. Split larger work into pull requests that each leave `main` working.

Comments explain a non-obvious reason or constraint. Remove comments that repeat the code.
