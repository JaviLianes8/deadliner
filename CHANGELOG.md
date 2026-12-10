# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.0.0] - 2026-12-10

Release candidate dated 2026-12-10. This date does not record publication to PyPI.

### Stable

- The six public names, deadline constructors and queries, child and split budgets,
  synchronous and asynchronous waiting, typed timeout errors, and command-line runner.
- Python 3.10 to 3.14, typed callbacks, and no runtime dependencies.

### Changed

- `Clock`, `Sleep`, and `AsyncSleep` are callable protocols instead of Callable aliases;
  functions remain structurally compatible, but the protocols cannot be instantiated
  or used in runtime `isinstance` checks.
- Generated deadline errors keep the full step in `error.step` but omit it from messages.
  Large overrun values use scientific notation. CLI errors omit command names, arguments,
  and OS error text; usage errors give a fixed help hint. Invalid durations are not echoed.
- Weighted splitting avoids overflow of finite weight sums and preserves tiny suffixes.
  The final split deadline is exactly the parent expiry, without rounding drift.
  Counts larger than the float range stay lazy; deadlines at opposite finite clock
  extremes split without overflowing their difference. Large leading weights
  no longer erase representable time for the remaining steps.
- Errors from cancelled work are retrieved when the caller leaves during cleanup and
  when an expired wait discards a completed future, even if its loop is closed.
- Pending Futures from other event loops and self-waits raise `RuntimeError` without
  cancelling the Future or current task. Falsey async sleep callbacks are retained.
- When the deadline clips the initial sleep, sync and async waits continue until a
  coarse clock observes expiry, even if the settling requests exceed the initial step.
- Long malformed numeric durations parse without quadratic repeated-digit backtracking.
  Unit conversion rounds once, after scaling to seconds. Only then are numeric
  underflow and overflow rejected, rather than disabling the CLI limit.
  Large finite budgets are enforced without overflowing a Windows process wait.
  Only ASCII letters are accepted in the explicit infinity literal.
- `timeout()` never returns the unbounded sentinel for a finite expiry, even when
  subtracting the clock overflows. `split()` rejects text, raw bytes and non-sequence
  iterables; convert finite iterables to lists before passing them as weights.
  Text or raw bytes as individual weights raise `TypeError`; out-of-range numeric
  weights raise `ValueError`. Extreme weighted ratios are scaled before rounding
  to avoid losing representable time.
- Pickle rebasing keeps finite deadlines finite even when the remaining budget
  exceeds the float range. Waits recheck the budget before scheduling and close
  unstarted raw coroutines if reading the clock fails.

### Added

- Runnable public docstrings, complete usage examples, reference-source manifest,
  seeded properties, installed-wheel checks, and bounded-error contracts.

## [0.2.0]

Additive API. Behaviour changes for 0.1.0 callers are listed under Changed.

### Added

- `Deadline.check(step=None)` returns the seconds left or raises `DeadlineExceeded`,
  whose `step` and `overrun` attributes say where and how late.
- `DeadlineExceeded`: the same class as `DeadlineExpired`, under the Go and gRPC name.
- `Deadline.timeout(cap=None, *, unbounded=None)`: a stdlib `timeout=` value that is
  never negative; infinite deadlines return the `unbounded` sentinel.
- `Deadline.child(seconds)`: a deadline never later than its parent.
- `Deadline.split(parts)`: lazy per-step deadlines by count or weights, with unused
  time rolling over to later steps.
- `Deadline.after`, `Deadline.at` and `Deadline.never` constructors; `when`, `elapsed`
  and `infinite` properties.
- `Deadline.sleep_until(when)` and `Deadline.wait_until(predicate, interval)`.
- Async: `Deadline.sleep_async(step)` and `Deadline.wait_for(awaitable, step=None)`.
- `repr`, pickling that rebases the time left on load, and `copy` support.
- `deadliner DURATION COMMAND...` CLI (also `python -m deadliner`) with GNU `timeout`
  exit statuses.
- `Clock`, `Sleep` and `AsyncSleep` type aliases for annotating injected clocks.
- `GUIDE.md` with the full API, the rules it follows and recipes.

### Changed

- A `NaN` budget, step or cap now raises `ValueError` instead of building a deadline
  that reported zero time left yet never expired, or silently doing nothing.
- `sleep` cut short by the deadline now returns only once `expired` is true, even on
  a clock coarser than the sleep (Windows before Python 3.13), so `sleep` followed by
  `check` reliably raises.
- `copy.copy` and `copy.deepcopy` return an exact clone that shares the clock; a deep
  copy no longer copies the clock or sleep callables.

## [0.1.0]

- First release.
- `Deadline`: a monotonic time budget with `remaining`, `expired`, `sleep` (never
  oversleeps past the deadline) and `raise_if_expired`.
- `DeadlineExpired`: the default error raised when a deadline has passed.
