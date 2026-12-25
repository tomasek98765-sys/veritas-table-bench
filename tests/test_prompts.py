"""Manual chat prompts agree with the exported packet and the portable dashboard."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.prices import FORMAT, PRICES, orders
from veritas.cli import main
from veritas.data import load_suite, read_jsonl, write_jsonl
from veritas.datasets import BUILTINS, create_suite, resolve_suite
from veritas.packets import Packet
from veritas.prompts import PromptOptions, instructions

NODE = os.environ.get("VERITAS_NODE") or shutil.which("node")
FENCE = "\x60" * 3


def contents(folder):
    return {f.name: f.read_bytes() for f in folder.iterdir()}


class PromptTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "česká zadání"
        self.suite = load_suite(resolve_suite("benchmark"))

    def call(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(map(str, args)))
        self.assertEqual(code, status, out.getvalue() + err.getvalue())
        if status == 2:
            self.assertTrue(err.getvalue().startswith("veritas:"))
        else:
            self.assertEqual(err.getvalue(), "")
        return out.getvalue() + err.getvalue()

    def export(self, *args):
        return self.call("export", "--out", self.path, "--prompts", "cs", *args)

    def test_one_complete_table_per_batch_without_key_or_selectors(self):
        self.assertIn("15 cs prompts", self.export())
        self.call("check", "--packet", self.path, "--prompts", "cs", "--batch-size", 8,
                  "--prompt-bytes", 24576)
        packet = Packet.load(self.path)
        self.assertEqual(packet.options, PromptOptions("cs"))
        expected = self.suite.inputs("text")
        found = []
        for name, group in packet.groups.items():
            raw = (self.path / "prompts" / Path(name).with_suffix(".txt")).read_bytes()
            self.assertTrue(raw.decode().startswith(instructions("cs", "text") + "\n"))
            self.assertLessEqual(len(raw), 24576)
            obj = json.loads(raw.split(b"\n")[-2])
            self.assertEqual(set(obj), {"document", "rows", "questions"})
            self.assertEqual(obj["rows"], self.suite.documents[obj["document"]])
            self.assertEqual(obj["questions"], list(group.values()))
            self.assertLessEqual(len(group), 8)
            for q in obj["questions"]:
                self.assertEqual(set(q), {"id", "doc", "lang", "question"})
                self.assertEqual(obj["document"], q["doc"])
                found.append(q)
        self.assertEqual(found, sorted(expected, key=lambda q: q["doc"]))

    def test_exact_utf8_limits_and_projection_for_enriched_input(self):
        q = dict(self.suite.questions[0], gold=self.suite.gold[0], pair="private")
        q["query"] = dict(q["query"], status="secret")
        questions = [q, dict(q, id="číslo 2")]
        tables = {q["doc"]: [dict(row, secret="private") for row in self.suite.documents[q["doc"]]]}

        def compose(opt, items):
            groups = opt.partition(items, tables, "structured")
            return [text for _, text in opt.prompts(groups, tables, "structured")]

        first, = compose(PromptOptions("en"), [q])
        two, = compose(PromptOptions("en"), questions)
        self.assertNotIn(b"secret", two)
        self.assertNotIn(b"private", two)
        self.assertEqual(json.loads(first.split(b"\n")[-2])["questions"], [self.suite.questions[0]])
        self.assertGreater(len(first), len(first.decode()))
        self.assertEqual(compose(PromptOptions("en", 3, len(two)), questions), [two])
        self.assertEqual(len(compose(PromptOptions("en", 3, len(two) - 1), questions)), 2)
        with self.assertRaisesRegex(ValueError, f"need {len(first)} bytes"):
            compose(PromptOptions("en", 3, len(first) - 1), [q])

    def test_invalid_export_does_not_publish(self):
        for args in (("--prompts", "cs", "--prompt-bytes", 10), ("--prompt-bytes", 99),
                     ("--prompts", "cs", "--source", "pdf"), ("--prompts", "en", "--batch-size", 0),
                     ("--prompts", "en", "--prompt-bytes", -1)):
            with self.subTest(args=args):
                self.call("export", "--out", self.path, *args, status=2)
                self.assertFalse(self.path.exists())
        for args in (("x",), ("cs", True), ("en", 2, 1.5)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                PromptOptions(*args)

    def test_explicit_settings_cannot_be_substituted(self):
        self.export("--batch-size", 4, "--prompt-bytes", 16384, "--track", "structured")
        self.call("check", "--packet", self.path, "--track", "structured", "--prompts", "cs",
                  "--prompt-bytes", 16384, "--batch-size", 4)
        for args in (("--prompts", "en"), ("--prompt-bytes", 16385), ("--batch-size", 5)):
            self.call("check", "--packet", self.path, "--track", "structured", *args, status=2)
            self.call("check", *args, status=2)
        regular = self.root / "regular"
        self.call("export", "--batch-size", 8, "--out", regular)
        self.call("check", "--packet", regular, "--prompts", "cs", status=2)

    def test_altered_text_metadata_or_inventory_is_rejected(self):
        self.export()
        prompt = self.path / "prompts/batch-00001.txt"
        metadata = self.path / "prompts.json"
        for path, broken in (
            (prompt, prompt.read_bytes() + b"extra"),
            (metadata, metadata.read_bytes().replace(b"v1", b"v2")),
            (metadata, metadata.read_bytes().replace(b'"cs"', b'"en"')),
            (metadata, metadata.read_bytes().replace(b"24576", b"true")),
            (metadata, metadata.read_bytes().replace(b"}", b',"gold":[]}')),
            (self.path / "TASK.txt", b"extra"),
        ):
            with self.subTest(path=path, broken=broken[:60]):
                clean = path.read_bytes()
                path.write_bytes(broken)
                with self.assertRaises(ValueError):
                    Packet.load(self.path)
                self.call("check", "--packet", self.path, status=2)
                path.write_bytes(clean)
        (self.path / "prompts/gold.txt").write_text("extra", encoding="utf-8")
        self.call("check", "--packet", self.path, status=2)

    def test_self_consistent_reorder_or_truncation_still_fails_check(self):
        self.export()
        original = Packet.load(self.path)
        first = "batch-00001.jsonl"
        batch = original.groups[first]
        original.groups[first] = dict(reversed(list(batch.items())))
        for change in ("reordered", "incomplete"):
            altered = self.root / change
            altered.mkdir()
            original.write(altered)
            Packet.load(altered)
            self.call("check", "--packet", altered, status=2)
            original.groups[first] = batch
            original.groups.popitem()

    def test_retry_only_pending_questions_and_merge(self):
        self.export()
        full, old, retry, new, merged = (self.root / p for p in ("full", "old", "retry", "new", "merged"))
        with patch("veritas.cli.load_suite", side_effect=AssertionError("accessed the key")):
            self.call("read", "--packet", self.path, "--out", full)
            self.call("read", "--packet", self.path, "--out", old, "--limit", 67)
            self.call("retry", "--packet", self.path, "--answers", old, "--out", retry)
            partial = Packet.load(retry)
            self.assertEqual((partial.total, len(partial.groups)), (53, 7))
            ids = {row["id"] for f in old.iterdir() for row in read_jsonl(f)}
            for prompt in (retry / "prompts").iterdir():
                body = json.loads(prompt.read_bytes().split(b"\n")[-2])
                self.assertTrue(ids.isdisjoint(q["id"] for q in body["questions"]))
            self.call("read", "--packet", retry, "--out", new)
            args = ("merge", "--packet", self.path, "--answers", old, "--retry-packet", retry,
                    "--retry-answers", new, "--out", merged)
            (retry / "prompts.json").write_bytes(PromptOptions("cs", 8, 99999).metadata())
            self.assertIn("settings changed", self.call(*args, status=2))
            self.assertFalse(merged.exists())
            (retry / "prompts.json").write_bytes(partial.options.metadata())
            self.call(*args)
            self.assertEqual(contents(merged), contents(full))

    def test_collect_partial_out_of_order_fenced_replies_and_resume(self):
        self.export()
        full, old, merged = (self.root / p for p in ("full", "old", "merged"))
        one, two, three = (self.root / p for p in ("first.txt", "second.txt", "third.jsonl"))
        self.call("read", "--packet", self.path, "--out", full)
        rows = [r for f in sorted(full.iterdir()) for r in read_jsonl(f)]
        one.write_bytes(("\ufeff" + FENCE + "JSONL\r\n" + json.dumps(rows[-1]) + "\r\n" + FENCE).encode())
        write_jsonl(two, reversed(rows[1:-1:2]))
        write_jsonl(three, rows[:-1:2])
        with patch("veritas.cli.load_suite", side_effect=AssertionError("accessed the key")):
            message = self.call("collect", "--packet", self.path, "--input", one,
                                "--input", two, "--out", old, status=1)
            self.assertIn("60/120", message)
            before = contents(old)
            args = ("collect", "--packet", self.path, "--answers", old, "--out", merged)
            self.assertIn("duplicate", self.call(*args, "--input", one, status=2))
            self.assertFalse(merged.exists())
            self.call(*args, "--input", three)
            self.assertEqual(contents(merged), contents(full))
            self.assertEqual(contents(old), before)
        self.call("score", "--run", f"raw={one}", "--out", self.root / "no", status=2)

    def test_collect_refuses_unknown_duplicate_invalid_or_extraneous_text(self):
        self.export()
        good = dict(self.suite.gold[0])
        good.pop("pair", None)
        line = json.dumps(good)
        reply, output = self.root / "reply", self.root / "collected"
        args = ("collect", "--packet", self.path, "--out", output, "--input")
        self.call(*args, self.root, status=2)
        for text in ("", "[]", line + "\n" + line, line + "\nThanks!", json.dumps(dict(good, id="other")),
                     line.replace("{", '{"id":"z",'), json.dumps(dict(good, citations="not a list")),
                     FENCE + "json\n" + line, "Prose\n" + FENCE + "\n" + line + "\n" + FENCE):
            with self.subTest(text=text[:30]):
                reply.write_text(text, encoding="utf-8")
                self.call(*args, reply, status=2)
                self.assertFalse(output.exists())
        reply.write_text(line, encoding="utf-8")
        self.call(*args, reply, "--input", reply, status=2)
        self.assertFalse(output.exists())

    @unittest.skipUnless(NODE, "requires Node.js")
    def test_portable_and_python_prompts_are_byte_identical(self):
        create_suite(PRICES, self.root, "both", csv_format=FORMAT)
        inputs = []
        expected = []
        orders(self.root / "orders")
        for folder in [resolve_suite(name) for name in BUILTINS] + [self.root, self.root / "orders/suite"]:
            suite = load_suite(folder)
            for track in ("text", "structured"):
                for lang, limit in (("cs", 8), ("en", 3)):
                    opt = PromptOptions(lang, limit)
                    groups = opt.partition(suite.questions, suite.documents, track)
                    expected.append([text.decode() for _, text in opt.prompts(groups, suite.documents, track)])
                    report = {"track": track, "source": "csv", "documents": suite.documents,
                              "cases": [dict(q, gold=g) for q, g in zip(suite.questions, suite.gold)]}
                    inputs.append([report, instructions(lang, track), limit, opt.max_bytes])
        result = subprocess.run([NODE, str(Path(__file__).with_name("browser_prompts.cjs"))],
                                input=json.dumps(inputs).encode(), capture_output=True, timeout=60, check=False)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace")[:2000])
        self.assertEqual(json.loads(result.stdout), expected)
