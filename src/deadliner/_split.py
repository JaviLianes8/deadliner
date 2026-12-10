"""Budget splitting behind :meth:`Deadline.split`."""

from __future__ import annotations

import math
import sys
from collections.abc import Iterator, Sequence
from typing import TYPE_CHECKING, TypeVar

if TYPE_CHECKING:
    from ._deadline import Deadline

__all__ = ["split"]

_D = TypeVar("_D", bound="Deadline")
_Ratio = float | tuple[float, int]


def _wide_ratio(factor: float, numerator: float, denominator: float) -> tuple[float, int]:
    # Keep a subnormal ratio's significant bits until it is scaled by the clock span.
    a, na = math.frexp(factor)
    b, nb = math.frexp(numerator)
    c, nc = math.frexp(denominator)
    return (a * b / c, na + nb - nc)


def _apply_ratio(value: float, ratio: _Ratio) -> float:
    if isinstance(ratio, tuple):
        fraction, exponent = math.frexp(value)
        return math.ldexp(fraction * ratio[0], exponent + ratio[1])
    return value * ratio


def _equal_shares(parts: int) -> Iterator[tuple[float, float]]:
    # Integer true division avoids converting arbitrarily large counts to float.
    for left in range(parts, 1, -1):
        share = 1 / left
        yield share, 1.0 - share
    yield 1.0, 0.0


def _shares(parts: int | Sequence[float]) -> Iterator[tuple[_Ratio, _Ratio]]:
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
        weights = []
        for weight in parts:
            if isinstance(weight, (str, bytes, bytearray)):
                raise TypeError("weights must be numeric")
            weights.append(float(weight))
    except (ValueError, OverflowError):
        raise ValueError("every weight must be a finite number above zero") from None
    if not weights:
        raise ValueError("weights must not be empty")
    if any(not math.isfinite(w) or w <= 0.0 for w in weights):
        raise ValueError("every weight must be a finite number above zero")
    # Scale each suffix independently so neither its sum nor a tiny tail is lost.
    shares: list[tuple[_Ratio, _Ratio]] = []
    scale = total = 0.0
    for weight in reversed(weights):
        old_total = total
        share: _Ratio
        rest: _Ratio
        if weight > scale:
            tail = old_total * (scale / weight)
            total = tail + 1.0
            share = 1.0 / total
            rest = tail / total
            if scale > 0.0 and rest < sys.float_info.min:
                rest = _wide_ratio(old_total / total, scale, weight)
            scale = weight
        else:
            normalized = weight / scale
            total = old_total + normalized
            share = normalized / total
            if share < sys.float_info.min:
                share = _wide_ratio(1.0 / total, weight, scale)
            rest = old_total / total
        shares.append((share, rest))
    return reversed(shares)


def split(parent: _D, parts: int | Sequence[float]) -> Iterator[_D]:
    """Validate ``parts`` now and return the lazy iterator of step deadlines."""
    return _steps(parent, _shares(parts))


def _steps(parent: _D, shares: Iterator[tuple[_Ratio, _Ratio]]) -> Iterator[_D]:
    for share, tail in shares:
        now = parent._clock()
        left = parent.when - now
        if left <= 0.0 or tail == 0.0 or parent.infinite:
            when = parent.when
        elif math.isinf(left):
            # Two finite endpoints of opposite signs can have an infinite difference.
            when = _apply_ratio(now, tail) + _apply_ratio(parent.when, share)
        elif isinstance(share, tuple) or share <= 0.5:
            when = now + _apply_ratio(left, share)
        else:
            # Near one, the tail can be representable even when share rounds to one.
            when = parent.when - _apply_ratio(left, tail)
        yield parent._spawn(min(parent.when, when))
