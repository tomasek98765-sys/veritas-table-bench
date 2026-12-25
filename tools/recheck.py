"""Rebuild the research evidence and demos offline from a trusted source tree."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

from veritas.protocol import digest, encoded, read_file
from . import collection, collection_verify, research
from .audit_citations import require


def inventory(root, pin):
    """Check all listed paths before opening the separately delivered reports."""
    count = collection_verify.verify(root, pin)
    raw = read_file(root / "SHA256SUMS")
    checks = {name: sha for sha, name in (line.split("  ", 1) for line in raw.decode().splitlines())}
    require(len(checks) == count, "unexpected manifest inventory")
    return checks, digest(raw)


def compare(files, checks):
    """Also detect a consistently edited or omitted report in a rehashed download."""
    expected = {name for name in checks if name.startswith("evidence/")}
    generated = {name for name in files if name.startswith("evidence/")}
    require(expected == generated, "evidence inventory differs from the reconstruction")
    for name, data in files.items():
        require(checks.get(name) == digest(data), f"reconstruction differs for {name}")


def counts(files):
    result = {}
    for folder in ("signal48", "districts"):
        rows = files[f"evidence/{folder}/cases.jsonl"].splitlines()
        stored = json.loads(files[f"evidence/{folder}/recount.json"])
        require(len(rows) == sum(stored[reader]["counts"]["total"] for reader in ("window", "gru")),
                f"inconsistent verdict count for {folder}")
        result[folder] = len(rows)
    probes = files["evidence/omission/cases.jsonl"].splitlines()
    result["omission"] = sum(len(probe["passed"]) for line in probes
                             for probe in json.loads(line)["probes"].values())
    require(result["omission"] == 684, "unexpected number of verified omission replies")
    controls = {}
    for folder in ("filters", "order", "beroun", "placement", "names"):
        rule_track = "rule" if folder in ("beroun", "placement") else "rules"
        for track, target in (("models", result), (rule_track, controls)):
            prefix = f"evidence/{folder}/{track}/"
            require(all(prefix + name in files for name in ("cases.jsonl", "study.json")),
                    f"incomplete evidence for {folder}/{track}")
            cases = files[prefix + "cases.jsonl"].splitlines()
            stored = json.loads(files[prefix + "study.json"])
            require(len(cases) == sum(r["counts"]["total"] for r in stored["runs"]),
                    f"inconsistent verdict count for {folder}/{track}")
            target[folder] = len(cases)
    require(result == {"signal48": 96, "districts": 1152, "omission": 684, "filters": 1512, "order": 3024,
                       "beroun": 1152, "placement": 1536, "names": 480},
            "unexpected number of verified replies")
    require(controls == {"filters": 1512, "order": 1512, "beroun": 576, "placement": 768, "names": 480},
            "unexpected number of rule checks")
    return result, controls


def recheck(*, extracted=False, pin=None, inference=False):
    require(extracted or pin is None, "--manifest-sha256 requires --collection")
    root = research.ROOT
    manifest = None
    if extracted:
        require(root.name == "developer", "run --collection inside the extracted developer directory")
        checks, manifest = inventory(root.parent, pin)
    demos = [f"docs/demo/{name}.html" for name in research.DEMOS]
    source = {path: read_file(root / path) for path in demos}
    with TemporaryDirectory() as work:
        files, _ = research.reproduce(Path(work), source, inference=inference)
    if extracted:
        compare(files, checks)
    verdicts, controls = counts(files)
    pairs = json.loads(files["evidence/agreement/reports.json"])
    require(set(pairs) == set(research.agreement_checks.TASKS), "incomplete agreement audit")
    return {"schema": "veritas-recheck-v1", "collection_manifest_sha256": manifest,
            "verified_replies": verdicts, "regenerated_replies": sum(verdicts.values()) if inference else 0,
            "verified_rule_checks": controls,
            "agreement_tasks": sorted(pairs), "source_demos_checked": len(demos),
            "reconstructed_files": len(files), "reconstruction_sha256": digest(collection.manifest(files))}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--collection", action="store_true", dest="extracted",
                        help="also verify the parent download and compare all rebuilt outputs")
    parser.add_argument("--manifest-sha256", dest="pin", help="separately saved SHA-256 of SHA256SUMS")
    parser.add_argument("--inference", action="store_true", help="also replay both local models with NumPy 2.3.5")
    parser.add_argument("--report", type=Path, help="write a receipt to a new JSON file in an existing folder")
    args = vars(parser.parse_args(argv))
    destination = args.pop("report")
    try:
        if destination and (destination.is_symlink() or destination.exists() or not destination.parent.is_dir()):
            raise ValueError("use a new report path inside an existing folder")
        result = recheck(**args)
        if destination:
            with destination.open("xb") as output:
                output.write(encoded(result) + b"\n")
    except (OSError, ValueError, RuntimeError, BadZipFile, subprocess.CalledProcessError) as error:
        print(f"Verification failed / Kontrola selhala. {error}", file=sys.stderr)
        return 1
    print("Verified model replies / Ověřené odpovědi modelů", sum(result["verified_replies"].values()))
    print("Rule checks / Kontroly pravidly", sum(result["verified_rule_checks"].values()))
    print("Regenerated replies / Znovu vygenerované odpovědi", result["regenerated_replies"])
    print("Agreement studies / Studie shody", len(result["agreement_tasks"]))
    print("Reconstruction SHA-256", result["reconstruction_sha256"])
    print("PASS · Reproduction succeeded. Model errors are preserved.")
    print("OK · Výsledky se shodují. Chyby modelů zůstaly zachované.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
