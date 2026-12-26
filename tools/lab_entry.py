"""Launcher for the extracted Veritas ZIP. Run python -IBS Lab.py --help."""

from pathlib import Path
import sys


def main():
    if sys.version_info < (3, 10):
        raise SystemExit("Use Python 3.10+ / Použij Python 3.10 nebo novější.")
    root = Path(__file__).resolve().parent / "developer"
    if not (root / "tools/lab.py").is_file() or not (root / "veritas/__init__.py").is_file():
        raise SystemExit("Extract the entire ZIP first. / Nejdřív rozbal celý ZIP.")
    sys.path.insert(0, str(root))
    from tools.lab import main as start

    return start()


if __name__ == "__main__":
    raise SystemExit(main())
