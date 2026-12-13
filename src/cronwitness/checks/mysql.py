import os
from collections.abc import Mapping
from datetime import UTC, datetime
from ssl import CERT_REQUIRED, create_default_context
from urllib.parse import unquote, urlsplit

from asyncmy import connect

from cronwitness.checks.base import CheckContext, Observation
from cronwitness.checks.table_output import TableConfig, table_observation


def quote_identifier(identifier: str) -> str:
    if "\x00" in identifier or len(identifier) > 64:
        raise ValueError("Invalid MySQL identifier")
    return "`" + identifier.replace("`", "``") + "`"


async def mysql(config: Mapping[str, object], context: CheckContext) -> Observation:
    settings = TableConfig.model_validate(config)
    if context.credential is None:
        raise ValueError("MySQL requires a connection credential")
    dsn = urlsplit(context.credential.get_secret_value())
    if (
        dsn.scheme != "mysql"
        or not dsn.hostname
        or not dsn.username
        or not dsn.path.lstrip("/")
        or dsn.query
        or dsn.fragment
    ):
        raise ValueError("Invalid MySQL connection credential")

    table = quote_identifier(settings.table)
    newest = (
        f"MAX({quote_identifier(settings.timestamp_column)})"
        if settings.timestamp_column
        else "NULL"
    )
    tls = create_default_context(cafile=os.environ.get("CRONWITNESS_MYSQL_CA_FILE"))
    tls.verify_mode = CERT_REQUIRED
    tls.check_hostname = True
    async with (
        connect(
            host=dsn.hostname,
            port=dsn.port or 3306,
            user=unquote(dsn.username),
            password=unquote(dsn.password or ""),
            database=unquote(dsn.path[1:]),
            ssl=tls,
            connect_timeout=context.timeout_seconds,
        ) as connection,
        connection.cursor() as cursor,
    ):
        await cursor.execute("SET time_zone = '+00:00'")
        await cursor.execute("START TRANSACTION READ ONLY")
        await cursor.execute(f"SELECT COUNT(*), {newest} FROM {table}")
        row = await cursor.fetchone()

    if not isinstance(row, tuple) or len(row) != 2:
        raise ValueError("MySQL returned no aggregate row")
    count, timestamp = row
    if not isinstance(count, int) or (
        timestamp is not None and not isinstance(timestamp, datetime)
    ):
        raise ValueError("Unexpected MySQL aggregate values")
    if timestamp is not None and timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=UTC)
    return table_observation(settings, context.now, count, timestamp)
