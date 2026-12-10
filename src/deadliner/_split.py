"""Budget splitting behind :meth:`Deadline.split`."""

from __future__ import annotations

import math
from collections.abc import Iterator, Sequence
from typing import TYPE_CHECKING, TypeVar

if TYPE_CHECKING:
    from ._deadline import Deadline

__all__ = ["split"]

_D = TypeVar("_D", bound="Deadline")


def _equal_shares(parts: int) -> Iterator[tuple[float, float]]:
    # Integer true division avoids converting arbitrarily large counts to float.
    for left in range(parts, 1, -1):
        share = 1 / left
        yield share, 1.0 - share
    yield 1.0, 0.0


def _shares(parts: int | Sequence[float]) -> Iterator[tuple[float, float]]:
    """Validate parts; return paired ratios of each step and its remaining tail."""
    if isinstance(parts, bool):
        raise TypeError("parts must be an int or a sequence of weights, not bool")
    if isinstance(parts, int):
        if parts < 1:
            raise ValueError("parts must be at least 1")
        return _equal_shares(parts)
    if isinstance(parts, (str, bytes, bytearray)) or not isinstance(parts, Sequence):
        raise TypeError("parts must be an int or a non-text sequence of weights")
    try:
        weights = [float(w) for w in parts]
    except (ValueError, OverflowError):
        raise ValueError("every weight must be a finite number above zero") from None
    if not weights:
        raise ValueError("weights must not be empty")
    if any(not math.isfinite(w) or w <= 0.0 for w in weights):
        raise ValueError("every weight must be a finite number above zero")
    # Scale each suffix independently so neither its sum nor a tiny tail is lost.
    shares = []
    scale = total = 0.0
    for weight in reversed(weights):
        if weight > scale:
            tail = total * (scale / weight)
            total = tail + 1.0
            scale = weight
            share = 1.0 / total
        else:
            tail = total
            normalized = weight / scale
            total = tail + normalized
            share = normalized / total
        shares.append((share, tail / total))
    return reversed(shares)


def split(parent: _D, parts: int | Sequence[float]) -> Iterator[_D]:
    """Validate ``parts`` now and return the lazy iterator of step deadlines."""
    return _steps(parent, _shares(parts))


def _steps(parent: _D, shares: Iterator[tuple[float, float]]) -> Iterator[_D]:
    for share, tail in shares:
        now = parent._clock()
        left = parent.when - now
        if left <= 0.0 or tail == 0.0 or parent.infinite:
            when = parent.when
        elif math.isinf(left):
            # Two finite endpoints of opposite signs can have an infinite difference.
            when = now * tail + parent.when * share
        elif share <= 0.5:
            when = now + left * share
        else:
            # Near one, the tail can be representable even when share rounds to one.
            when = parent.when - left * tail
        yield parent._spawn(min(parent.when, when))
