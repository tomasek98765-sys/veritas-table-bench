"""Check Studio downloads from a trusted checkout. Never execute code from a download."""
from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile
import zlib

from tools.verify_release import check_wheel, contents, inventory, read, require
from veritas import __version__
from veritas.studio import catalog, webpage
from . import landing

FULL = f"Veritas-{__version__}"
SMALL = f"Veritas-Studio-{__version__}"
ZIP = FULL + ".zip"
QUICK = SMALL + ".zip"
HTML = SMALL + ".html"
WHEEL = landing.WHEEL
HANDOUT = f"tryout/{landing.PARTICIPANT}.zip"
PRODUCTS = {ZIP, QUICK, HTML, WHEEL}
PREVIOUS = "Veritas-1.9.0"
BASE_ZIP = "aa6f2de5f9a91bbd01c5f9b8ec19eb5fc37cb8cb4fa9203e6a2a0799a8318141"
BASE_FILES = "fea4a289fbfaf1b7444a5e6843ce052e5e1bc1894e82b3187553140cbc5610ae"
BASE_COMMIT = "2045293c04ba794d409afe77e428d8e40d8c65a8"
SOURCE_DIRS = {".github", "benchmark", "challenge", "docs", "examples", "experiments", "reference",
               "stress", "tests", "tools", "veritas"}
ROOT_FILES = {".gitattributes", ".gitignore", "CHANGELOG.md", "CONTRIBUTING.md", "DEVELOPMENT.md",
              "LICENSE", "MANIFEST.in", "NOTICE.md", "OPEN-ME.txt", "README.cs.md", "README.md",
              "SECURITY.md", "START.html", "Veritas-Languages.html", "pyproject.toml",
              "requirements-models.txt", "requirements-pdf.txt"}
LICENSES = ("LICENSE", "NOTICE.md", "docs/font-notice.txt", "tools/world/vendor/NOTICE.txt",
            "experiments/bench20/CREDIT.txt")
SCRIPTS = b"""[console_scripts]
veritas-evidence = veritas.evidence:main
veritas-languages = veritas.world.cli:main
veritas-overlap = veritas.review.packet_overlap:main
veritas-review = veritas.review.review_queue:main
veritas-studio = veritas.studio.cli:main
veritas-table-bench = veritas.cli:main
"""
COPIES = {
    "verify.py": "tools/collection_verify.py",
    "CREDIT.txt": "experiments/bench20/CREDIT.txt",
    "START-EN.txt": "tools/studio/START-EN.txt",
    "START-CS.txt": "tools/studio/START-CS.txt",
    "tryout/TASK.txt": "examples/studio/tryout/TASK.txt",
    "tryout/OBSERVER.html": "examples/studio/tryout/OBSERVER.html",
    "tryout/guide.md": "docs/studio-tryout.md",
}
MB = 1024 * 1024
COMMIT = r"[0-9a-f]{40}"
EPOCH = (1980, 1, 1, 0, 0, 0)


def sha(data):
    return sha256(data).hexdigest()


def local_copies(source):
    """The full kit also has a copy of the observer guide next to the files it links to."""
    require(set(COPIES.values()) <= source.keys(), "missing source material for the offline folder")
    files = {dest: source[key] for dest, key in COPIES.items()}
    article = files["tryout/guide.md"]
    for name in (b"TASK.txt", b"OBSERVER.html"):
        original = b"](../examples/studio/tryout/" + name + b")"
        require(article.count(original) == 1, "check participant guide links")
        article = article.replace(original, b"](" + name + b")")
    handout = f" · [Participant ZIP / ZIP pro dobrovolníka]({landing.PARTICIPANT}.zip)".encode()
    header = b"](OBSERVER.html)"
    files["tryout/guide.md"] = article.replace(header, header + handout, 1)
    return files


def portable(names):
    """Refuse ambiguous paths on the supported desktop filesystems."""
    seen, directories = set(), set()
    for name in names:
        parts = name.split("/")
        key = name.casefold()
        require(len(name) <= 165 and key not in seen and key not in directories, "repeated or clashing path")
        for i, part in enumerate(parts):
            require(re.fullmatch(r"[a-zA-Z0-9_.-]+", part) and not part.endswith(".")
                    and not re.fullmatch("con|prn|aux|nul|com[0-9]|lpt[0-9]", part.split(".", 1)[0].casefold()),
                    "unsupported path component")
            if i:
                directory = "/".join(parts[:i]).casefold()
                require(directory not in seen, "file used as a directory")
                directories.add(directory)
        seen.add(key)


def public_tree(source):
    portable(source)
    require(ROOT_FILES <= source.keys(), "missing source entry point")
    for path in source:
        pieces = path.split("/")
        require(path in ROOT_FILES or (len(pieces) > 1 and pieces[0] in SOURCE_DIRS),
                "unexpected source root")
        require(not any(p.casefold() in {"runs", "holdout", "private", "reserve", "secrets", "__pycache__"}
                        or p.startswith(".env") for p in pieces)
                and not path.endswith((".key", ".pem", ".bundle", ".pyc", ".gguf")), "private or generated file")
    require(source.get("veritas/studio/LICENSE.txt") == source["LICENSE"], "regression license differs")
    for key in ("veritas/__init__.py", "veritas/studio/__init__.py"):
        require(f'__version__ = "{__version__}"'.encode() in source.get(key, b"").splitlines(),
                "unexpected source version")


def archive(data, root, limit):
    """Allow only the deterministic regular-file ZIP profile produced by this builder."""
    with ZipFile(BytesIO(data)) as z:
        names = z.namelist()
        require(names and not z.comment and len(names) <= 4096, "unexpected ZIP inventory")
        portable(names)
        for info in z.infolist():
            require(info.create_system == 3 and info.external_attr >> 16 == 0o100644
                    and info.date_time == EPOCH and not info.comment and not info.extra
                    and info.flag_bits == 0 and info.compress_type == 8,
                    "unexpected ZIP entry metadata")
        require(min(i.header_offset for i in z.infolist()) == 0, "unexpected ZIP prefix")
        require(data[-22:-18] == b"PK\x05\x06" and data[-2:] == b"\x00\x00", "unexpected ZIP tail")
    return contents(data, root, limit=limit)


def check_inventory(files):
    actual = files.get("SHA256SUMS")
    require(actual == inventory({n: d for n, d in files.items() if n != "SHA256SUMS"}),
            "internal SHA256SUMS differs")
    return sha(actual)


def classic(files):
    require(len(files) == 1907 and check_inventory(files) == BASE_FILES, "classic 1.9.0 contents changed")
    require(files.get("BUILD.txt") == f"Veritas Table Bench 1.9.0\nGit commit {BASE_COMMIT}\n".encode(),
            "unrecognized classic source")


def baseline(path):
    data = read(path)
    require(sha(data) == BASE_ZIP, "expected the pinned Veritas-1.9.0.zip")
    files = archive(data, PREVIOUS + "/", 128 * MB)
    classic(files)
    return files


def wheel(payload, source):
    files = archive(payload, "", 24 * MB)
    check_wheel(payload, __version__, source)
    prefix = f"veritas_table_bench-{__version__}.dist-info/"
    metadata = {k.removeprefix(prefix): v for k, v in files.items() if k.startswith(prefix)}
    require(metadata.keys() == {"entry_points.txt", "METADATA", "WHEEL", "top_level.txt", "RECORD",
                                *("licenses/" + n for n in LICENSES)}, "unexpected wheel contents")
    require(metadata["entry_points.txt"] == SCRIPTS and metadata["top_level.txt"] == b"veritas\n",
            "unexpected console scripts or packages")
    require(b"Root-Is-Purelib: true" in metadata["WHEEL"].splitlines()
            and b"Tag: py3-none-any" in metadata["WHEEL"].splitlines(), "unexpected wheel tag")
    for name in LICENSES:
        require(metadata["licenses/" + name] == source.get(name), "license changed in wheel")
    headers = metadata["METADATA"].split(b"\n\n", 1)[0].splitlines()
    require(b"Name: veritas-table-bench" in headers and b"Requires-Python: >=3.10" in headers
            and b"License-Expression: MIT AND ISC AND Bitstream-Vera AND CC-BY-4.0" in headers
            and all(b'; extra == "' in line or b' and extra == "' in line for line in headers
                    if line.lower().startswith(b"requires-dist:")), "unexpected package metadata")
    return len(files)


def build_info(commit, source):
    require(re.fullmatch(COMMIT, commit), "expected a full source commit")
    return (f"Veritas Table Bench {__version__}\nGit commit {commit}\n"
            f"Source inventory SHA-256 {sha(inventory(source))}\n"
            f"Classic 1.9.0 source {BASE_COMMIT}\n"
            f"Development collection {catalog.COLLECTION}\n"
            f"Pilot {webpage.PILOT_SHA256}\n").encode()


def partition(files, prefix):
    return {k[len(prefix):]: v for k, v in files.items() if k.startswith(prefix)}


def verify_payload(data, *, commit=None, trusted_source=None):
    """Use only the executing checkout as code. A declared commit alone is not proof of origin."""
    require(data.keys() == PRODUCTS, "expected exactly four Studio downloads")
    require(data[HTML] == webpage.build(), "Studio page differs from this checkout")
    quick = archive(data[QUICK], SMALL + "/", 4 * MB)
    require(quick == {landing.APP: data[HTML]}, "different compact download")
    files = archive(data[ZIP], FULL + "/", 192 * MB)
    marker = check_inventory(files)
    source = partition(files, "developer/")
    public_tree(source)
    if trusted_source is not None:
        require(source == trusted_source, "developer tree differs from the clean snapshot")
    old = partition(files, "classic/")
    classic(old)
    labels = files.get("BUILD.txt", b"").splitlines()
    require(len(labels) == 6 and labels[1].startswith(b"Git commit "), "missing source declaration")
    declared = labels[1][11:].decode("ascii")
    require(commit is None or commit == declared, "different declared commit")
    top = {k: v for k, v in files.items() if not k.startswith(("developer/", "classic/"))}
    expected = {"BUILD.txt": build_info(declared, source), "SHA256SUMS": files["SHA256SUMS"],
                landing.APP: data[HTML], "install/" + WHEEL: data[WHEEL]}
    expected.update(local_copies(source))
    require(HANDOUT in files, "missing participant ZIP")
    inside = archive(files[HANDOUT], landing.PARTICIPANT + "/", 4 * MB)
    require(inside == {landing.APP: data[HTML], "TASK.txt": expected["tryout/TASK.txt"]},
            "participant ZIP must contain only the identical Studio and task card")
    expected[HANDOUT] = files[HANDOUT]
    require(source.get("experiments/bench20/CREDIT.txt") == catalog.credit().encode(),
            "check data attribution")
    for code, path in landing.PAGES.items():
        expected[path] = landing.page(code)
    require(top == expected, "different entry page, wheel, credits, instructions or extra files")
    count = wheel(data[WHEEL], source)
    return dict(schema="veritas-studio-downloads-v1", version=__version__, declared_commit=declared,
                checked_against_snapshot=trusted_source is not None, downloads_sha256=sha(inventory(data)),
                archive_manifest_sha256=marker, files=len(files), source_files=len(source),
                classic_files=len(old), wheel_files=count, sha256={k: sha(data[k]) for k in sorted(data)})


def verify(directory, *, expected=None, commit=None, trusted_source=None):
    require(not directory.is_symlink() and directory.is_dir(), "expected a regular download directory")
    require({p.name for p in directory.iterdir()} == PRODUCTS | {"SHA256SUMS"},
            "unexpected download directory inventory")
    listing = read(directory / "SHA256SUMS", 4096)
    require(expected is None or sha(listing) == expected, "different download manifest pin")
    limits = {ZIP: 64 * MB, QUICK: 4 * MB, HTML: 4 * MB, WHEEL: 8 * MB}
    data = {n: read(directory / n, limit) for n, limit in limits.items()}
    require(listing == inventory(data), "different download hashes or sizes")
    return dict(verify_payload(data, commit=commit, trusted_source=trusted_source),
                external_manifest_pin=expected is not None)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("downloads", type=Path)
    parser.add_argument("--commit", help="compare the declared source commit")
    parser.add_argument("--sha256", help="independently obtained digest of SHA256SUMS")
    args = parser.parse_args(argv)
    try:
        result = verify(args.downloads, expected=args.sha256, commit=args.commit)
    except (OSError, ValueError, BadZipFile, EOFError, RuntimeError, zlib.error) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
