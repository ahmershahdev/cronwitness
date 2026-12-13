from dataclasses import dataclass
from datetime import datetime
from typing import cast

from sqlalchemy import Column, DateTime, MetaData, Table, Text, create_engine, select, tuple_
from sqlalchemy.dialects.postgresql import JSONB, distinct_on, insert
from sqlalchemy.engine import URL, Engine, make_url
from sqlalchemy.exc import SQLAlchemyError

from cronwitness.operator.runs import Run

METADATA = MetaData()
RUNS = Table(
    "witness_runs",
    METADATA,
    Column("witness_uid", Text, primary_key=True),
    Column("finished_at", DateTime(timezone=True), primary_key=True),
    Column("job_uid", Text, primary_key=True),
    Column("namespace", Text, nullable=False),
    Column("witness_name", Text, nullable=False),
    Column("cron_job_name", Text, nullable=False),
    Column("cron_job_uid", Text, nullable=False),
    Column("result", JSONB, nullable=False),
)


@dataclass(frozen=True)
class WitnessIdentity:
    uid: str
    namespace: str
    name: str
    cron_job_name: str


@dataclass(frozen=True)
class LatestWitness:
    identity: WitnessIdentity
    run: Run


def database_url(dsn: str) -> URL:
    try:
        url = make_url(dsn)
        if url.get_backend_name() != "postgresql":
            raise ValueError()
        return url.set(drivername="postgresql+psycopg")
    except (SQLAlchemyError, ValueError):
        raise ValueError("The run store requires a PostgreSQL connection URL") from None


def database_engine(dsn: str) -> Engine:
    return create_engine(
        database_url(dsn),
        hide_parameters=True,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5, "options": "-c statement_timeout=10000"},
    )


class RunStore:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def save(self, witness: WitnessIdentity, runs: list[Run]) -> list[Run]:
        entries = {
            (datetime.fromisoformat(run["finishedAt"]), run["jobUid"]): run
            for run in runs
            if "verdict" in run
        }
        if not entries:
            return runs
        try:
            with self.engine.begin() as connection:
                connection.execute(
                    insert(RUNS).on_conflict_do_nothing(index_elements=list(RUNS.primary_key)),
                    [
                        {
                            "witness_uid": witness.uid,
                            "finished_at": finished,
                            "job_uid": job,
                            "namespace": witness.namespace,
                            "witness_name": witness.name,
                            "cron_job_name": witness.cron_job_name,
                            "cron_job_uid": run["cronJobUid"],
                            "result": run,
                        }
                        for (finished, job), run in entries.items()
                    ],
                )
                rows = connection.execute(
                    select(RUNS.c.finished_at, RUNS.c.job_uid, RUNS.c.result).where(
                        RUNS.c.witness_uid == witness.uid,
                        tuple_(RUNS.c.finished_at, RUNS.c.job_uid).in_(list(entries)),
                    )
                )
                saved = {(row.finished_at, row.job_uid): cast(Run, row.result) for row in rows}
        except SQLAlchemyError:
            raise RuntimeError("Could not persist Witness run history") from None
        return [
            saved.get((datetime.fromisoformat(run["finishedAt"]), run["jobUid"]), run)
            for run in runs
        ]

    def history(
        self,
        witness_uid: str,
        *,
        limit: int = 100,
        before: datetime | None = None,
        before_job_uid: str | None = None,
        cron_job_uid: str | None = None,
        confirmed_only: bool = False,
    ) -> list[Run]:
        query = (
            select(RUNS.c.result)
            .where(RUNS.c.witness_uid == witness_uid)
            .order_by(RUNS.c.finished_at.desc(), RUNS.c.job_uid.desc())
            .limit(limit)
        )
        if before is not None and before_job_uid is not None:
            query = query.where(
                tuple_(RUNS.c.finished_at, RUNS.c.job_uid) < (before, before_job_uid)
            )
        elif before is not None:
            query = query.where(RUNS.c.finished_at < before)
        if cron_job_uid is not None:
            query = query.where(RUNS.c.cron_job_uid == cron_job_uid)
        if confirmed_only:
            query = query.where(
                RUNS.c.result["verdict"].astext == "Confirmed",
                RUNS.c.result["kubernetesOutcome"].astext == "Complete",
            )
        with self.engine.connect() as connection:
            return [cast(Run, result) for result in connection.scalars(query)]

    def latest_witnesses(
        self, *, namespace: str | None, limit: int, before: tuple[datetime, str] | None = None
    ) -> list[LatestWitness]:
        latest = (
            select(RUNS)
            .ext(distinct_on(RUNS.c.witness_uid))
            .order_by(RUNS.c.witness_uid, RUNS.c.finished_at.desc(), RUNS.c.job_uid.desc())
        )
        if namespace is not None:
            latest = latest.where(RUNS.c.namespace == namespace)
        rows = latest.subquery()
        query = (
            select(rows).order_by(rows.c.finished_at.desc(), rows.c.witness_uid.desc()).limit(limit)
        )
        if before is not None:
            query = query.where(tuple_(rows.c.finished_at, rows.c.witness_uid) < before)

        with self.engine.connect() as connection:
            return [
                LatestWitness(
                    WitnessIdentity(
                        row.witness_uid, row.namespace, row.witness_name, row.cron_job_name
                    ),
                    cast(Run, row.result),
                )
                for row in connection.execute(query)
            ]
