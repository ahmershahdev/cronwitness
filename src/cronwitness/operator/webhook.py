from dataclasses import dataclass, field
from datetime import datetime
from hashlib import sha256
from typing import TypedDict

from httpx import URL, Client, HTTPError, InvalidURL
from pydantic import SecretStr

from cronwitness.checks.base import Verdict
from cronwitness.operator.runs import Run
from cronwitness.store.database import WitnessIdentity


class NotificationCursor(TypedDict):
    jobUid: str
    finishedAt: str
    verdict: Verdict


@dataclass(frozen=True)
class WebhookTarget:
    url: str
    token: SecretStr | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        try:
            url = URL(self.url)
        except InvalidURL:
            raise ValueError("Invalid CronWitness webhook URL") from None
        if url.scheme not in {"http", "https"} or not url.host or url.userinfo:
            raise ValueError("A webhook requires an HTTP or HTTPS URL without user credentials")
        if self.token is not None and url.scheme != "https":
            raise ValueError("A webhook with a bearer token requires HTTPS")


def notify_change(
    target: WebhookTarget,
    witness: WitnessIdentity,
    runs: list[Run],
    cursor: NotificationCursor | None,
) -> tuple[NotificationCursor | None, str | None]:
    verified = [
        NotificationCursor(jobUid=run["jobUid"], finishedAt=run["finishedAt"], verdict=verdict)
        for run in runs
        if (verdict := run.get("verdict")) is not None
    ]
    if not verified:
        return cursor, None
    if cursor is None:
        return verified[-1], None

    for candidate in verified:
        order = (datetime.fromisoformat(candidate["finishedAt"]), candidate["jobUid"])
        acknowledged = (datetime.fromisoformat(cursor["finishedAt"]), cursor["jobUid"])
        if order <= acknowledged:
            continue
        if candidate["verdict"] == cursor["verdict"]:
            cursor = candidate
            continue

        key = sha256(f"{witness.uid}/{candidate['jobUid']}".encode()).hexdigest()
        headers = {"Idempotency-Key": key}
        if target.token is not None:
            headers["Authorization"] = f"Bearer {target.token.get_secret_value()}"
        payload = {
            "eventId": key,
            "namespace": witness.namespace,
            "witness": witness.name,
            "cronJob": witness.cron_job_name,
            "previousVerdict": cursor["verdict"],
            **candidate,
        }
        try:
            with Client(timeout=5, follow_redirects=False, trust_env=False) as client:
                client.post(target.url, json=payload, headers=headers).raise_for_status()
        except HTTPError:
            return cursor, "Webhook delivery failed and will be retried"
        return candidate, None
    return cursor, None
