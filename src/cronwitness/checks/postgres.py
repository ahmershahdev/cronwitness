from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Self

from psycopg import AsyncConnection, sql
from pydantic import BaseModel, ConfigDict, Field, model_validator

from cronwitness.checks.base import CheckContext, Measurement, Observation


class PostgresConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)

    schema_name: str = Field(default="public", alias="schema", min_length=1, max_length=63)
    table: str = Field(min_length=1, max_length=63)
    timestamp_column: str | None = Field(default=None, alias="timestampColumn", min_length=1)
    min_rows: int = Field(default=1, alias="minRows", ge=0)
    max_age_seconds: int | None = Field(default=None, alias="maxAgeSeconds", ge=0)

    @model_validator(mode="after")
    def require_timestamp_column(self) -> Self:
        if self.max_age_seconds is not None and self.timestamp_column is None:
            raise ValueError("maxAgeSeconds requires timestampColumn")
        return self


async def postgres(config: Mapping[str, object], context: CheckContext) -> Observation:
    settings = PostgresConfig.model_validate(config)
    if context.credential is None:
        raise ValueError("PostgreSQL requires a connection credential")
    newest = (
        sql.SQL("MAX({})").format(sql.Identifier(settings.timestamp_column))
        if settings.timestamp_column
        else sql.SQL("NULL")
    )
    query = sql.SQL("SELECT COUNT(*), {} FROM {}").format(
        newest, sql.Identifier(settings.schema_name, settings.table)
    )
    async with (
        await AsyncConnection.connect(
            context.credential.get_secret_value(),
            connect_timeout=context.timeout_seconds,
            options=(
                "-c default_transaction_read_only=on "
                f"-c statement_timeout={context.timeout_seconds * 1000}"
            ),
        ) as connection,
        connection.cursor() as cursor,
    ):
        await cursor.execute(query)
        row = await cursor.fetchone()

    if row is None:
        raise ValueError("PostgreSQL returned no aggregate row")
    count, timestamp = row
    return evaluate(settings, context.now, count, timestamp)


def evaluate(
    settings: PostgresConfig, now: datetime, count: int, timestamp: datetime | None
) -> Observation:
    measurements: dict[str, Measurement] = {"rowCount": count}
    violations = []
    if count < settings.min_rows:
        violations.append(f"Row count {count} is below {settings.min_rows}")
    if timestamp is None:
        if settings.max_age_seconds is not None:
            violations.append("No timestamp was found")
    else:
        if timestamp.tzinfo is None:
            raise ValueError("PostgreSQL timestampColumn must have a time zone")
        age = (now - timestamp).total_seconds()
        measurements.update(
            newestTimestamp=timestamp.astimezone(UTC).isoformat(), newestAgeSeconds=age
        )
        if settings.max_age_seconds is not None and age > settings.max_age_seconds:
            violations.append(f"Newest row is {age:g}s old, above {settings.max_age_seconds}s")
    return Observation(measurements, tuple(violations))
