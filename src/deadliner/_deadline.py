"""The monotonic deadline primitive."""

from __future__ import annotations

import math
import sys
import time
from collections.abc import Iterator, Sequence
from fractions import Fraction
from typing import Any, TypeVar

from . import _split
from ._core import _Core
from ._types import AsyncSleep, Clock, Sleep
from ._waits import _Waits

__all__ = ["Deadline"]

_D = TypeVar("_D", bound="Deadline")


class Deadline(_Waits):
    """A monotonic time budget you create once and pass down a call stack.

    ``Deadline(5.0)`` (or ``Deadline.after(5.0)``) expires five seconds from now on
    :func:`time.monotonic`, a clock that never goes backwards and ignores wall-clock
    changes. Each step reads :attr:`remaining`, calls :meth:`check` to stop once the
    budget is spent, hands stdlib calls :meth:`timeout`, and derives tighter budgets
    with :meth:`child` and :meth:`split`. A deadline never changes its expiry.

    ``clock``, ``sleep`` and ``async_sleep`` are injectable so tests run without real
    waiting; every derived deadline shares them. ``async_sleep`` defaults to
    :func:`asyncio.sleep`.

    >>> from deadliner import Deadline
    >>> Deadline(2, clock=lambda: 0.0).remaining
    2.0
    """

    @classmethod
    def after(
        cls: type[_D],
        seconds: float,
        *,
        clock: Clock = time.monotonic,
        sleep: Sleep = time.sleep,
        async_sleep: AsyncSleep | None = None,
    ) -> _D:
        """A deadline ``seconds`` from now (Go's ``WithTimeout``). Same as the constructor.

        >>> from deadliner import Deadline
        >>> Deadline.after(2, clock=lambda: 1.0).when
        3.0
        """
        return cls(seconds, clock=clock, sleep=sleep, async_sleep=async_sleep)

    @classmethod
    def at(
        cls: type[_D],
        when: float,
        *,
        clock: Clock = time.monotonic,
        sleep: Sleep = time.sleep,
        async_sleep: AsyncSleep | None = None,
    ) -> _D:
        """A deadline at absolute time ``when`` on ``clock`` (Go's ``WithDeadline``).

        ``when`` must come from the same clock, for example ``time.monotonic() + 3``.

        >>> from deadliner import Deadline
        >>> Deadline.at(4, clock=lambda: 1.0).remaining
        3.0
        """
        return cls(0.0, clock=clock, sleep=sleep, async_sleep=async_sleep)._spawn(when)

    @classmethod
    def never(
        cls: type[_D],
        *,
        clock: Clock = time.monotonic,
        sleep: Sleep = time.sleep,
        async_sleep: AsyncSleep | None = None,
    ) -> _D:
        """A deadline that never expires, for callers that set no limit.

        >>> from deadliner import Deadline
        >>> Deadline.never().timeout() is None
        True
        """
        return cls(math.inf, clock=clock, sleep=sleep, async_sleep=async_sleep)

    def child(self: _D, seconds: float) -> _D:
        """A deadline ``seconds`` from now, but never later than this one.

        Follows Go's ``WithDeadline``: if the parent expires first, the child is
        equivalent to the parent.

        >>> from deadliner import Deadline
        >>> Deadline(5, clock=lambda: 0.0).child(10).when
        5.0
        """
        if math.isnan(seconds):
            raise ValueError("seconds must not be NaN")
        return self._spawn(min(self._when, self._clock() + seconds))

    def split(self: _D, parts: int | Sequence[float]) -> Iterator[_D]:
        """Iterate over per-step deadlines that share this budget.

        ``parts`` is a step count (equal shares) or a non-text sequence of positive
        weights. Convert an iterable of weights to a list before passing it in.
        Each step's deadline is computed when the iterator reaches it, from the time
        then left, so time an early step does not use rolls over to the later ones.
        The last step always ends exactly at this deadline.

        >>> from deadliner import Deadline
        >>> [d.when for d in Deadline(6, clock=lambda: 0.0).split(3)]
        [2.0, 3.0, 6.0]
        """
        return _split.split(self, parts)

    def __repr__(self) -> str:
        if self.infinite:
            return "Deadline(never)"
        left = self._when - self._clock()
        if left > 0.0:
            return f"Deadline(remaining={left:.3f}s)"
        return f"Deadline(expired, overrun={-left:.3f}s)"

    def __reduce__(self) -> tuple[Any, ...]:
        # A monotonic reading means nothing in another process, so store the time
        # left and rebase it on load, as gRPC does when it propagates a deadline.
        now = self._clock()
        delta = self._when - now
        left: float | tuple[float, float] = delta
        if math.isfinite(self._when) and math.isinf(delta):
            left = (self._when, now)
        return (_restore, (type(self), left, self._clock, self._sleep, self._async_sleep))

    def __copy__(self: _D) -> _D:
        return self._spawn(self._when, start=self._start)

    def __deepcopy__(self: _D, memo: dict[int, Any]) -> _D:
        return self.__copy__()  # the clock and sleeps are shared, never copied

    def _spawn(self: _D, when: float, *, start: float | None = None) -> _D:
        if math.isnan(when):
            raise ValueError("when must not be NaN")
        new = object.__new__(type(self))
        new._clock, new._sleep, new._async_sleep = self._clock, self._sleep, self._async_sleep
        new._start = self._clock() if start is None else start
        new._when = when
        return new


def _restore(
    cls: type[Deadline],
    left: float | tuple[float, float],
    clock: Clock,
    sleep: Sleep,
    async_sleep: AsyncSleep | None,
) -> Deadline:
    new = object.__new__(cls)
    if isinstance(left, tuple):
        # Rebase a finite span without rounding the overflowing subtraction to infinity.
        _Core.__init__(new, 0.0, clock=clock, sleep=sleep, async_sleep=async_sleep)
        original_end, original_now = left
        rebased = Fraction(original_end) - Fraction(original_now) + Fraction(new._start)
        limit = Fraction(sys.float_info.max)
        new._when = float(min(max(rebased, -limit), limit))
    else:
        _Core.__init__(new, left, clock=clock, sleep=sleep, async_sleep=async_sleep)
        if math.isfinite(left) and math.isinf(new._when):
            new._when = math.copysign(sys.float_info.max, new._when)
    return new
