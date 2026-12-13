import json
from functools import partial

import pytest
from httpx import Client, MockTransport, Request, Response
from pydantic import SecretStr

from cronwitness.checks.base import Verdict
from cronwitness.operator.runs import Run
from cronwitness.operator.webhook import WebhookTarget, notify_change
from cronwitness.store.database import WitnessIdentity

WITNESS = WitnessIdentity("witness-uid", "default", "daily", "export")


def run(minute: int, verdict: Verdict) -> Run:
    return Run(
        jobUid=str(minute),
        jobName=f"job-{minute}",
        cronJobUid="cron",
        startedAt=None,
        finishedAt=f"2026-12-13T04:{minute:02}:00Z",
        kubernetesOutcome="Complete",
        verdict=verdict,
    )


def test_sends_only_changed_verdicts_and_retries_with_the_same_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests: list[Request] = []

    def receive(request: Request) -> Response:
        requests.append(request)
        return Response(503 if len(requests) == 1 else 204)

    monkeypatch.setattr(
        "cronwitness.operator.webhook.Client", partial(Client, transport=MockTransport(receive))
    )
    target = WebhookTarget("https://alerts.test/receive", SecretStr("fixture"))
    first = run(1, "Confirmed")
    cursor, error = notify_change(target, WITNESS, [first], None)
    assert error is None and requests == []
    same = run(2, "Confirmed")
    cursor, error = notify_change(target, WITNESS, [first, same], cursor)
    assert cursor is not None and cursor["jobUid"] == "2"
    assert error is None and requests == []

    changed = run(3, "Contradicted")
    retry, error = notify_change(target, WITNESS, [first, same, changed], cursor)
    assert retry == cursor
    assert error is not None
    delivered, error = notify_change(target, WITNESS, [first, same, changed], retry)
    assert delivered is not None and delivered["verdict"] == "Contradicted"
    assert error is None
    assert requests[0].headers["Idempotency-Key"] == requests[1].headers["Idempotency-Key"]
    assert requests[0].headers["Authorization"] == "Bearer fixture"
    payload = json.loads(requests[1].content)
    assert payload["previousVerdict"] == "Confirmed"
    assert payload["verdict"] == "Contradicted"
    assert "fixture" not in requests[1].content.decode()
    assert notify_change(target, WITNESS, [first, same, changed], delivered) == (delivered, None)
    assert len(requests) == 2


def test_bearer_tokens_require_a_secure_webhook() -> None:
    with pytest.raises(ValueError, match="requires HTTPS"):
        WebhookTarget("http://alerts.test/receive", SecretStr("fixture"))
