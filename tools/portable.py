"""Build one offline HTML file with the study, original tasks and bilingual exercises."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from veritas.cli import _new_output
from veritas.dashboard import Materials, render
from veritas.protocol import Study, suites
from .language_demo import showcase
from .package_release import reader_download
from .replay import PANELS, comparison
from .reproduce_study import reproduce
from .reproduce_tables import reproduce as reproduce_tables
from .reproduce_territories import reproduce as reproduce_territories
from .reproduce_wording import reproduce as reproduce_wording
from .welcome import render as welcome_page

ROOT = Path(__file__).resolve().parents[1]


def build(folder: Path, *, include_files: bool = False, archive_only: bool = False) -> None:
    """Keep each experiment's runs, references and denominators independent."""
    with _new_output(folder) as output, TemporaryDirectory() as temporary:
        work = Path(temporary)
        study, languages, public = work / "study", work / "languages", work / "public"
        replicate = include_files and not archive_only
        reproduce(study, rerun=not archive_only)
        showcase(languages)
        public.mkdir()
        Study.create(suites("all")).packet.write(public)

        tasks = work / "reader-tasks"
        tasks.mkdir()
        wordings = work / "wordings"
        follow_up = reproduce_wording(wordings, primary=study, rerun=replicate)
        tables = work / "tables"
        reproduce_tables(tables, rerun=replicate)
        territories = work / "territories"
        reproduce_territories(territories, rerun=replicate)
        pilot = territories / "draw/Territories-80.zip"
        materials = Materials(
            depots=reader_download(study / "draw/packet", tasks / "Depots-864.zip", 864),
            public=reader_download(public, tasks / "Public-500.zip", 500),
            wordings=reader_download(wordings / "draw/packet", tasks / "Wordings-5184.zip", 5184),
            tables=(tables / "Tables-576.zip").read_bytes(),
            territories=pilot.read_bytes(),
            license_text=(ROOT / "LICENSE").read_text(encoding="utf-8"),
        )
        reports = [
            follow_up,
            *(comparison(name) for name in PANELS),
            *(json.loads((languages / name / "report.json").read_bytes()) for name in ("example", "revisions")),
        ]
        (output / "Veritas.html").write_bytes(render(*reports, materials=materials).encode("utf-8"))
        if include_files:
            shutil.copyfile(tables / "Tables-576.zip", tasks / "Tables-576.zip")
            shutil.copyfile(pilot, tasks / "Territories-80.zip")
            shutil.copytree(tasks, output / "reader-tasks")
            shutil.copyfile(territories / "review.html", output / "TERRITORIES.html")
            shutil.copyfile(tables / "review.html", output / "TABLES.html")
            shutil.copyfile(study / "STUDY.html", output / "STUDY.html")
            shutil.copyfile(languages / "CS-EN.html", output / "CS-EN.html")
            shutil.copyfile(ROOT / "START.html", output / "START.html")
            (output / "index.html").write_bytes(welcome_page(follow_up))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="new folder for Veritas.html")
    parser.add_argument("--include-files", action="store_true", help="add index.html, reports and separate task ZIPs")
    parser.add_argument("--archive-only", action="store_true", help="recheck archived replies without inference")
    args = parser.parse_args()
    try:
        build(args.out, include_files=args.include_files, archive_only=args.archive_only)
    except (OSError, ValueError, csv.Error, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(args.out / "Veritas.html")


if __name__ == "__main__":
    main()
