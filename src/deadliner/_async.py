"""Async helpers behind :meth:`Deadline.sleep_async` and :meth:`Deadline.wait_for`."""

from __future__ import annotations

import asyncio
import inspect
import sys
from collections.abc import Awaitable
from contextlib import suppress
from typing import TYPE_CHECKING, Any, TypeVar, cast

from ._errors import exceeded

if TYPE_CHECKING:
    from ._core import _Core as Deadline

__all__ = ["sleep_async", "wait_for"]

_T = TypeVar("_T")


async def sleep_async(deadline: Deadline, step: float) -> float:
    """Clip the initial wait; return the total seconds requested from the sleeper.

    A clipped wait settles until the clock observes expiry. Settling and scheduling
    can exceed the requested step or the absolute deadline.
    """
    nap = asyncio.sleep if deadline._async_sleep is None else deadline._async_sleep
    span = deadline._span(step)
    truncated = span < step
    if span > 0.0:
        await nap(span)
        while truncated and not deadline.expired:
            extra = deadline._settle()
            await nap(extra)
            span += extra
    return span


async def wait_for(deadline: Deadline, awaitable: Awaitable[_T], step: str | None) -> _T:
    """Await ``awaitable`` until the deadline; cancel it and raise once it passes.

    Errors raised by the awaitable itself, including its own ``TimeoutError``,
    propagate unchanged: only the deadline running out becomes
    :class:`DeadlineExceeded`, chained to any error the awaitable raised while it
    was being cancelled. Cancelling the caller cancels the awaitable too. As with
    :func:`asyncio.wait_for`, work that ignores cancellation delays the error.
    """
    if isinstance(awaitable, asyncio.Future):
        if awaitable is asyncio.current_task():
            raise RuntimeError("wait_for cannot await the current task")
        if not awaitable.done() and awaitable.get_loop() is not asyncio.get_running_loop():
            raise RuntimeError("wait_for cannot await a pending Future from a different event loop")
    try:
        expired = deadline.expired
        left = deadline._when - deadline._clock()
    except BaseException:
        # A caller-owned Future has not been scheduled by this wait. A raw
        # coroutine must be closed without hiding the clock exception.
        if inspect.iscoroutine(awaitable):
            with suppress(BaseException):
                awaitable.close()
        raise
    if expired or left <= 0.0:
        _discard(awaitable)
        raise exceeded(step, max(0.0, -left))
    timeout = None if deadline.infinite else min(left, sys.float_info.max)
    if isinstance(awaitable, asyncio.Future) and awaitable.done():
        return cast("_T", awaitable.result())
    task = asyncio.ensure_future(awaitable)
    try:
        done, _ = await asyncio.wait({task}, timeout=timeout)
    except BaseException:
        task.cancel()
        task.add_done_callback(_retrieve)
        raise
    if done:
        return task.result()
    task.cancel()
    task.add_done_callback(_retrieve)
    await asyncio.wait({task})
    cause = None if task.cancelled() else task.exception()
    raise deadline._exceeded(step) from cause


def _retrieve(task: asyncio.Future[Any]) -> None:
    """Read a finished task's outcome so the loop never logs it as unretrieved."""
    if not task.cancelled():
        task.exception()


def _discard(awaitable: Awaitable[object]) -> None:
    """Drop work that will never start, without a "never awaited" warning."""
    if inspect.iscoroutine(awaitable):
        awaitable.close()
    elif isinstance(awaitable, asyncio.Future):
        if awaitable.done():
            _retrieve(awaitable)
        else:
            awaitable.cancel()
            awaitable.add_done_callback(_retrieve)
