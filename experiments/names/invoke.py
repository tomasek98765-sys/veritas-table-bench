"""Run one assigned model after the frozen packet and the operator have been checked."""

import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys


def main():
    folder = Path(__file__).resolve().parent
    if not sys.flags.isolated or Path.cwd().resolve() != folder or (folder / "train.py").exists():
        raise ValueError("use a staged operator directory and python -I")
    sys.path.insert(0, str(folder))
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

    system = dict(spec.declaration(args.kind), date=datetime.now(timezone.utc).date().isoformat())
    if (system["parameters"]["numpy"] != np.__version__
            or system["parameters"]["max_output_tokens"] != model.LIMIT):
        raise ValueError("different model configuration")
    options = dict(system=system, expected_sha256=args.pin)
    w = model.load_weights(weights, args.kind)
    plan = assigned_reader.preflight("assignment", **options)
    if (plan.reader != spec.READERS.index(args.kind) + 1 or plan.count != 240
            or plan.requests_sha256 != "b6915151c7fc131474f808daeb403c5a23ae51e9a646c2ec73643e2becb8a08f"):
        raise ValueError("unexpected study assignment")
    if args.check:
        print(args.kind, "ready", plan.count, plan.requests_sha256)
        return
    receipt = assigned_reader.run("assignment", "log", lambda prompt: model.generate(w, prompt), **options)
    if receipt.pending or receipt.recorded != plan.count or receipt.added != plan.count:
        raise ValueError("incomplete first response collection")
    print(args.kind, "saved", receipt.recorded, receipt.requests_sha256)


if __name__ == "__main__":
    main()
