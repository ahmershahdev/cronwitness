import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.base import RequestResponseEndpoint

from cronwitness.api.pagination import Cursor, Page, decode_cursor, make_page
from cronwitness.operator.runs import Run
from cronwitness.store.database import RunStore, database_engine


class WitnessSummary(BaseModel):
    uid: str
    namespace: str
    name: str
    cronJobName: str
    latestRun: Run


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    dsn = os.environ.get("CRONWITNESS_STORE_DSN")
    store = RunStore(database_engine(dsn)) if dsn else None
    app.state.run_store = store
    try:
        yield
    finally:
        if store is not None:
            store.engine.dispose()


app = FastAPI(title="CronWitness API", version="v1", lifespan=lifespan)


@app.middleware("http")
async def protect_history_responses(
    request: Request, call_next: RequestResponseEndpoint
) -> Response:
    response = await call_next(request)
    if request.url.path.startswith("/v1/"):
        response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def get_store(request: Request) -> RunStore:
    store: RunStore | None = getattr(request.app.state, "run_store", None)
    if store is None:
        raise HTTPException(status_code=503, detail="Run history is unavailable")
    return store


@app.exception_handler(SQLAlchemyError)
async def database_unavailable(_: Request, __: Exception) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "Run history is unavailable"})


@app.get("/healthz")
def health() -> dict[str, str]:
    return {"status": "ok"}


StoreDependency = Annotated[RunStore, Depends(get_store)]
Limit = Annotated[int, Query(ge=1, le=100)]
CursorQuery = Annotated[str | None, Query(min_length=1, max_length=512)]


@app.get("/v1/witnesses", summary="List Witnesses with recorded runs")
def list_witnesses(
    store: StoreDependency,
    namespace: Annotated[str | None, Query(min_length=1, max_length=63)] = None,
    limit: Limit = 25,
    cursor: CursorQuery = None,
) -> Page[WitnessSummary]:
    position = decode_cursor(cursor)
    rows = store.latest_witnesses(
        namespace=namespace,
        limit=limit + 1,
        before=(position.finishedAt, position.uid) if position else None,
    )
    witnesses = [
        WitnessSummary(
            uid=item.identity.uid,
            namespace=item.identity.namespace,
            name=item.identity.name,
            cronJobName=item.identity.cron_job_name,
            latestRun=item.run,
        )
        for item in rows
    ]
    return make_page(
        witnesses,
        limit,
        lambda item: Cursor(
            finishedAt=datetime.fromisoformat(item.latestRun["finishedAt"]), uid=item.uid
        ),
    )


@app.get("/v1/witnesses/{witness_uid}/runs", summary="List recorded runs for a Witness")
def list_runs(
    witness_uid: str,
    store: StoreDependency,
    limit: Limit = 25,
    cursor: CursorQuery = None,
) -> Page[Run]:
    position = decode_cursor(cursor)
    rows = store.history(
        witness_uid,
        limit=limit + 1,
        before=position.finishedAt if position else None,
        before_job_uid=position.uid if position else None,
    )
    return make_page(
        rows,
        limit,
        lambda run: Cursor(finishedAt=datetime.fromisoformat(run["finishedAt"]), uid=run["jobUid"]),
    )
