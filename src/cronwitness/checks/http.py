from collections.abc import Mapping
from time import monotonic
from typing import Self

from httpx import AsyncClient
from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, SecretStr, model_validator

from cronwitness.checks.base import CheckContext, Measurement, Observation


class HttpConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)

    url: AnyHttpUrl
    expected_status: int = Field(default=200, alias="expectedStatus", ge=100, le=599)
    min_bytes: int = Field(default=0, alias="minBytes", ge=0, le=67108864)

    @model_validator(mode="after")
    def reject_embedded_credentials(self) -> Self:
        if self.url.username is not None or self.url.password is not None:
            raise ValueError("HTTP URLs may not include credentials")
        return self


class HttpCredential(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    url: AnyHttpUrl
    token: SecretStr


async def http(config: Mapping[str, object], context: CheckContext) -> Observation:
    settings = HttpConfig.model_validate(config)
    headers = {}
    if context.credential:
        credential = HttpCredential.model_validate_json(context.credential.get_secret_value())
        if settings.url.scheme != "https" or settings.url != credential.url:
            raise ValueError("HTTP credential must match the configured HTTPS URL")
        headers["Authorization"] = f"Bearer {credential.token.get_secret_value()}"
    async with AsyncClient(
        timeout=context.timeout_seconds, follow_redirects=False, trust_env=False
    ) as client:
        started = monotonic()
        async with client.stream("GET", str(settings.url), headers=headers) as response:
            status = response.status_code
            measurements: dict[str, Measurement] = {
                "statusCode": status,
                "responseSeconds": monotonic() - started,
            }
            if status != settings.expected_status:
                return Observation(
                    measurements,
                    (f"HTTP status {status} differs from {settings.expected_status}",),
                )
            if settings.min_bytes:
                size = 0
                async for chunk in response.aiter_raw(chunk_size=65536):
                    size += len(chunk)
                    if size >= settings.min_bytes:
                        break
                measurements["observedBytes"] = size
                if size < settings.min_bytes:
                    return Observation(
                        measurements,
                        (f"Response size {size} bytes is below {settings.min_bytes} bytes",),
                    )
    return Observation(measurements)
