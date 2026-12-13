from functools import lru_cache
from importlib.metadata import entry_points
from inspect import iscoroutinefunction
from typing import cast

from cronwitness.checks.base import Check


@lru_cache(maxsize=64)
def extension(name: str) -> Check | None:
    matches = entry_points(group="cronwitness.checks", name=name)
    if len(matches) != 1:
        return None
    try:
        candidate: object = next(iter(matches)).load()
    except Exception:
        return None
    if iscoroutinefunction(candidate) or (
        not isinstance(candidate, type)
        and iscoroutinefunction(getattr(candidate, "__call__", None))
    ):
        return cast(Check, candidate)
    return None
