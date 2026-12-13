import asyncio
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, Protocol

from pydantic import SecretStr, ValidationError

type Measurement = int | float | str | bool
type Verdict = Literal["Confirmed", "Doubtful", "Contradicted", "Unverified"]


@dataclass(frozen=True)
class CheckContext:
    now: datetime
    timeout_seconds: int
    credential: SecretStr | None = field(default=None, repr=False)


@dataclass(frozen=True)
class Observation:
    measurements: dict[str, Measurement]
    violations: tuple[str, ...] = ()


@dataclass(frozen=True)
class CheckResult:
    verdict: Verdict
    reason: str
    measurements: dict[str, Measurement] = field(default_factory=dict)


class Check(Protocol):
    async def __call__(
        self, config: Mapping[str, object], context: CheckContext
    ) -> Observation: ...


async def run_check(
    check: Check, config: Mapping[str, object], context: CheckContext
) -> CheckResult:
    try:
        async with asyncio.timeout(context.timeout_seconds):
            observation = await check(config, context)
    except ValidationError:
        return CheckResult("Unverified", "Invalid check configuration")
    except TimeoutError:
        return CheckResult("Unverified", "Check timed out")
    except Exception:
        return CheckResult("Unverified", "Check could not read the configured output")

    if observation.violations:
        return CheckResult(
            "Contradicted", "; ".join(observation.violations), observation.measurements
        )
    return CheckResult("Confirmed", "Output met the configured limits", observation.measurements)
