"""Combine verification results independently of Kubernetes."""

from collections.abc import Iterable

from cronwitness.checks.base import Verdict


def combined_verdict(verdicts: Iterable[Verdict]) -> Verdict:
    results = set(verdicts)
    priority: tuple[Verdict, ...] = ("Contradicted", "Unverified", "Doubtful", "Confirmed")
    for verdict in priority:
        if verdict in results:
            return verdict
    return "Unverified"
