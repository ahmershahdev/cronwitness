from base64 import b64decode, urlsafe_b64encode
from collections.abc import Callable

from fastapi import HTTPException
from pydantic import AwareDatetime, BaseModel, Field


class Cursor(BaseModel):
    finishedAt: AwareDatetime
    uid: str = Field(min_length=1, max_length=253)


class Page[T](BaseModel):
    items: list[T]
    nextCursor: str | None


def decode_cursor(value: str | None) -> Cursor | None:
    if value is None:
        return None
    try:
        return Cursor.model_validate_json(b64decode(value, altchars=b"-_", validate=True))
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid pagination cursor") from None


def make_page[T](items: list[T], limit: int, cursor_for: Callable[[T], Cursor]) -> Page[T]:
    next_cursor = None
    if len(items) > limit:
        position = cursor_for(items[limit - 1])
        next_cursor = urlsafe_b64encode(position.model_dump_json().encode()).decode("ascii")
    return Page(items=items[:limit], nextCursor=next_cursor)
