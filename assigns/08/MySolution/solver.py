"""CPS, lazy-stream N-Queens search.

The stream is deliberately independent of HTTP.  A stream cell contains an
event and a memoized thunk for its tail.  ``search`` and ``try_column`` never
return a board or a Boolean: every continuation returns the next stream.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterator

Board = tuple[int, ...]
Event = dict[str, object]
StreamThunk = Callable[[], "LazyStream"]
Success = Callable[[Board, StreamThunk], "LazyStream"]
Failure = Callable[[], "LazyStream"]


class LazyStream:
    """A memoized stream cell; constructing it never calls its tail thunk."""

    __slots__ = ("event", "_tail_thunk", "_tail")

    def __init__(self, event: Event, tail_thunk: StreamThunk):
        self.event = event
        self._tail_thunk = tail_thunk
        self._tail: LazyStream | None = None

    @property
    def tail(self) -> "LazyStream":
        if self._tail is None:
            self._tail = self._tail_thunk()
            self._tail_thunk = lambda: self._tail  # type: ignore[assignment]
        return self._tail


def _cell(event: Event, tail: StreamThunk) -> LazyStream:
    return LazyStream(event, tail)


def _event(kind: str, *, column: int | None = None,
           row: int | None = None, board: Board | None = None) -> Event:
    result: Event = {"event": kind}
    if column is not None:
        result["column"] = column
    if row is not None:
        result["row"] = row
    if board is not None:
        result["board"] = list(board)
    return result


def check_safe(column: int, row: int, board: Board,
               on_safe: Failure, on_conflict: Failure) -> LazyStream:
    """CPS safety check against the already placed rows."""
    distance = 1
    for previous_row in reversed(board):
        if previous_row == column or previous_row == column - distance or previous_row == column + distance:
            return on_conflict()
        distance += 1
    return on_safe()


def search(size: int, row: int, board: Board,
           on_solution: Success, on_exhausted: Failure) -> LazyStream:
    if row == size:
        return on_solution(board, on_exhausted)
    return try_column(size, row, 0, board, on_solution, on_exhausted)


def try_column(size: int, row: int, column: int, board: Board,
               on_solution: Success, on_exhausted: Failure) -> LazyStream:
    if column == size:
        return on_exhausted()

    # The candidate is visible before safety is checked.  All following work
    # is in the tail, so opening a stream does not search the tree.
    return _cell(
        _event("try", column=column, row=row, board=board),
        lambda: check_safe(
            column, row, board,
            on_safe=lambda: _cell(
                _event("place", column=column, row=row,
                       board=board + (column,)),
                lambda: search(
                    size, row + 1, board + (column,), on_solution,
                    lambda: _cell(
                        _event("backtrack", column=column, row=row, board=board),
                        lambda: try_column(size, row, column + 1, board,
                                           on_solution, on_exhausted)))),
            on_conflict=lambda: _cell(
                _event("reject", column=column, row=row, board=board),
                lambda: try_column(size, row, column + 1, board,
                                   on_solution, on_exhausted)))
    )


def make_stream(size: int) -> LazyStream:
    if not isinstance(size, int) or isinstance(size, bool) or not 4 <= size <= 10:
        raise ValueError("size must be an integer from 4 through 10")

    def exhausted() -> LazyStream:
        # done is a real final event, followed by an empty stream sentinel.
        return _cell(_event("done"), lambda: NoneStream())

    def success(board: Board, resume: StreamThunk) -> LazyStream:
        return _cell(_event("solution", board=board), resume)

    return search(size, 0, (), success, exhausted)


def NoneStream() -> LazyStream:
    """Internal empty-stream marker. It has no event and is never returned to callers."""
    raise StopIteration


def take(stream: LazyStream, limit: int) -> tuple[list[Event], LazyStream | None, bool]:
    """Consume at most ``limit`` events, returning (events, next, done)."""
    events: list[Event] = []
    current: LazyStream | None = stream
    done = False
    while current is not None and len(events) < limit:
        events.append(current.event)
        if current.event["event"] == "done":
            done = True
            current = None
            break
        try:
            current = current.tail
        except StopIteration:
            current = None
    return events, current, done


def solutions(size: int) -> Iterator[Board]:
    """Convenience diagnostic iterator; it still consumes the lazy stream."""
    current = make_stream(size)
    while current is not None:
        event = current.event
        if event["event"] == "solution":
            yield tuple(event["board"])  # type: ignore[arg-type]
        if event["event"] == "done":
            return
        try:
            current = current.tail
        except StopIteration:
            return
