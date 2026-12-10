"""Read-only preflight for two freshly built deadliner distributions."""

from __future__ import annotations

import argparse
import re
import tarfile
import urllib.error
import urllib.request
import zipfile
from email.parser import BytesParser
from pathlib import Path
from urllib.parse import quote


def _identity(data: bytes) -> tuple[str, str]:
    fields = BytesParser().parsebytes(data, headersonly=True)
    names = fields.get_all("Name") or []
    versions = fields.get_all("Version") or []
    if len(names) != 1 or len(versions) != 1:
        raise ValueError("artifact must declare one name and version")
    return str(names[0]), str(versions[0])


def candidate_version(wheel: Path, sdist: Path) -> str:
    """Extract and cross-check the package identity in the wheel and sdist."""
    with zipfile.ZipFile(wheel) as wz:
        entries = [item for item in wz.namelist() if item.endswith(".dist-info/METADATA")]
        if len(entries) != 1:
            raise ValueError("expected exactly one wheel metadata file")
        name, version = _identity(wz.read(entries[0]))
    with tarfile.open(sdist, "r:gz") as tz:
        entries = [
            member.name
            for member in tz.getmembers()
            if member.isfile() and re.fullmatch(r"[^/]+/PKG-INFO", member.name)
        ]
        if len(entries) != 1:
            raise ValueError("expected exactly one sdist metadata file")
        source = tz.extractfile(entries[0])
        if source is None or _identity(source.read()) != (name, version):
            raise ValueError("wheel and sdist metadata disagree")
    if name != "deadliner" or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("expected a stable deadliner version")
    if wheel.name != f"deadliner-{version}-py3-none-any.whl":
        raise ValueError("wheel filename disagrees with metadata")
    if sdist.name != f"deadliner-{version}.tar.gz":
        raise ValueError("sdist filename disagrees with metadata")
    return version


def require_new_version(version: str) -> None:
    """Accept only a 404 for this exact version; network failures fail closed."""
    url = f"https://pypi.org/pypi/deadliner/{quote(version, safe='')}/json"
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            if response.status != 200:
                raise RuntimeError(f"unexpected HTTP status {response.status}")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return
        raise
    raise RuntimeError(f"deadliner {version} already exists on PyPI")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("sdist", type=Path)
    args = parser.parse_args()
    version = candidate_version(args.wheel, args.sdist)
    require_new_version(version)
    print(f"deadliner {version}: registry reports no existing release (no upload)")


if __name__ == "__main__":
    main()
