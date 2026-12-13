import os
from collections.abc import Mapping
from datetime import UTC

from aiobotocore.config import AioConfig
from aiobotocore.session import get_session
from botocore.exceptions import ClientError
from pydantic import BaseModel, ConfigDict, Field

from cronwitness.checks.base import CheckContext, Observation


class ObjectConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)

    bucket: str = Field(min_length=1, max_length=63)
    key: str = Field(min_length=1, max_length=1024)
    min_bytes: int = Field(default=1, alias="minBytes", ge=0)
    max_age_seconds: int | None = Field(default=None, alias="maxAgeSeconds", ge=0)


async def object_storage(config: Mapping[str, object], context: CheckContext) -> Observation:
    settings = ObjectConfig.model_validate(config)
    endpoint = os.environ.get("CRONWITNESS_S3_ENDPOINT_URL")
    client_config = AioConfig(
        connect_timeout=context.timeout_seconds,
        read_timeout=context.timeout_seconds,
        retries={"total_max_attempts": 1},
        s3={"addressing_style": "path"} if endpoint else None,
    )
    try:
        async with get_session().create_client(
            "s3", endpoint_url=endpoint, config=client_config
        ) as client:
            metadata = await client.head_object(Bucket=settings.bucket, Key=settings.key)
    except ClientError as error:
        if error.response["ResponseMetadata"]["HTTPStatusCode"] == 404:
            return Observation({"exists": False}, ("Object was not found",))
        raise

    size = int(metadata["ContentLength"])
    modified = metadata["LastModified"].astimezone(UTC)
    age = (context.now - modified).total_seconds()
    violations = []
    if size < settings.min_bytes:
        violations.append(f"Object size {size} bytes is below {settings.min_bytes} bytes")
    if settings.max_age_seconds is not None and age > settings.max_age_seconds:
        violations.append(f"Object is {age:g}s old, above {settings.max_age_seconds}s")

    return Observation(
        {
            "exists": True,
            "sizeBytes": size,
            "lastModified": modified.isoformat(),
            "ageSeconds": age,
        },
        tuple(violations),
    )
