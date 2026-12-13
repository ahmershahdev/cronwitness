from datetime import UTC, datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from cronwitness.checks.base import Measurement, Observation


class TableConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)

    table: str = Field(min_length=1, max_length=64)
    timestamp_column: str | None = Field(default=None, alias="timestampColumn", min_length=1)
    min_rows: int = Field(default=1, alias="minRows", ge=0)
    max_age_seconds: int | None = Field(default=None, alias="maxAgeSeconds", ge=0)

    @model_validator(mode="after")
    def require_timestamp_column(self) -> Self:
        if self.max_age_seconds is not None and self.timestamp_column is None:
            raise ValueError("maxAgeSeconds requires timestampColumn")
        return self


def table_observation(
    settings: TableConfig, now: datetime, count: int, timestamp: datetime | None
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
            raise ValueError("timestampColumn must have a time zone")
        age = (now - timestamp).total_seconds()
        measurements.update(
            newestTimestamp=timestamp.astimezone(UTC).isoformat(), newestAgeSeconds=age
        )
        if settings.max_age_seconds is not None and age > settings.max_age_seconds:
            violations.append(f"Newest row is {age:g}s old, above {settings.max_age_seconds}s")
    return Observation(measurements, tuple(violations))
