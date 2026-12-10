from __future__ import annotations

import asyncio
import inspect
import math
import pickle
import sys
from fractions import Fraction

import pytest

from deadliner import Deadline, DeadlineExceeded

from conftest import FakeClock


@pytest.mark.parametrize(
    "weights",
    [
        pytest.param(["1", "2"], id="text"),
        pytest.param([b"1", b"2"], id="bytes"),
        pytest.param([bytearray(b"1")], id="bytearray"),
    ],
)
def test_split_does_not_convert_text_weights_to_numbers(weights: object) -> None:
    with pytest.raises(TypeError, match="weights must be numeric"):
        Deadline(10).split(weights)  # type: ignore[arg-type]


def test_extreme_weighted_tail_survives_before_conversion_to_float() -> None:
    size = sys.float_info.max
    first, *_ = Deadline.at(0.0, clock=lambda: -size).split([size] + [2.0**-53] * 16)
    rest = Fraction(2.0**-53) * 16
    expected = float(-Fraction(size) * rest / (Fraction(size) + rest))
    assert abs(first.when - expected) <= math.ulp(expected)
    assert first.when < 0.0


def test_extreme_weighted_head_survives_before_conversion_to_float() -> None:
    size = sys.float_info.max
    tiny = math.ulp(0.0)
    first, last = Deadline.at(size, clock=lambda: 0.0).split([tiny, size])
    assert first.when == tiny
    assert last.when == size


def _negative_maximum() -> float:
    return -sys.float_info.max


_rebase_now = 0.0


def _pickled_clock() -> float:
    return _rebase_now


def test_pickle_rebase_keeps_a_finite_deadline_when_clock_moves_to_the_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    biggest = sys.float_info.max
    deadline = Deadline.at(biggest, clock=_pickled_clock)
    dumped = pickle.dumps(deadline)
    monkeypatch.setattr(sys.modules[__name__], "_rebase_now", biggest)
    restored = pickle.loads(dumped)
    assert restored.when == biggest
    assert not restored.infinite


def test_pickle_preserves_finite_extreme_expiry() -> None:
    deadline = Deadline.at(sys.float_info.max, clock=_negative_maximum)
    restored = pickle.loads(pickle.dumps(deadline))
    assert restored.when == deadline.when
    assert not restored.infinite
    assert restored.timeout(3.0) == 3.0


def test_wait_stops_if_clock_expires_before_scheduling() -> None:
    ran = False

    async def immediate() -> int:
        nonlocal ran
        ran = True
        return 7

    deadline = Deadline(1.0, clock=iter((0.0, 0.0, 2.0)).__next__)
    work = immediate()
    try:
        with pytest.raises(DeadlineExceeded) as error:
            asyncio.run(deadline.wait_for(work, "example"))
        assert error.value.step == "example"
        assert error.value.overrun == 1.0
        assert not ran
        assert inspect.getcoroutinestate(work) == inspect.CORO_CLOSED
    finally:
        work.close()


def test_expired_wait_closes_the_raw_coroutine() -> None:
    async def work() -> int:
        return 7

    target = work()
    try:
        with pytest.raises(DeadlineExceeded):
            asyncio.run(Deadline(0.0).wait_for(target))
        assert inspect.getcoroutinestate(target) == inspect.CORO_CLOSED
    finally:
        target.close()


@pytest.mark.parametrize("future", [False, True])
def test_clock_exception_disposes_only_the_raw_coroutine(future: bool) -> None:
    error = RuntimeError("clock failure")

    def clock() -> float:
        raise error

    async def work() -> int:
        return 7

    async def run() -> None:
        fake = FakeClock()
        deadline = fake.deadline(1.0)
        deadline._clock = clock
        target = asyncio.get_running_loop().create_future() if future else work()
        try:
            with pytest.raises(RuntimeError) as caught:
                await deadline.wait_for(target)
            assert caught.value is error
            if isinstance(target, asyncio.Future):
                assert not target.done()
            else:
                assert inspect.getcoroutinestate(target) == inspect.CORO_CLOSED
        finally:
            if isinstance(target, asyncio.Future):
                target.cancel()
            else:
                target.close()

    asyncio.run(run())


def test_sleep_until_equal_to_expiry_settles_on_a_quantized_clock(fake: FakeClock) -> None:
    def quantized() -> float:
        return math.floor(fake.now * 1000) / 1000

    deadline = Deadline(0.0005, clock=quantized, sleep=fake.sleep)
    assert deadline.sleep_until(deadline.when) == pytest.approx(0.0015)
    assert deadline.expired
