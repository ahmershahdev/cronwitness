# Verdict accuracy on synthetic runs

Each case replays a labelled PostgreSQL export with its own healthy history.
The operator rules require at least 100 rows and a newest row at most 180 seconds old.
All fixture Jobs complete successfully.

Verdicts matched **17 of 20 labels (85%)**.

| Label | Confirmed | Doubtful | Contradicted | Unverified |
| --- | ---: | ---: | ---: | ---: |
| Confirmed | 5 | 2 | 0 | 0 |
| Doubtful | 1 | 5 | 0 | 0 |
| Contradicted | 0 | 0 | 5 | 0 |
| Unverified | 0 | 0 | 0 | 2 |

## Disagreements

| Scenario | Label | Verdict |
| --- | --- | --- |
| Approved throughput increase | Confirmed | Doubtful |
| Approved duration increase | Confirmed | Doubtful |
| Unusual output before the fifth sample | Doubtful | Confirmed |

The approved workload changes fell outside their historical ranges.
During a cold start the detector uses configured limits until five samples exist.

Regenerate with `uv run python scripts/report_accuracy.py`.
The [fixture labels](../tests/fixtures/labelled-runs.json) are checked in.
