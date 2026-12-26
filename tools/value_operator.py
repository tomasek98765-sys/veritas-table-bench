"""Run one private development assignment using a previously fitted local reader."""

import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys


def main():
    directory = Path(__file__).resolve().parent
    if not sys.flags.isolated or Path.cwd().resolve() != directory or Path("train.py").exists():
        raise ValueError("use a staged operator directory and Python -I")
    sys.path.insert(0, str(directory))
    import spec
    from tools import assigned_reader
    from veritas.protocol import read_file

    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("name", choices=spec.READERS)
    cli.add_argument("sha256")
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    raw = read_file(Path("weights.npz"))
    spec.check(args.name, read_file(Path("model.py")), raw)

    import model
    import numpy as np
    system = dict(spec.declaration(args.name), exposure="public", date=datetime.now(timezone.utc).date().isoformat())
    if np.__version__ != system["parameters"]["numpy"] or model.LIMIT != system["parameters"]["max_output_tokens"]:
        raise ValueError("use the original NumPy and output limit")
    settings = dict(system=system, expected_sha256=args.sha256)
    weights = model.load_weights(raw, args.name)
    record = assigned_reader.preflight("assignment", **settings)
    if record.reader != spec.READERS.index(args.name) + 1 or record.count < 96 or record.count % 24:
        raise ValueError("wrong reader or number of presentations")
    if args.check:
        print(args.name, record.count, "verified", record.requests_sha256)
        return
    receipt = assigned_reader.run("assignment", "log", lambda text: model.generate(weights, text), **settings)
    if receipt.pending or receipt.recorded != record.count or receipt.added != record.count:
        raise ValueError("incomplete collection. Preserve this directory and investigate before doing anything else.")
    print(args.name, receipt.recorded, "collected", receipt.requests_sha256)


if __name__ == "__main__":
    main()
