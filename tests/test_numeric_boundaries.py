from __future__ import annotations

import math
import os
import subprocess
import sys
from decimal import ROUND_DOWN, localcontext
from fractions import Fraction
from pathlib import Path
from types import TracebackType

import pytest

from deadliner import Deadline, _cli
from deadliner._cli import main, parse_duration

from conftest import FakeClock


@pytest.mark.parametrize("text", ["1e-9999", "0.001e-9999m", "41e-327m", "1e309", "1e308d"])
def test_unrepresentable_numeric_duration_never_disables_the_limit(text: str) -> None:
    with pytest.raises(SystemExit) as result:
        main([text, sys.executable, "-S", "-c", "pass"])
    assert result.value.code == 125


@pytest.mark.parametrize("text", ["0", "0.000", "0e-9999", "0e+9999", "0.000e-9999h"])
def test_literal_zero_keeps_its_documented_meaning(text: str) -> None:
    assert parse_duration(text) == 0.0


def test_representable_positive_subnormal_remains_positive() -> None:
    assert parse_duration("5e-324") == math.ulp(0.0)


@pytest.mark.parametrize(
    ("number", "unit", "factor"),
    [
        ("1e-325", "d", 86_400),
        ("1e-323", "d", 86_400),
        ("1e-324", "m", 60),
        ("42e-327", "m", 60),
        ("4e-326", "h", 3_600),
        ("0.03", "m", 60),
        ("0.07", "h", 3_600),
        ("0.07", "d", 86_400),
    ],
)
def test_unit_conversion_rounds_once_to_the_exact_rational_oracle(
    number: str, unit: str, factor: int
) -> None:
    expected = float(Fraction(number) * factor)
    assert 0.0 < expected < math.inf
    with localcontext() as context:
        context.prec = 2
        context.rounding = ROUND_DOWN
        assert parse_duration(number + unit) == expected


def test_large_finite_budget_runs_a_real_cli_child_with_its_own_exit_status() -> None:
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [
            sys.executable,
            "-S",
            "-m",
            "deadliner",
            "1e300",
            "--",
            sys.executable,
            "-S",
            "-c",
            "raise SystemExit(7)",
        ],
        env={**os.environ, "PYTHONPATH": str(root / "src")},
        cwd=root,
        check=False,
        timeout=10,
    )
    assert result.returncode == 7


@pytest.mark.parametrize("text", ["\u0131nf", "\u0130nfinity", "inf\u0131nity"])
def test_non_ascii_infinity_spellings_are_invalid(text: str, tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    started = tmp_path / "child-started"
    result = subprocess.run(
        [
            sys.executable,
            "-S",
            "-m",
            "deadliner",
            text,
            "--",
            sys.executable,
            "-S",
            "-c",
            "from pathlib import Path; import sys; Path(sys.argv[1]).touch()",
            str(started),
        ],
        env={**os.environ, "PYTHONPATH": str(root / "src")},
        cwd=root,
        check=False,
        timeout=10,
    )
    assert result.returncode == 125
    assert not started.exists()
    with pytest.raises(ValueError, match="invalid duration"):
        parse_duration(text)


@pytest.mark.parametrize("text", ["Inf", "INFINITY", "iNfInItYm"])
def test_ascii_case_insensitive_infinity_remains_explicit(text: str) -> None:
    assert parse_duration(text) == math.inf


def test_finite_expiry_with_unrepresentable_remainder_is_not_unbounded() -> None:
    biggest = sys.float_info.max
    deadline = Deadline.at(biggest, clock=lambda: -biggest)
    assert not deadline.infinite
    assert deadline.timeout(unbounded=-1) == biggest
    assert deadline.timeout(math.inf, unbounded=-1) == biggest
    assert deadline.timeout(11.0, unbounded=-1) == 11.0


@pytest.mark.parametrize("parts", ["123", b"123", bytearray(b"123"), iter((1, 2))])
def test_split_rejects_text_and_non_sequence_iterators(parts: object) -> None:
    with pytest.raises(TypeError, match="sequence"):
        Deadline(10).split(parts)  # type: ignore[arg-type]


@pytest.mark.parametrize("completion", ["exit", "expire", "interrupt"])
def test_chunked_wait_preserves_one_deadline_and_one_process(
    monkeypatch: pytest.MonkeyPatch, fake: FakeClock, completion: str
) -> None:
    waits: list[float] = []
    calls: list[str] = []

    class Child:
        def __init__(self, command: list[str]) -> None:
            assert command == ["child"]
            calls.append("start")

        def __enter__(self) -> Child:
            return self

        def __exit__(
            self,
            exc_type: type[BaseException] | None,
            exc: BaseException | None,
            trace: TracebackType | None,
        ) -> None:
            calls.append("close")

        def wait(self, *, timeout: float) -> int:
            waits.append(timeout)
            fake.now += timeout
            if len(waits) == 1 or completion == "expire":
                raise subprocess.TimeoutExpired(["child"], timeout)
            if completion == "interrupt":
                raise KeyboardInterrupt
            return 7

        def kill(self) -> None:
            calls.append("kill")

    monkeypatch.setattr(_cli, "_MAX_WAIT", 4.0)
    monkeypatch.setattr(_cli, "Deadline", fake.deadline)
    monkeypatch.setattr(subprocess, "Popen", Child)
    expected = {"exit": 7, "expire": 124, "interrupt": 130}
    assert main(["5", "child"]) == expected[completion]
    assert waits == [4.0, 1.0]
    assert calls == (["start", "close"] if completion == "exit" else ["start", "kill", "close"])
