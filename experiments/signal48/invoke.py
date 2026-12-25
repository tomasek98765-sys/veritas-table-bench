"""Entry point copied into one private operator directory. Use only via collect.py."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys


def main():
    root = Path(__file__).resolve().parent
    if not sys.flags.isolated or Path.cwd().resolve() != root or (root / "train.py").exists():
        raise RuntimeError("run from a separate staged reader directory with Python -I")
    sys.path.insert(0, str(root))
    import spec
    from tools import assigned_reader
    from veritas.protocol import read_file

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=spec.READERS)
    parser.add_argument("pin")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    weights = read_file(Path("weights.npz"))
    spec.check(args.kind, read_file(Path("model.py")), weights)
    import model
    import numpy as np

    day = datetime.now(timezone.utc).date().isoformat()
    system = dict(spec.declaration(args.kind), date=day)
    params = system["parameters"]
    if np.__version__ != params["numpy"] or model.LIMIT != params["max_output_tokens"]:
        raise ValueError("different NumPy version or decoding budget")
    w = model.load_weights(weights, args.kind)
    opts = dict(system=system, expected_sha256=args.pin)
    ready = assigned_reader.preflight("assignment", **opts)
    if ready.reader != spec.READERS.index(args.kind) + 1 or ready.count != 48:
        raise ValueError("wrong reader position or size")
    if args.check:
        print(args.kind, "preflight OK", ready.count, ready.requests_sha256)
        return

    def reply(prompt: str) -> str:
        return model.generate(w, prompt)

    receipt = assigned_reader.run("assignment", "log", reply, **opts)
    if receipt.pending or receipt.recorded != ready.count or receipt.added != ready.count:
        raise ValueError("incomplete first-attempt log")
    print(args.kind, "first responses", receipt.recorded, receipt.requests_sha256)


if __name__ == "__main__":
    main()
