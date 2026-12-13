import json
import logging
from asyncio import run
from base64 import b64encode
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from pydantic import SecretStr

from cronwitness.checks.base import CheckContext, Observation, run_check
from cronwitness.checks.http import http
from cronwitness.operator.credentials import (
    CHECK_TYPE_LABEL,
    CredentialUnavailable,
    read_secret,
)
from cronwitness.operator.verification import CHECKS, verify_expectation

FIXTURE_VALUE = "credential-value-for-tests"


def test_resolves_only_the_requested_namespaced_secret_and_check_type() -> None:
    api = MagicMock()
    api.read_namespaced_secret.return_value = SimpleNamespace(
        metadata=SimpleNamespace(labels={CHECK_TYPE_LABEL: "postgres"}),
        data={"dsn": b64encode(FIXTURE_VALUE.encode()).decode()},
    )
    credential = read_secret(api, "exports", "reader", "dsn", "postgres", 2)
    assert credential.get_secret_value() == FIXTURE_VALUE
    assert FIXTURE_VALUE not in repr(credential)
    api.read_namespaced_secret.assert_called_once_with("reader", "exports", _request_timeout=2)
    with pytest.raises(CredentialUnavailable):
        read_secret(api, "exports", "reader", "dsn", "http", 2)


@pytest.mark.parametrize("source_fails", [False, True])
def test_credentials_stay_out_of_logs_and_results(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, source_fails: bool
) -> None:
    caplog.set_level(logging.DEBUG)

    def resolve(name: str, key: str, check_type: str, timeout: int) -> SecretStr:
        assert (name, key, check_type, timeout) == ("reader", "dsn", "fixture", 1)
        if source_fails:
            api = MagicMock()
            api.read_namespaced_secret.side_effect = RuntimeError(FIXTURE_VALUE)
            return read_secret(api, "exports", name, key, check_type, timeout)
        return SecretStr(FIXTURE_VALUE)

    async def fail(config: object, context: CheckContext) -> Observation:
        assert context.credential is not None
        raise RuntimeError(context.credential.get_secret_value())

    monkeypatch.setitem(CHECKS, "fixture", fail)
    result = run(
        verify_expectation(
            {
                "name": "output",
                "type": "fixture",
                "timeoutSeconds": 1,
                "config": {},
                "secretKeyRef": {"name": "reader", "key": "dsn"},
            },
            datetime.now(UTC),
            resolve,
        )
    )
    assert result["verdict"] == "Unverified"
    assert FIXTURE_VALUE not in caplog.text + str(result)


def test_http_does_not_forward_the_secret_to_a_different_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    factory = MagicMock()
    monkeypatch.setattr("cronwitness.checks.http.AsyncClient", factory)
    secret = SecretStr(json.dumps({"url": "https://exports.test/report", "token": FIXTURE_VALUE}))
    context = CheckContext(datetime.now(UTC), 1, secret)
    result = run(run_check(http, {"url": "https://outside.test/report"}, context))
    assert result.verdict == "Unverified"
    factory.assert_not_called()
