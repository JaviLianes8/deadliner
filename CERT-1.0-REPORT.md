# deadliner 1.0.0 certification report

## Final scorecard

Runtime and distribution input revision: `36317aa8302e821d92f2d79168fe018ca50d5cb7`. This final record is documentation-only; the certification report is excluded from both archives. PyPI 0.2.0 was the installed upgrade baseline.

| Item | Check | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Stable API | PASS | Six public exports and signatures preserved. Changes in numeric timeout, error types, finite rebasing and wait behavior are documented in CHANGELOG and exercised by the upgrade and regression contracts. |
| 2 | Exact exports | PASS | Public surface/import contract verified; examples import only public names. |
| 3 | Executable docs | PASS | Public doctests and the six README/GUIDE Python examples were run; installed CLI examples checked separately. |
| 4 | Strict typing | PASS | Strict source and test typing passed. The installed distributions include py.typed. |
| 5 | Bounded typed errors | PASS | Tests cover huge labels, nested text weights, unsupported numbers and command errors without echoing user input. |
| 6 | Public contracts | PASS | Contracts cover final-unit rounding, Unicode rejection before process start, extreme weighted heads/tails, finite pickle rebasing, coroutine ownership and exact-expiry settling. |
| 7 | Ground truth | PASS | Fresh pinned CPython, Go and GNU sources were checked against the manifest; live GNU timeout 8.32 and Fraction oracles independently checked behavior. Downloaded source bodies remain outside the distributions. |
| 8 | Installed e2e | PASS | Clean wheel install and genuine PyPI 0.2.0 upgrade worked in separate external environments on the PC. Consumer and pip check passed; both installed CLI entry forms ran. |
| 9 | Robustness | PASS | Seeded parser, property and scaling tests passed. Lens C confirmed bounded adversarial input, finite pickle and asyncio ownership on the exact candidate. |
| 10 | Supported local Pythons | PASS | Seven Windows builds on the original PC: 3.10.19 passed 1,443; 3.11.9, 3.12.12, 3.13.2, 3.13.17, 3.14.2 and free-threaded 3.14.2t each passed 1,444. All 10,107 passed; zero skips. The wheel install and real PyPI upgrade ran on every build. |
| 11 | README and strict Twine | PASS | README and GUIDE examples executed. Strict Twine passed on wheel and sdist; absolute project links and release scope reviewed. |
| 12 | Dated changes | PASS | CHANGELOG has a 1.0.0 candidate section dated 2026-12-10, without a publication claim. |
| 13 | Stable metadata | PASS | Version 1.0.0, Production/Stable, Python 3.10 through 3.14 classifiers, MIT, project URLs, keywords and no runtime dependencies. |
| 14 | Archive inspection | PASS | Independent wheel RECORD verification covered 16 entries; 41 tracked sdist payload files matched Git blobs with generated PKG-INFO. LICENSE and py.typed shipped; no scratch or fetched references shipped. |
| 15 | Individual gates | PASS | Format, lint and strict source typing each exited 0 separately; strict source and test typing also passed. Full pytest exited 0 in all seven Windows builds. |
| 16 | Independent review | PASS | Separate reviewer ran exact CLI/docs and rational oracles, audited archive hashes and final matrix/mutation logs, and found no remaining functional finding after rechecking both parser corrections. |
| 17 | Release route | Complete through queue | [PR #4](https://github.com/JaviLianes8/deadliner/pull/4) from release/1.0.0 passed the trace guard (CLEAN), was squash-merged as `52b358061bdf0c5fa367bb25fd5e94944c1e5ff7`, and was added to the publication queue. No manual upload. |
| 18 | Mutation proof | PASS | Sixteen deliberate single-site faults were rejected on the exact candidate. Named failing contracts below; the mutation clone was restored. |
| 19 | Independent QA | PASS | Final verdicts A through E recorded below against the same candidate. |

## Windows verification

The CPython 3.13.17 (Windows AMD64) run used a clean checkout at the squash commit `52b358061bdf0c5fa367bb25fd5e94944c1e5ff7`. The only difference from the tested code revision was this report. All 1,444 tests passed in 24.51 seconds, with no skips. Both `test_installed_wheel_and_cli[clean]` and `test_installed_wheel_and_cli[upgrade]` ran. Pip fetched the published `deadliner==0.2.0` wheel from PyPI without a cache, installed it in a fresh virtual environment, and upgraded it in place with the rebuilt 1.0.0 wheel. Both archives matched the certified SHA-256 digests below. Fresh pinned references and GNU timeout 8.32 were exercised.

## Final independent QA

All rows refer to `36317aa8302e821d92f2d79168fe018ca50d5cb7`.

| Lens | Verdict | Executed evidence |
| --- | --- | --- |
| A: API and documentation | PASS | 110 directed Windows tests, six runnable README/GUIDE examples, real CLI and eager typed weight errors. |
| B: Correctness and ground truth | PASS | 696 Fraction comparisons, 1,320 ASCII infinity forms and 50 malformed inputs, plus weighted, pickle and async witnesses. |
| C: Adversarial and robustness | PASS | Six real Unicode CLI rejects before child invocation, valid ASCII behavior, bounded hostile inputs, finite pickle and async ownership. |
| D: Packaging and installed consumer | PASS | Independent strict archive and integrity checks, fresh external clean install and real PyPI upgrade, and both installed CLI routes passed. The original six runs were audited; the additional 3.13.17 run used the same certified code and byte-identical distributions. |
| E: Contract strength | PASS | Removing the ASCII grammar flag failed all three targeted Unicode checks; all 22 restored checks passed, including earlier independent overflow, coroutine and rounding witnesses. |

### Author mutation round, exact candidate

| Mutation | Fault | Contract that failed |
| --- | --- | --- |
| M01 | nested text accepted | `tests/test_certification_boundaries.py::test_split_does_not_convert_text_weights_to_numbers` |
| M02 | underflow tail before scaling | `tests/test_certification_boundaries.py::test_extreme_weighted_tail_survives_before_conversion_to_float` |
| M03 | underflow head before scaling | `tests/test_certification_boundaries.py::test_extreme_weighted_head_survives_before_conversion_to_float` |
| M04 | pickle serializes overflow as unbounded | `tests/test_certification_boundaries.py::test_pickle_preserves_finite_extreme_expiry` |
| M05 | finite rebase overflows | `tests/test_certification_boundaries.py::test_pickle_rebase_keeps_a_finite_deadline_when_clock_moves_to_the_limit` |
| M06 | schedule after the second read expires | `tests/test_certification_boundaries.py::test_wait_stops_if_clock_expires_before_scheduling` |
| M07 | leak raw coroutine on clock error | `tests/test_certification_boundaries.py::test_clock_exception_disposes_only_the_raw_coroutine[False]` |
| M08 | cancel caller Future on clock error | `tests/test_certification_boundaries.py::test_clock_exception_disposes_only_the_raw_coroutine[True]` |
| M09 | discard sampled overrun | `tests/test_certification_boundaries.py::test_wait_stops_if_clock_expires_before_scheduling` |
| M10 | sleep_until equality does not settle | `tests/test_certification_boundaries.py::test_sleep_until_equal_to_expiry_settles_on_a_quantized_clock` |
| M11 | discard public step label | `tests/test_certification_boundaries.py::test_wait_stops_if_clock_expires_before_scheduling` |
| M14 | expired wait leaks raw coroutine | `tests/test_certification_boundaries.py::test_expired_wait_closes_the_raw_coroutine` |
| M15 | convert to binary float before applying unit | `tests/test_numeric_boundaries.py::test_unit_conversion_rounds_once_to_the_exact_rational_oracle` |
| M16 | let unicode infinity bypass grammar | `tests/test_numeric_boundaries.py::test_non_ascii_infinity_spellings_are_invalid` |
| M17 | let genuine scaled underflow disable the limit | `tests/test_numeric_boundaries.py::test_unrepresentable_numeric_duration_never_disables_the_limit[41e-327m]` |
| M18 | round scaled decimal with insufficient precision | `tests/test_numeric_boundaries.py::test_unit_conversion_rounds_once_to_the_exact_rational_oracle` |

### Distributions

- Wheel SHA-256: `c5a4abdacc1039356ff9c87fc6a29fc94270d36456869db5a8e801571b556e14`.
- Source archive SHA-256: `fc29cd30b890e3dd14c3fcf62c23518679aebe11f6fa39b6a8c6ed0f65e7aca5`.
