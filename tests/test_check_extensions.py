import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime
from importlib.metadata import EntryPoint, EntryPoints
from pathlib import Path

import pytest

from cronwitness.checks import extensions
from cronwitness.operator.verification import verify_expectation

GROUP = "cronwitness.checks"
NAME = "report-manifest"
EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "manifest-check" / "src"


@pytest.fixture(autouse=True)
def clear_lookup_cache() -> Iterator[None]:
    extensions.extension.cache_clear()
    yield
    extensions.extension.cache_clear()


@pytest.mark.parametrize(("rows", "verdict"), [(12, "Confirmed"), (0, "Contradicted")])
def test_example_runs_through_verification(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rows: int, verdict: str
) -> None:
    manifest = tmp_path / "report.json"
    manifest.write_text(f'{{"rowCount":{rows}}}', encoding="utf-8")
    monkeypatch.setenv("CRONWITNESS_MANIFEST_PATH", str(manifest))
    monkeypatch.syspath_prepend(str(EXAMPLE))
    points = EntryPoints([EntryPoint(NAME, "cronwitness_manifest_check:check", GROUP)])
    monkeypatch.setattr(extensions, "entry_points", points.select)

    result = asyncio.run(
        verify_expectation(
            {"name": "rows", "type": NAME, "config": {"minRows": 10}},
            datetime.now(UTC),
        )
    )

    assert result["verdict"] == verdict
    assert result["measurements"] == {"rowCount": rows}


@pytest.mark.parametrize(
    "targets",
    [[], ["unavailable_check_module:check"], ["builtins:len"], ["builtins:len", "builtins:print"]],
)
def test_invalid_extension_is_unverified(
    monkeypatch: pytest.MonkeyPatch, targets: list[str]
) -> None:
    points = EntryPoints(EntryPoint(NAME, target, GROUP) for target in targets)
    monkeypatch.setattr(extensions, "entry_points", points.select)
    result = asyncio.run(
        verify_expectation(
            {"name": "rows", "type": NAME, "config": {}},
            datetime.now(UTC),
        )
    )
    assert result["verdict"] == "Unverified"
    assert result["reason"] == "Check type is unavailable"
