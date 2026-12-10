# Contributing

Thanks for taking the time. This project keeps a small, predictable shape.

## Setup

```
pip install -r requirements-dev.txt
```

## Before you open a pull request

- Keep public API in `src/deadliner/__init__.py`; internals live in `_`-prefixed modules.
- Add a test for the behaviour you change. Unit tests inject the clock and sleeps and
  never wait for real. Tests that use the real clock (`tests/test_stdlib_real.py`)
  assert lower bounds plus a generous ceiling only, so they cannot flake.
- Run `scripts/check.ps1` (format, lint, types, tests) and make sure it passes.
- One logical change per commit, imperative subject line.

Open an issue first if the change is large or shifts the public API.

## Release preflight

`scripts/release.ps1` builds into a fresh staging directory, checks both distributions
and checks the exact candidate version against PyPI. It does not publish by default.
Only the maintainer should pass `-Upload`, after certification and approval, using
the usual Twine credentials. The preflight can also run without PowerShell:
build with `python -m build`, validate with `python -m twine check --strict dist/*`,
then pass the new wheel and source archive paths to `python scripts/release_check.py`.
