from collections.abc import Mapping

from psycopg import AsyncConnection, sql
from pydantic import Field

from cronwitness.checks.base import CheckContext, Observation
from cronwitness.checks.table_output import TableConfig, table_observation


class PostgresConfig(TableConfig):
    schema_name: str = Field(default="public", alias="schema", min_length=1, max_length=63)
    table: str = Field(min_length=1, max_length=63)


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
    return table_observation(settings, context.now, count, timestamp)
