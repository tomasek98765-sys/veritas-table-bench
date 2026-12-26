"""Bind a CSV, two ordered assignments and the paired references to one portable project."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas import STUDY_VERSION, reader
from veritas.batches import is_link
from veritas.cli import _new_output
from veritas.datasets import generated_suite, write_generated
from veritas.ingest import CsvFormat, import_documents
from veritas.protocol import MAX_BYTES, Study, digest, encoded, object_from, read_file, suites
from veritas.study import example_system
from . import assigned_example, assigned_reader, fresh_study, value_cases, value_probe_demo

SAMPLE = """id,label,value,unit
K-17,Olše,12.4,kg
K-22,Bříza,12.5,kg
K-36,Dub,12.5,kg
K-45,Lípa,23.0,kg
""".encode("utf-8")
METHODS = ("id", "both")
POSITIONS = ("reader-1", "reader-2")
LOCK = "project.json"
MAX_TABLE = 1024 * 1024


def names(folder):
    if is_link(folder) or not folder.is_dir():
        raise ValueError(f"{folder} must be a regular directory")
    return {entry.name for entry in folder.iterdir()}


def separate(destination, sources):
    target = destination.resolve()
    for path in sources:
        if path is None:
            continue
        parent = path.resolve()
        if target.is_relative_to(parent) or parent.is_relative_to(target):
            raise ValueError("use a new output separate from all inputs")


def check_tree(reference, saved):
    """Compare exact bytes and directory inventory. Walk only the trusted layout."""
    expected = names(reference)
    if expected != names(saved):
        raise ValueError(f"unexpected or missing files in {saved.name}")
    for name in sorted(expected):
        src, dest = reference / name, saved / name
        if src.is_dir():
            check_tree(src, dest)
        elif read_file(src) != read_file(dest):
            raise ValueError(f"saved file does not match the reconstruction ({name})")


def _suite(folder, table):
    source = folder / "source.csv"
    source.write_bytes(table)
    docs = import_documents([source], sheet=None, csv_format=CsvFormat())
    rows = docs["custom"]
    # Each prompt repeats the whole table, even before JSON escaping of the message.
    if len(encoded(rows)) * 6 * len(rows) > MAX_BYTES:
        raise ValueError("the table alone would exceed the packet size limit, use a smaller table")
    suite = folder / "suite"
    suite.mkdir()
    write_generated(generated_suite(suite, docs, "paired"))
    return suite


@contextmanager
def development(practice, additional):
    """Rebuild the public exercises next to the registered historical screens."""
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        value_cases.build(value_probe_demo.TABLE, root / "values")
        checks = [root / "values"]
        if not practice:
            checks.append(_suite(root, SAMPLE))
        yield (*checks, *additional)


def review(table, out, lang):
    """Create one review sheet for an independent reading, with no supplied answers."""
    from . import key_review, key_sheet

    if lang not in ("cs", "en"):
        raise ValueError("choose cs or en")
    separate(out, [table])
    with _new_output(out) as stage:
        suite = _suite(stage, read_file(table, MAX_TABLE))
        packet = Study.create(suites(str(suite))).packet
        page = key_sheet.render(key_review.questions(packet), lang)
        (stage / "Review.html").write_bytes(page)
    return packet.sha256


def receipt(table, registration, practice, additional):
    return dict(schema="veritas-lab-project-v1", study_version=STUDY_VERSION,
                mode="practice" if practice else "planned",
                source_sha256=digest(table), registration_sha256=registration,
                extra_suites=len(additional), demonstration_sha256=digest(SAMPLE),
                values_exercise_sha256=digest(value_probe_demo.TABLE))


@dataclass(frozen=True)
class Project:
    folder: Path
    sha256: str
    registration: str
    practice: bool
    additional: tuple

    @property
    def suite(self):
        return self.folder / "suite"

    @property
    def plan(self):
        return self.folder / "registration"

    @property
    def results(self):
        return self.folder / "result"

    def verify(self, *, submissions=(), out=None):
        with development(self.practice, self.additional) as extra:
            return fresh_study.verify(self.suite, self.plan, self.registration, extra=extra,
                                      submissions=submissions, out=out, html=out is not None,
                                      compare_checks=out is not None)

    def inputs(self, registration):
        if not self.practice:
            raise ValueError("external readers collect separately, use score with two submissions")
        for method, name in zip(METHODS, POSITIONS, strict=True):
            assignment, work = self.plan / name, self.folder / name
            if is_link(work) or is_link(work / "collection"):
                raise ValueError("expected private practice folders")
            system = assigned_example.settings(method, work)
            options = dict(system=system, expected_sha256=registration["assignment_sha256"][name])
            yield assignment, work, options, method


def _initialize(stage, record):
    # Publish both empty, bound sessions before the first call. Missing logs must
    # never silently cause an earlier reader to start again.
    for method, name in zip(METHODS, POSITIONS, strict=True):
        assignment = stage / "registration" / name
        packet, work, options = assigned_reader._bind(
            assignment, stage / name, assigned_example.settings(method),
            record["assignment_sha256"][name], resume=False)
        session = reader._Session(packet, work, resume=False, **options)
        if session.progress(publish=False).recorded:
            raise ValueError("expected a fresh practice session")


def create(out, *, practice=False, table=None, systems=(), additional=(), key_review=None):
    if practice:
        if systems or key_review is not None:
            raise ValueError("practice uses only the two supplied rules")
        systems = [example_system(method) for method in METHODS]
    elif table is None or len(systems) != 2:
        raise ValueError("a plan needs a CSV and exactly two systems in order")
    separate(out, [table, key_review, *additional])
    data = SAMPLE if table is None else read_file(table, MAX_TABLE)
    with _new_output(out) as stage, development(practice, additional) as extra:
        suite = _suite(stage, data)
        pin, record = fresh_study.register(suite, list(systems), stage / "registration",
                                           extra=extra, key_review=key_review, require_full_pairing=True)
        if practice:
            _initialize(stage, record)
        raw = encoded(receipt(data, pin, practice, additional)) + b"\n"
        (stage / LOCK).write_bytes(raw)
    return Project(out, digest(raw), pin, practice, tuple(additional)), record


def load(folder, expected, *, additional=()):
    assigned_reader._digest(expected, "project")
    files = names(folder)
    raw = read_file(folder / LOCK, 16384)
    if digest(raw) != expected:
        raise ValueError("project differs from the saved SHA-256")
    saved = object_from(raw.decode(), LOCK)
    practice = saved.get("mode") == "practice"
    required = {LOCK, "source.csv", "suite", "registration"}
    if practice:
        required.update(POSITIONS)
    if files != required and not (practice and files == required | {"result"}):
        raise ValueError("missing or unexpected project files")
    if practice and "result" in files:
        names(folder / "result")
    table = read_file(folder / "source.csv", MAX_TABLE)
    pin = saved.get("registration_sha256")
    assigned_reader._digest(pin, "registration")
    if raw != encoded(receipt(table, pin, practice, additional)) + b"\n":
        raise ValueError("different source CSV, development scope or project settings")
    project = Project(folder, expected, pin, practice, tuple(additional))
    with TemporaryDirectory() as tmp:
        check_tree(_suite(Path(tmp), table), project.suite)
    return project
