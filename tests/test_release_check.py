"""Offline behavior of the read-only packaging preflight (no upload code)."""

from __future__ import annotations

import io
import runpy
import tarfile
import urllib.error
import urllib.request
import zipfile
from email.message import Message
from pathlib import Path
from typing import Any

import pytest

_SCRIPT = Path(__file__).parents[1] / "scripts" / "release_check.py"


@pytest.mark.parametrize("sdist_version", ["1.0.0", "0.2.0"])
def test_wheel_and_sdist_must_have_the_same_identity(tmp_path: Path, sdist_version: str) -> None:
    wheel = tmp_path / "deadliner-1.0.0-py3-none-any.whl"
    archive = tmp_path / "deadliner-1.0.0.tar.gz"
    with zipfile.ZipFile(wheel, "w") as w:
        w.writestr("deadliner-1.0.0.dist-info/METADATA", "Name: deadliner\nVersion: 1.0.0\n")
    with tarfile.open(archive, "w:gz") as source:
        metadata = f"Name: deadliner\nVersion: {sdist_version}\n".encode()
        info = tarfile.TarInfo("deadliner-1.0.0/PKG-INFO")
        info.size = len(metadata)
        source.addfile(info, io.BytesIO(metadata))
    check = runpy.run_path(str(_SCRIPT))["candidate_version"]
    if sdist_version == "1.0.0":
        assert check(wheel, archive) == "1.0.0"
    else:
        with pytest.raises(ValueError, match="disagree"):
            check(wheel, archive)


@pytest.mark.parametrize("status", [200, 401, 403, 404, 429, 503, None])
def test_preflight_fetches_only_exact_version_and_fails_closed(
    monkeypatch: pytest.MonkeyPatch, status: int | None
) -> None:
    class Response(io.BytesIO):
        status = 200

    def request(url: str, *, timeout: float) -> Any:
        assert url == "https://pypi.org/pypi/deadliner/1.0.0/json"
        assert timeout > 0
        if status is None:
            raise urllib.error.URLError("TLS error")
        if status != 200:
            raise urllib.error.HTTPError(url, status, "unexpected response", Message(), None)
        return Response()

    monkeypatch.setattr(urllib.request, "urlopen", request)
    require = runpy.run_path(str(_SCRIPT))["require_new_version"]
    if status == 404:
        require("1.0.0")
    elif status == 200:
        with pytest.raises(RuntimeError, match="already exists"):
            require("1.0.0")
    elif status is None:
        with pytest.raises(urllib.error.URLError):
            require("1.0.0")
    else:
        with pytest.raises(urllib.error.HTTPError) as caught:
            require("1.0.0")
        assert caught.value.code == status
