"""Record the SQL that a block of code sends, to catch N+1 queries."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from sqlalchemy import Engine


class QueryLog(list[str]):
    """The statements sent, in order. `len(log)` is how many there were."""

    def __str__(self) -> str:
        return "\n".join(f"{number}. {statement}" for number, statement in enumerate(self, 1))


@contextmanager
def record_queries(engine: Engine) -> Iterator[QueryLog]:
    """Record every statement sent through `engine`, from any thread, until the block ends."""
    from sqlalchemy import event

    log = QueryLog()

    def record(_connection: Any, _cursor: Any, statement: str, *_rest: Any) -> None:
        log.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        yield log
    finally:
        event.remove(engine, "before_cursor_execute", record)
