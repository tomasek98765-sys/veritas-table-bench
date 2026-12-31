"""Verify the earlier stable downloads and rescore embedded dashboard predictions with today's code.

This regression check uses the public HTML as data. It never imports or runs
programs from the download, opens a web page, or contacts a model.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile
import zlib

from veritas import __version__
from veritas.archive import restore
from veritas.data import _no_duplicates, _not_finite
from veritas.protocol import digest, encoded
from . import holdout, prices, reproduce_study, verify_release
from .audit_citations import require

# SHA-256 of each version's external SHA256SUMS, in the downloads branch.
MANIFESTS = {
    "0.3.0": "b7c74102f57877e11ae457943566fcfc97c73fcf1c26cceab98c4dfe6b31668c",
    "0.4.0": "15012d40e5004ea621f5ba76e5154274522266a1661db58672a820328373f316",
    "0.5.0": "572227cefbbdfc1f925b28a62dba9a42555134458feb956d77ca427c4d501328",
    "0.6.0": "0f14b215aa4a76149425a335d231f230401b86589c8b9f3890d02433f1392d43",
    "0.7.0": "7469f15589bc5928f556db18e497840fb6ee0cd52f63c3b809de5caf592c02f1",
    "0.8.0": "44984176ab6902f92a6b685a345b418b7321d10505a70074e97cd2232c7e173a",
    "0.9.0": "62ef35c8aa7c266f330863df3f1795972e9bacb519311ed3b852d9a43a008fc8",
    "1.0.0": "009092e454a1d410e1fedca2fa8dac10a8243776fcc6565a35513078a3a2b73c",
    "1.1.0": "80cc133c4160bfdedafe8709789e5c8b0bdf122e1e3768896d0d4784205b7202",
    "1.2.0": "df4b00da0e11b7d345cedaa0536f1b1ae4857f89ff6be2e148c44a409c33e0bd",
    "1.3.0": "01fe15ac597d6bcb6141b6b0afa41e4cfe5d7d8ed525bf99e37c622d2166ccbf",
    "1.4.0": "7910eafb105dec7226aa13616bed2da9b782d07e659a0dc351f3350cd53a065a",
    "1.5.0": "3b1ea76c5e6e1894b514edad3ae844f266246aaea1ae1439904f05d9e2cd5db5",
    "1.6.0": "5f335c5f6cce1ad2290d149861e4a81a44a554882fb13344c7a54cf3e4335585",
    "1.7.0": "2d60b1ac0b48b97229ebfd2072b1b8d9029ecf1db78ad3550f43cbc55b73fd26",
    "1.8.0": "c59aae68aa0ea90877b0e413e983d84c0efd690eeb7e9e2fe794c35e891f6d33",
}
CLASSIC = MANIFESTS | {"1.9.0": "b47e2af3d8cf0a43865fd8dbcff293efba42f8a99757e26928addf2db898da6d"}
MARKER = b'<script type="application/json" id="data">'
COUNTS = ((864, 2), (120, 3), (20, 3), (320, 3), (40, 3), (60, 2), (60, 2))


def reports(page, version):
    require(page.count(MARKER) == 1, "expected one data block")
    raw, sep, _ = page.split(MARKER)[1].partition(b"</script>")
    require(sep, "incomplete data block")
    entries = json.loads(raw.decode("utf-8"), object_pairs_hook=_no_duplicates, parse_constant=_not_finite)
    require(type(entries) is list and len(entries) == len(COUNTS), "wrong report inventory")
    for item, (questions, runs) in zip(entries, COUNTS, strict=True):
        require(type(item) is dict and item.get("version") == version
                and len(item.get("cases", [])) == questions and len(item.get("runs", [])) == runs,
                "different dashboard version or report counts")
    return entries


def rescore(item, suite, work):
    """Match the entire fresh report apart from version and display-only annotations."""
    path = work / "report.json"
    path.write_bytes(encoded(item))
    current, _ = restore(path, work, source="csv", original=suite, counts_only=True)
    require(len(current["runs"]) == len(item["runs"]), "different run inventory")
    for fresh, old in zip(current["runs"], item["runs"], strict=True):
        require(encoded(fresh) == encoded({k: v for k, v in old.items() if k != "name_en"}),
                "different predictions, verdicts or totals")
    for key in current.keys() - {"version", "runs"}:
        require(key in item and encoded(item[key]) == encoded(current[key]), "different report field " + key)
    return sum(len(r["items"]) for r in current["runs"])


def check(root, versions=None, *, include_classic=False):
    inventory = CLASSIC if include_classic else MANIFESTS
    selected = list(inventory) if versions is None else list(versions)
    require(selected and len(set(selected)) == len(selected) and all(v in inventory for v in selected),
            "select each supported release at most once")
    results = []
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        seed = (reproduce_study.ARCHIVE / "SEED.txt").read_text(encoding="ascii").strip()
        meta = holdout.generate(work / "draw", seed)
        require(meta == json.loads((reproduce_study.ARCHIVE / "draw.json").read_bytes()),
                "original depot questions differ")
        orders = str(prices.order_suite(work / "orders").root)
        originals = (str(work / "draw/suite"), "benchmark", "challenge", "stress", "reference", orders, orders)
        for version in selected:
            folder = root / ("v" + version)
            pin = inventory[version]
            receipt = verify_release.verify(folder, expected=pin)
            require(receipt["version"] == version, "different download version")
            # Recheck the page bytes used below, even if a download was replaced after validation.
            manifest = verify_release.read(folder / "SHA256SUMS", 4096)
            require(digest(manifest) == pin, "changed manifest")
            listed = {n: h for h, n in (line.split() for line in manifest.decode("ascii").splitlines())}
            name = "Veritas-" + version + ".html"
            page = verify_release.read(folder / name)
            require(digest(page) == listed[name], "changed dashboard")
            entries = reports(page, version)
            total = sum(rescore(item, suite, work)
                        for item, suite in zip(entries, originals, strict=True))
            require(total == sum(q * n for q, n in COUNTS), "different prediction count")
            results.append(dict(receipt, reports=len(entries), runs=sum(n for _, n in COUNTS),
                                predictions=total, dashboard_sha256=listed[name]))
    return dict(schema="veritas-history-check-v1", checked_by=__version__, releases=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("root", type=Path,
                        help=f"directory containing v0.3.0 through v{next(reversed(MANIFESTS))} from downloads")
    parser.add_argument("--version", action="append", choices=tuple(MANIFESTS),
                        help=f"select one release, repeat for more. Default checks all {len(MANIFESTS)}")
    args = parser.parse_args()
    try:
        record = check(args.root, args.version)
    except (OSError, ValueError, TypeError, KeyError, BadZipFile, csv.Error, RuntimeError,
            zlib.error, EOFError) as exc:
        parser.error(str(exc))
    print(json.dumps(record, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
