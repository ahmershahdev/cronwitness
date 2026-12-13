import json
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from cronwitness.api.app import app, get_store
from cronwitness.api.pagination import decode_cursor
from cronwitness.operator.runs import Run
from cronwitness.store.database import LatestWitness, RunStore, WitnessIdentity

FINISHED = datetime(2026, 12, 13, tzinfo=UTC)


def result(job_uid: str) -> Run:
    return Run(
        jobUid=job_uid,
        jobName="export",
        cronJobUid="cron",
        startedAt=None,
        finishedAt=FINISHED.isoformat(),
        kubernetesOutcome="Complete",
        verdict="Confirmed",
    )


@pytest.fixture
def client() -> Iterator[tuple[TestClient, Mock]]:
    store = Mock(spec=RunStore)
    app.dependency_overrides[get_store] = lambda: store
    try:
        with TestClient(app) as api:
            yield api, store
    finally:
        app.dependency_overrides.clear()


def test_run_page_uses_timestamp_and_job_uid(client: tuple[TestClient, Mock]) -> None:
    api, store = client
    store.history.side_effect = [[result("2"), result("1")], [result("1")]]
    path = "/v1/witnesses/witness-1/runs"
    body = api.get(path, params={"limit": 1}).json()
    assert body["items"] == [result("2")]
    position = decode_cursor(body["nextCursor"])
    assert position is not None and position.uid == "2"
    assert api.get(path, params={"limit": 1, "cursor": body["nextCursor"]}).json() == {
        "items": [result("1")],
        "nextCursor": None,
    }
    store.history.assert_called_with("witness-1", limit=2, before=FINISHED, before_job_uid="2")


def test_witness_list_preserves_namespace_filter(client: tuple[TestClient, Mock]) -> None:
    api, store = client
    store.latest_witnesses.return_value = [
        LatestWitness(WitnessIdentity("uid", "exports", "daily", "export"), result("job"))
    ]
    response = api.get("/v1/witnesses", params={"namespace": "exports"})
    assert response.status_code == 200
    assert response.json()["items"][0]["latestRun"]["verdict"] == "Confirmed"
    store.latest_witnesses.assert_called_once_with(namespace="exports", limit=26, before=None)


def test_rejects_invalid_cursor_and_page_sizes(client: tuple[TestClient, Mock]) -> None:
    api, store = client
    assert api.get("/v1/witnesses", params={"cursor": "!"}).status_code == 422
    assert api.get("/v1/witnesses", params={"limit": 101}).status_code == 422
    store.latest_witnesses.assert_not_called()


def test_openapi_document_matches_the_served_contract(client: tuple[TestClient, Mock]) -> None:
    api, _ = client
    schema = json.loads(Path("docs/generated/openapi.json").read_text(encoding="utf-8"))
    assert api.get("/openapi.json").json() == schema
