import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import text

from cronwitness.operator.runs import Run
from cronwitness.store.database import RunStore, WitnessIdentity, database_engine, database_url


def test_invalid_store_url_hides_input() -> None:
    with pytest.raises(ValueError, match="requires a PostgreSQL connection URL") as error:
        database_url("mysql://fixture:fixture-secret@example.test/output")
    assert "fixture-secret" not in str(error.value)


def test_timescale_history_is_deduplicated_and_scoped() -> None:
    dsn = os.environ.get("CRONWITNESS_TEST_STORE_DSN")
    if not dsn:
        pytest.skip("requires the disposable TimescaleDB fixture")
    engine = database_engine(dsn)
    try:
        store = RunStore(engine)
        identity = WitnessIdentity(str(uuid4()), "exports", "daily", "export")
        finished = datetime.now(UTC).isoformat()
        healthy = Run(
            jobName="job",
            jobUid=str(uuid4()),
            cronJobUid="cron-job",
            startedAt=None,
            finishedAt=finished,
            kubernetesOutcome="Complete",
            verdict="Confirmed",
        )
        assert store.save(identity, [healthy]) == [healthy]
        conflicting = healthy.copy()
        conflicting["verdict"] = "Contradicted"
        assert store.save(identity, [conflicting]) == [healthy]
        assert store.history(identity.uid) == [healthy]
        assert store.history(identity.uid, cron_job_uid="cron-job", confirmed_only=True) == [
            healthy
        ]
        assert store.history(identity.uid, before=datetime.fromisoformat(finished)) == []
        assert (
            store.history(
                identity.uid,
                before=datetime.fromisoformat(finished),
                before_job_uid=healthy["jobUid"],
            )
            == []
        )
        assert store.history(str(uuid4())) == []
        latest = store.latest_witnesses(namespace="exports", limit=1)
        assert latest[0].identity == identity
        assert latest[0].run == healthy
        shared = WitnessIdentity(str(uuid4()), "exports", "race-fixture", "export")
        barrier = Barrier(3, timeout=10)

        def save_simultaneously(run: Run) -> list[Run]:
            barrier.wait()
            return store.save(shared, [run])

        with ThreadPoolExecutor(max_workers=3) as workers:
            winners = list(workers.map(save_simultaneously, [healthy, conflicting, healthy]))
        assert winners[0] in ([healthy], [conflicting])
        assert all(result == winners[0] for result in winners)
        assert store.history(shared.uid) == winners[0]
        with engine.connect() as connection:
            assert connection.scalar(
                text(
                    "SELECT EXISTS (SELECT FROM timescaledb_information.hypertables "
                    "WHERE hypertable_name = 'witness_runs')"
                )
            )
            assert (
                connection.scalar(
                    text(
                        "SELECT config ->> 'drop_after' FROM timescaledb_information.jobs "
                        "WHERE hypertable_name = 'witness_runs' AND proc_name = 'policy_retention'"
                    )
                )
                == "90 days"
            )
    finally:
        engine.dispose()
