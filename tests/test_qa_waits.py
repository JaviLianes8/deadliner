"""Public regression contracts for failures found in independent QA."""

from __future__ import annotations

import asyncio
import copy
import math
from collections.abc import Callable

import pytest

from deadliner import AsyncSleep, Deadline, DeadlineExceeded

from conftest import FakeClock


@pytest.mark.parametrize("asynchronous", [False, True])
def test_truncated_sleep_observes_coarse_clock_after_settling_exceeds_step(
    asynchronous: bool,
) -> None:
    fake = FakeClock()

    def coarse() -> float:
        return math.floor(fake.now * 100) / 100

    deadline = Deadline(0.0005, clock=coarse, sleep=fake.sleep, async_sleep=fake.async_sleep)
    elapsed_requested = (
        asyncio.run(deadline.sleep_async(0.0008)) if asynchronous else deadline.sleep(0.0008)
    )
    assert deadline.expired
    assert elapsed_requested == pytest.approx(sum(fake.slept))
    assert fake.slept[0] == 0.0005


@pytest.mark.parametrize("state", ["successful", "failed", "cancelled"])
def test_expired_wait_disposes_completed_future_from_closed_loop(state: str) -> None:
    loop = asyncio.new_event_loop()
    future: asyncio.Future[int] = loop.create_future()
    try:
        if state == "successful":
            future.set_result(7)
        elif state == "failed":
            future.set_exception(ValueError("work failed"))
        else:
            future.cancel()
    finally:
        loop.close()
    with pytest.raises(DeadlineExceeded):
        asyncio.run(Deadline(0).wait_for(future))


@pytest.mark.parametrize("closed", [False, True])
@pytest.mark.parametrize("seconds", [0.0, 0.015, math.inf])
def test_pending_foreign_future_is_rejected_without_cancelling_it(
    closed: bool, seconds: float
) -> None:
    loop = asyncio.new_event_loop()
    future: asyncio.Future[int] = loop.create_future()
    if closed:
        loop.close()

    async def work() -> None:
        with pytest.raises(RuntimeError, match="different event loop"):
            await asyncio.wait_for(Deadline(seconds).wait_for(future), 0.15)

    try:
        asyncio.run(work())
        assert not future.done()
    finally:
        if not loop.is_closed():
            future.cancel()
            loop.close()


def test_completed_foreign_future_keeps_its_result_after_loop_closes() -> None:
    loop = asyncio.new_event_loop()
    future: asyncio.Future[int] = loop.create_future()
    future.set_result(7)
    loop.close()
    assert asyncio.run(Deadline(1.0).wait_for(future)) == 7


@pytest.mark.parametrize("seconds", [0.0, 0.015, math.inf])
def test_self_wait_fails_without_cancelling_the_caller(seconds: float) -> None:
    async def work() -> bool:
        task = asyncio.current_task()
        assert task is not None
        with pytest.raises(RuntimeError, match="current task"):
            await Deadline(seconds).wait_for(task)
        await asyncio.sleep(0)
        return True

    async def guarded() -> bool:
        return await asyncio.wait_for(work(), 0.15)

    assert asyncio.run(guarded())


@pytest.mark.parametrize(
    "derive",
    [
        pytest.param(lambda deadline: deadline, id="root"),
        pytest.param(lambda deadline: deadline.child(8), id="child"),
        pytest.param(lambda deadline: next(deadline.split(2)), id="split"),
        pytest.param(copy.copy, id="copy"),
        pytest.param(copy.deepcopy, id="deepcopy"),
    ],
)
@pytest.mark.parametrize("truthy", [False, True])
def test_sleeper_is_inherited_and_used(
    derive: Callable[[Deadline], Deadline], truthy: bool
) -> None:
    fake = FakeClock()

    class Sleeper:
        def __bool__(self) -> bool:
            return truthy

        async def __call__(self, seconds: float, /) -> None:
            await fake.async_sleep(seconds)

    callback: AsyncSleep = Sleeper()
    original = Deadline(10, clock=fake.time, sleep=fake.sleep, async_sleep=callback)
    child = derive(original)
    assert asyncio.run(child.sleep_async(0.001)) == 0.001
    assert fake.slept == [0.001]


def test_sleep_until_reports_requested_seconds_not_elapsed_time() -> None:
    requested: list[float] = []
    deadline = Deadline(10, clock=lambda: 0.0, sleep=requested.append)
    assert deadline.sleep_until(1.0) == 1.0
    assert requested == [1.0]
    assert deadline.elapsed == 0.0
