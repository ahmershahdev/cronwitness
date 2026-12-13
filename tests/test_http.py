from asyncio import run
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from functools import partial

import pytest
from httpx import AsyncByteStream, AsyncClient, MockTransport, Request, Response

from cronwitness.checks.base import CheckContext, run_check
from cronwitness.checks.http import http


class ResponseBody(AsyncByteStream):
    async def __aiter__(self) -> AsyncIterator[bytes]:
        yield b"data"


@pytest.mark.parametrize(
    ("status", "min_bytes", "verdict"),
    [(200, 4, "Confirmed"), (200, 5, "Contradicted"), (302, 0, "Contradicted")],
)
def test_http_measures_status_and_output(
    monkeypatch: pytest.MonkeyPatch, status: int, min_bytes: int, verdict: str
) -> None:
    def respond(request: Request) -> Response:
        assert request.method == "GET"
        return Response(status, stream=ResponseBody(), headers={"Location": "/other"})

    monkeypatch.setattr(
        "cronwitness.checks.http.AsyncClient",
        partial(AsyncClient, transport=MockTransport(respond)),
    )
    result = run(
        run_check(
            http,
            {"url": "https://example.test/export", "minBytes": min_bytes},
            CheckContext(datetime.now(UTC), 1),
        )
    )
    assert result.verdict == verdict
    assert result.measurements["statusCode"] == status
    if min_bytes:
        assert result.measurements["observedBytes"] == 4
