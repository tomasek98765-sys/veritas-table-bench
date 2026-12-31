"""Keep the optional observer form bound to the exact participant materials. No study data."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from veritas.studio import __version__, webpage
from veritas.studio.contracts import check

ROOT = Path(__file__).resolve().parents[2] / "examples" / "studio" / "tryout"
FORM = ROOT / "OBSERVER.html"
CARD = ROOT / "TASK.txt"


def materials():
    return dict(studio=__version__, app_sha256=sha256(webpage.build()).hexdigest(),
                task_sha256=sha256(CARD.read_bytes()).hexdigest())


def rendered(source, pins):
    html = source.decode("utf-8")
    check("\r" not in html, "use LF for offline materials")
    for field, value in pins.items():
        name = "veritas-" + field.replace("_", "-")
        html, count = re.subn(f'<meta name="{name}" content="[^"]*">', f'<meta name="{name}" content="{value}">', html)
        check(count == 1, "expected one worksheet metadata field " + name)
    for tag in ("style", "script"):
        body, = re.findall(f"<{tag}>(.*?)</{tag}>", html, re.S)
        html, count = re.subn(f"{tag}-src 'sha256-[^']*'", f"{tag}-src 'sha256-{webpage.pin(body)}'", html)
        check(count == 1, "missing or duplicate content policy")
    return html.encode("utf-8")


def verify(*, refresh=False):
    check(FORM.is_file() and not FORM.is_symlink() and CARD.is_file() and not CARD.is_symlink(),
          "expected local participant materials")
    current = FORM.read_bytes()
    pins = materials()
    required = rendered(current, pins)
    if current != required:
        check(refresh, "participant materials changed, review before running tools.studio.worksheet --refresh")
        FORM.write_bytes(required)
    return pins


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--refresh", action="store_true", help="update only the form's metadata and integrity pins")
    print(json.dumps(verify(refresh=cli.parse_args().refresh), indent=2))
