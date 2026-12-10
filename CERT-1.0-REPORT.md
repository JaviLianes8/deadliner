# deadliner 1.0.0 certification report

Preparation resumed from 1e7a670. Main is 8064ed4 (0.2.0). PyPI returned HTTP 200
on 2026-11-03: 0.2.0 was published on 2026-10-31. The earlier 404 is obsolete.

Historical preparation checkpoint (2026-11-03; see the later status below):
- [x] Resume release branch without discarding the existing report commit
- [x] Baseline: four gates and strict tests typing; 1,312 tests passed
- [x] API, errors, typing, public examples (items 1 to 5)
- [x] Contracts, seeded properties, fetched references (items 6, 7, 9)
- [x] README, GUIDE, dated CHANGELOG and metadata (items 11 to 13)
- [ ] Built-wheel consumers, PyPI upgrade, distribution inspection (items 8, 14)
- [ ] Every installed supported interpreter (item 10)
- [ ] Mutation round and final gates (items 18, 15)
- [ ] PR and guard
- [ ] Independent reviewer and five QA lenses (items 16, 19): pending
- [ ] Merge and publish (item 17): pending

## API decisions

The six names and operation signatures remain. Callable aliases become structural
protocols, with their own runnable documentation. Functions remain compatible.
Errors omit caller labels and CLI input; attributes retain the requested label.
Finite weight sums no longer overflow, tiny suffixes remain usable, and final split
expiry is exact. Cancellation retrieves eventual errors on both cleanup paths.
All differences from 0.2.0 are listed in CHANGELOG and GUIDE. Callback contracts,
float precision, cooperative cancellation, sleep overshoot, subclass-state limits,
and direct-child CLI termination are explicit.

## Ground truth

Sources fetched on 2026-11-03 by `scripts/fetch_upstream.py` to an external scratch
directory. `UPSTREAM-MANIFEST.json` records URLs, pinned revisions where available,
byte counts, SHA-256 and licences. No downloaded text is committed or shipped.
`tests/test_upstream.py` verifies hashes before extracting GNU exit codes, checking
the Go parent-deadline branch, and exercising Python's monotonic clock contract.
The independent runtime oracle is local GNU coreutils timeout 8.32. The existing
real stdlib tests exercise queue, lock, subprocess, sockets and async timeouts.
The GNU web manual endpoint timed out; its official v9.7 source was fetched instead.

## Properties and contracts

Hand-generated cases are labelled separately from fetched evidence. Three seeds
produce 3,000 weighted splits checked with exact Fraction arithmetic; three seeds
produce 30,000 hostile duration strings; two seeds exercise 20,000 clock/child/cap
combinations. Long malformed numeric strings, huge labels, extreme finite weights,
exact expiry and cleanup cancellation have explicit regression contracts.

## Candidate status, 2026-12-10

PyPI still reported **0.2.0** at verification. The published wheel's SHA-256 matched
PyPI's metadata and its nine package files matched the 0.2.0 source baseline
(commit `8064ed4`, allowing for line endings). The 1.0.0 date is the candidate
date, not a publication receipt.

| Items | Current evidence |
| --- | --- |
| 1–7 | Six stable exports and API defaults, documented protocol transition, executable reference examples, typed and bounded diagnostics, per-operation contracts, and refetched pinned CPython, Go, and GNU references. Runtime comparisons used GNU timeout 9.7 and the Go 1.25.0 context implementation. |
| 8, 14 | Source archive and wheel passed strict metadata and content checks, including RECORD hashes. Clean consumer and actual PyPI 0.2.0 upgrade worked outside the checkout; both CLI entry forms worked, and installed typing was checked independently. |
| 9 | Seeded cases use exact rational split expectations, hostile duration strings, and clock/cap/child invariants. Separate regression cases pin extreme weighted tails, clipped coarse-clock sleeps, invalid asyncio ownership, and callback inheritance. |
| 10 | Linux CPython 3.10.22 had 1,397 passing tests; 3.11.18, 3.12.16, 3.13.18, and 3.14.10 had 1,398 each, with no skips. The additional test covers Python 3.11+ asyncio timeout contexts. Matrix measured at `cb349ae81073fcde9dd5a0fb779a75e60ca8509b`. Native Windows, macOS, and free-threaded runtimes were not exercised. |
| 11–13 | README and GUIDE examples, exact version and production metadata, strict Twine, and dated candidate CHANGELOG. |
| 15 | Author format, lint, strict type checking, build, distribution validation and full matrix passed at `cb349ae81073fcde9dd5a0fb779a75e60ca8509b`. See scope notes for the later editorial-only changes. |
| 16 | **PASS**, independent final review at `d9d3435f339930d19a1cbaf483c66b8fba5c31f8`: from a clean clone, runtime AST matched the reviewed code, formatting, lint and strict typing passed, both rebuilt distributions passed strict Twine, and all 1,398 tests passed on CPython 3.12.16 with the actual PyPI 0.2.0 upgrade enabled. |
| 17 | **Pending:** final PR/trace guard, merge, tag and publication. Build-only PowerShell and exact-version read-only checks were exercised on Linux; nothing was uploaded. |
| 18 | Author check at `cb349ae81073fcde9dd5a0fb779a75e60ca8509b`: all 28 single-site faults in disposable source copies failed named tests. |
| 19 | Independent lens verdicts and the scope retained since their tested revisions are recorded below. |

### Independent QA rounds

| Lens | Passing round | Tested revision | Evidence |
| --- | --- | --- | --- |
| A. Public API and docs | 3 | `b14bd515e02758c6da9b52b058f05b649ef51b83` | Installed-wheel API, old PyPI pickle compatibility, closed-loop expiry, falsey callbacks and corrected public sleep semantics; 59 targeted tests passed. |
| B. Correctness and ground truth | 2 | `8d12da77b6c4c0730a609cd5b7592c65ecf51964` | Refetched source hashes, live Go and GNU oracles, CPython cancellation behavior, 5,000 independently seeded rational split sequences and extreme clocks. |
| C. Robustness | 2 | `8d12da77b6c4c0730a609cd5b7592c65ecf51964` | 15 external tests: clipped sleeps still observe expiry, invalid loop/self waits fail promptly without unwanted cancellation, and cleanup errors are retrieved. |
| D. Packaging and external consumers | 2 | `8d12da77b6c4c0730a609cd5b7592c65ecf51964` | Isolated build, strict Twine, RECORD integrity, real upgrade and typed consumer; 1,394 tests from the extracted sdist. PowerShell 7.4.22 build-only and fail-closed paths on Linux; no Windows or live upload. |
| E. Contract strength | 3 | `cb349ae81073fcde9dd5a0fb779a75e60ca8509b` | All 18 independent single-site faults in the final round were rejected, including the previous surviving weighted-tail and registry-denial mutations. |

### Scope retained

From the B/C/D passing revision to the A passing revision, only the public async
sleep docstring changed. From the A revision to the E revision, only assertions in
two regression-test files changed: one adds a rational overflow-span witness; the
other requires registry authorization errors to propagate. No runtime logic,
public signatures, dependency metadata, or release preflight code changed in those
steps. Rebuilt distributions and all author gates were checked at the E revision.

After the E revision, only the private async sleep docstring, the candidate date in
CHANGELOG and this report changed. The private wording aligns with the previously
verified public behavior. Earlier results are recorded at their original revisions;
they are not an independent verdict on a newly built distribution.

### Final independent verification

The reviewer independently rebuilt and verified the wheel SHA-256
`88b5e0692ff8f5a15a08e549fe58bc789f6df390c86add661f800a73cbbfa3b9`
and source archive SHA-256
`1bece69f6514983a4e046f4d76042aa0ea6a5e7fd47b85da34a198036782a3f1`.
The reference hashes matched; six separate mutations on the behaviorally identical
code at `cb349ae81073fcde9dd5a0fb779a75e60ca8509b` all failed targeted tests.
This final verdict record changes only the certification report, which is not
shipped in either distribution. The read-only registry check still found no 1.0.0.

## Windows boundary checkpoint

- [x] Reproduced the finite command timeout, underflow/overflow and split input
  defects on CPython 3.13 for Windows before changing the implementation.
- [x] Added regressions and corrected finite waits, numeric CLI bounds, finite
  timeout saturation and split input validation.
- [ ] Rerun full source, packaging and mutation gates on the corrected candidate.
- [ ] Fresh independent QA lenses and final reviewer on the corrected candidate.
- [ ] Final guard, merge, and publication through the release queue.

Earlier passing verdicts above are historical and do not certify these later code
changes. A clean interpreter and a real subprocess reproduced the Windows wait
failure.

### Follow-up boundary checks

- [x] Reproduced nested text weights, split precision, finite pickle rebasing, and
  pre-scheduling async deadline and clock-error findings.
- [x] Added the two settling and coroutine disposal mutation contracts.
- [ ] Rerun author gates and independent rounds at the corrected revision.

Prior evidence remains tied to its cited revisions; it does not certify the
corrected candidate.
