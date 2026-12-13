import asyncio
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from cronwitness.checks.base import CheckContext, Observation


class ManifestConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    minRows: Annotated[int, Field(ge=0)] = 1


class Manifest(BaseModel):
    rowCount: Annotated[int, Field(ge=0)]


async def check(config: Mapping[str, object], _context: CheckContext) -> Observation:
    expected = ManifestConfig.model_validate(config)
    path = Path(os.environ["CRONWITNESS_MANIFEST_PATH"])
    data = await asyncio.to_thread(path.read_bytes)
    rows = Manifest.model_validate_json(data).rowCount
    violations = (f"Manifest recorded {rows} rows, expected at least {expected.minRows}",)
    return Observation({"rowCount": rows}, violations if rows < expected.minRows else ())
