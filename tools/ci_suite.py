"""Run ordinary unittest discovery in bounded, module-preserving process groups.

The controller compares the full test IDs from every worker against its own
discovery. Timing estimates affect scheduling only. New modules always run.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

# Approximate seconds from a complete Linux run on the 1.4 registration commit.
# Keep whole modules together so module and class fixtures run exactly once.
WEIGHTS = {
    "test_fresh_study": 85, "test_recheck": 53, "test_lab": 32, "test_filtered_tables": 19,
    "test_portable": 19, "test_batch_responses": 15, "test_compare_checks": 13,
    "test_value_workflow": 13, "test_review_run": 12, "test_evidence_checks": 12,
    "test_registered_languages": 11, "test_key_review": 11, "test_value_probes": 10,
    "test_values_96": 10, "test_research": 8, "test_value_inspection": 7, "test_replay_case": 7,
}


def flatten(suite):
    if isinstance(suite, unittest.TestSuite):
        for item in suite:
            yield from flatten(item)
    else:
        yield suite


def split(tests, workers):
    if not tests or not 1 <= workers <= 4:
        raise ValueError("empty discovery or invalid worker count")
    ids = [t.id() for t in tests]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate test IDs during discovery")
    modules = {}
    for case in tests:
        key = type(case).__module__
        modules.setdefault(key, []).append(case)
    count = min(workers, len(modules))
    seconds = [0] * count
    assignments = {}

    def weight(name):
        return WEIGHTS.get(name.split(".")[-1], 1)

    for name in sorted(modules, key=lambda x: (-weight(x), x)):
        slot = min(range(count), key=lambda n: (seconds[n], n))
        assignments[name] = slot
        seconds[slot] += weight(name)
    return [[case for case in tests if assignments[type(case).__module__] == n] for n in range(count)]


def identity(batches):
    ids = [[case.id() for case in group] for group in batches]
    return sha256(json.dumps(ids, separators=(",", ":")).encode()).hexdigest()


def needs_inference(case):
    """Mark a test method or class requiring fresh model runs or trained-model fixtures."""
    case.needs_inference = True
    return case


def selection(tests, archive_only):
    selected, deferred = [], []
    for case in tests:
        method = getattr(case, case._testMethodName)
        dependent = getattr(type(case), "needs_inference", False) or getattr(method, "needs_inference", False)
        (deferred if archive_only and dependent else selected).append(case)
    return selected, deferred


def run_tests(selected, archive_only):
    with ExitStack() as stack:
        if archive_only:
            for cls in {type(t) for t in selected if hasattr(type(t), "archive_only")}:
                stack.enter_context(patch.object(cls, "archive_only", True))
            # Catch any regression which tries to enter the legacy classifier path.
            for target in ("tools.study_run.run", "tools.learned_reader.predict"):
                stack.enter_context(patch(target, side_effect=AssertionError("unexpected inference")))
        return unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(selected))


def run_worker(n, workers, fingerprint, archive_only=False):
    args = [sys.executable, "-B", "-m", "tools.ci_suite", "--workers", str(workers),
            "--worker", str(n), "--expect", fingerprint]
    if archive_only:
        args.append("--archive-only")
    return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--workers", type=int, choices=range(1, 5), default=2)
    cli.add_argument("--archive-only", action="store_true",
                     help="local preview checks with recorded replies, list deferred model tests")
    cli.add_argument("--worker", type=int, help=argparse.SUPPRESS)
    cli.add_argument("--expect", help=argparse.SUPPRESS)
    args = cli.parse_args(argv)
    loader = unittest.TestLoader()
    tests = list(flatten(loader.discover(".")))
    if loader.errors:
        print("\n".join(loader.errors), file=sys.stderr)
        return 1
    tests, deferred = selection(tests, args.archive_only)
    groups = split(tests, args.workers)
    key = identity(groups)
    if args.worker is not None:
        if not 0 <= args.worker < len(groups) or args.expect != key:
            cli.error("test discovery changed between processes")
        selected = groups[args.worker]
        result = run_tests(selected, args.archive_only)
        if result.testsRun != len(selected):
            print(f"Expected {len(selected)} tests but ran {result.testsRun}", file=sys.stderr)
            return 1
        return int(not result.wasSuccessful())

    if args.archive_only:
        print(f"Archive-only preview. Deferred {len(deferred)} model-dependent tests.")
        for case in deferred:
            print("Deferred", case.id())
    print(f"Discovered {len(tests)} tests in {len(groups)} groups. Assignment SHA-256 {key}", flush=True)
    failed = False
    with ThreadPoolExecutor(max_workers=len(groups)) as pool:
        running = [pool.submit(run_worker, n, args.workers, key, args.archive_only) for n in range(len(groups))]
        for n, job in enumerate(running):
            child = job.result()
            print(f"Group {n+1}/{len(groups)} · {len(groups[n])} tests", flush=True)
            print(child.stdout.decode("utf-8", errors="replace"), end="", flush=True)
            failed |= child.returncode != 0
    if not failed:
        scope = "Archive-only groups" if args.archive_only else "All groups"
        print(f"{scope} passed. Ran {len(tests)} tests including skips.")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
