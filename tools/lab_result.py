"""Produce a complete private audit and reproduce it using the original submission bytes."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from veritas.cli import _new_output
from veritas.protocol import Study, digest, encoded, object_from, read_file, suites
from veritas.submission import Submission

from . import assigned_example, assigned_reader, compare_pairs, lab_project, language_pairs, pair_page

LOCK = "result.json"


def _copy(packet, original, destination):
    # The strict loader checks the entire directory, canonical manifest and every response.
    # Serialize the validated snapshot so the scorer never follows external paths again.
    run = Submission.load(packet, original)
    destination.mkdir()
    run.write(destination)
    return run


def _handoff(project, copies, dest, pins):
    """Check optional operator digests on the same snapshots we will grade."""
    from . import return_check

    if not pins:
        return
    if project.practice or len(pins) != 2:
        raise ValueError("use two return digests in assignment order for a planned comparison")
    lab_project.names(project.plan)
    raw = read_file(project.plan / "registration.json", 1024 * 1024)
    if digest(raw) != project.registration:
        raise ValueError("different registration digest")
    declared = object_from(raw.decode(), "registration")["assignment_sha256"]
    target = dest / "handoff"
    target.mkdir()
    for name, copy, pin in zip(lab_project.POSITIONS, copies, pins, strict=True):
        assigned_reader._digest(pin, "return")
        _, data = return_check.inspect(project.plan / name, declared[name], copy, expected=pin)
        (target / (name + ".json")).write_bytes(encoded(data) + b"\n")


def _write(project, runs, dest, pins=()):
    from .lab_page import render

    study = Study.create(suites(str(project.suite)))
    (dest / "returns").mkdir()
    copies = [dest / "returns" / name for name in lab_project.POSITIONS]
    readers = [_copy(study.packet, source, copy) for source, copy in zip(runs, copies, strict=True)]
    _handoff(project, copies, dest, pins)
    report = project.verify(submissions=copies, out=dest / "audit")
    mapping = language_pairs.align(study, complete=True)
    paired = compare_pairs.summarize(study, readers, mapping)
    if paired["transitions"] != report["language_pairs"]["changes"][0]["transitions"]:
        raise ValueError("the transition matrix differs from the declared pairing")
    for item, run in zip(paired["readers"], report["runs"], strict=True):
        if item["strict"] != run["counts"]["passed"]:
            raise ValueError("the paired and registered scores differ")
    (dest / "paired.json").write_bytes(encoded(paired) + b"\n")
    for lang, suffix in (("en", ""), ("cs", ".cs")):
        (dest / f"Pairs{suffix}.html").write_bytes(pair_page.render(paired, lang))
        page = render(report, paired, project.sha256, project.practice, lang)
        (dest / f"index{suffix}.html").write_bytes(page)
    files = {path.relative_to(dest).as_posix(): digest(read_file(path))
             for path in sorted(dest.rglob("*")) if path.is_file()}
    receipt = dict(schema="veritas-lab-result-v1", project_sha256=project.sha256,
                   registration_sha256=project.registration, requests_sha256=study.packet.sha256,
                   practice=project.practice, files=files, changes=paired["changes"],
                   run_sha256=[item["run_sha256"] for item in paired["readers"]])
    raw = encoded(receipt) + b"\n"
    (dest / LOCK).write_bytes(raw)
    return digest(raw), report


def score(project, runs, out, *, returns=()):
    if len(runs) != 2:
        raise ValueError("supply exactly two submission folders in registration order")
    if project.practice:
        if out != project.results or list(runs) != _practice_paths(project):
            raise ValueError("practice accepts only its own finished runs")
    else:
        for folder in runs:
            lab_project.separate(folder, [project.folder, *project.additional])
        lab_project.separate(out, [project.folder])
    lab_project.separate(runs[0], [runs[1]])
    lab_project.separate(out, [*project.additional, *runs])
    with _new_output(out) as stage:
        return _write(project, runs, stage, returns)


def _practice_paths(project):
    return [project.folder / name / "collection/submission" for name in lab_project.POSITIONS]


def verify(project, result, expected, *, returns=()):
    assigned_reader._digest(expected, "result")
    if project.practice:
        if result != project.results:
            raise ValueError("use the original practice result inside the project")
    else:
        lab_project.separate(result, [project.folder, *project.additional])
    lab_project.names(result)
    raw = read_file(result / LOCK, 65536)
    if digest(raw) != expected or object_from(raw.decode(), LOCK).get("project_sha256") != project.sha256:
        raise ValueError("different result SHA-256 or project")
    files = object_from(raw.decode(), LOCK).get("files")
    if type(files) is not dict:
        raise ValueError("invalid result file list")
    pins = tuple(files["handoff/" + name + ".json"] for name in lab_project.POSITIONS
                 if "handoff/" + name + ".json" in files)
    if returns and tuple(returns) != pins:
        raise ValueError("operator digests do not match the recorded handoff")
    if lab_project.names(result / "returns") != set(lab_project.POSITIONS):
        raise ValueError("expected the original two submissions")
    runs = [result / "returns" / name for name in lab_project.POSITIONS]
    if project.practice:
        # Never accept replacement practice submissions. Bind the report to both private attempt logs.
        lab_project.names(project.plan)
        receipt = read_file(project.plan / "registration.json", 1024 * 1024)
        if digest(receipt) != project.registration:
            raise ValueError("the registration digest changed")
        sessions = inspect(project, object_from(receipt.decode(), "registration"))
        if any(s.submission is None for s in sessions):
            raise ValueError("incomplete practice sessions")
        for log, copy in zip(_practice_paths(project), runs, strict=True):
            lab_project.check_tree(log, copy)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        pin, report = _write(project, runs, folder, pins)
        if pin != expected:
            raise ValueError("the reconstructed result digest differs from the original")
        lab_project.check_tree(folder, result)
    return report


def inspect(project, registration):
    """Check both sessions before continuing either one."""
    return [assigned_reader.inspect(a, work, **options)
            for a, work, options, _ in project.inputs(registration)]


def collect(project, registration, limit=None):
    if limit is not None and (type(limit) is not int or limit <= 0):
        raise ValueError("use a positive limit per rule")
    sessions = inspect(project, registration)
    if project.results.exists() or project.results.is_symlink():
        raise ValueError("result already exists, use verify and the saved result SHA-256")
    for session in sessions:
        if session.pending:
            raise ValueError(f"{session.pending} has an unresolved first attempt. No further calls made.")
    current = []
    for a, work, options, method in project.inputs(registration):
        def respond(message, rule=method):
            return assigned_example.respond(message, method=rule)

        current.append(assigned_reader.run(a, work, respond, **options, resume=True, limit=limit))
    if any(s.submission is None for s in current):
        return current, None
    return current, score(project, _practice_paths(project), project.results)
