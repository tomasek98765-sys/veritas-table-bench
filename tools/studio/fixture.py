"""Use sandboxed Chromium and require exact copies of trusted source assets before execution."""
from __future__ import annotations

import os
from pathlib import Path
import shutil

from veritas.studio import webpage


def launch(playwright):
    executable = shutil.which("google-chrome") or shutil.which("chromium")
    return playwright.chromium.launch(headless=True, executable_path=executable, chromium_sandbox=True)


def checked(expected: bytes, path: Path | None) -> bytes:
    if path is None:
        return expected
    if path.is_symlink() or not path.is_file() or path.stat().st_size != len(expected):
        raise ValueError("unexpected offline test page")
    actual = path.read_bytes()
    if actual != expected:
        raise ValueError("test page differs from this checkout")
    return actual


def build(path: Path | None = None) -> bytes:
    if path is None and (target := os.environ.get("VERITAS_STUDIO_HTML")):
        path = Path(target)
    return checked(webpage.build(), path)
