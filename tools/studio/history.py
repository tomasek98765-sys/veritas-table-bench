"""Recheck immutable 1.x packages and recover their public examples without executing them."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from tools import check_history
from veritas.studio import __version__, legacy, projects
from veritas.studio.contracts import check, digest, loads, unseal

VERSIONS = {k:v for k,v in check_history.CLASSIC.items() if k.startswith("1.")}


def verify(root):
    # Reuse the old manifest and report validators, passing an explicit inventory.
    result = check_history.check(root, list(VERSIONS), include_classic=True)
    examples = []
    for version in list(VERSIONS)[1:]:
        folder = root/("v"+version)
        manifest = (folder/"SHA256SUMS").read_bytes()
        check(sha256(manifest).hexdigest()==VERSIONS[version], "release changed")
        files = {f:s for s,f in (line.split() for line in manifest.decode("ascii").splitlines())}
        name = f"Veritas-{version}.zip"
        with (folder/name).open("rb") as stream:
            check(sha256(stream.read()).hexdigest()==files[name], "archive changed")
            with ZipFile(stream) as archive:
                raw = archive.read(f"Veritas-{version}/languages/example/workspace.json")
        recovered = legacy.recover(raw)
        receipt = unseal(loads(recovered["recovery.json"]), legacy.RECEIPT)
        check(receipt["original_sha256"]==sha256(raw).hexdigest() and recovered["original.json"]==raw,
              "changed rollback bytes")
        check(receipt["questions"]==168 and receipt["passed"]==[84,168], "legacy results changed")
        new = unseal(loads(recovered["studio.json"]))
        case, scores = projects.restore(new)
        check(digest(new)==receipt["draft_sha256"] and not scores, "unexpected new verdicts")
        old = json.loads(raw)["project"]["rows"]
        check(case["rows"]==[dict(r,group=None) for r in old], "changed source")
        examples.append(dict(version=version,receipt=receipt))
    return dict(schema="veritas-studio-history-v1", studio=__version__, archives=result,
                examples=examples, predictions=sum(r["predictions"] for r in result["releases"]),
                distinct_workspaces=len({a["receipt"]["original_sha256"] for a in examples}))


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("downloads", type=Path, help="directory with the ten stable 1.x version folders")
    args = parser.parse_args()
    print(json.dumps(verify(args.downloads), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
