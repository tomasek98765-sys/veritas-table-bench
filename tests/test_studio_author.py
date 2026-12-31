from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from veritas.studio.cli import main
from veritas.studio.contracts import read, write
from veritas.studio.tables import response


class Author(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "sample.csv"
        self.path.write_bytes(("ID;cena;label;group;komentář\nA;10,0;Aloe;N;PRIVATE\n"
                               "B;10;Aloe;N;PRIVATE\nC;12,0;Káva;S;PRIVATE\n").encode())
        self.base = ["table", self.path, "--constant", "CZK", "--comma", "--value-column", "cena"]

    def invoke(self, expected, *args):
        buf = StringIO()
        with redirect_stdout(buf), redirect_stderr(buf):
            status = main(list(map(str, args)))
        self.assertEqual(status, expected, buf.getvalue())
        return buf.getvalue()

    def test_blind_task_replay_and_share(self):
        d, summary, work = (self.root / s for s in ("table", "public", "private"))
        self.invoke(0, *self.base, "--selector", "label", "--match", "Aloe", "--proof", "one",
                    "--exclude", "A", "--out", d)
        for f in d.rglob("*.json"):
            self.assertNotIn("PRIVATE", f.read_text(encoding="utf-8"))
        self.assertEqual(read(d / "key.json")["groups"], [["B"]])
        self.assertEqual(len(list((d / "reader").iterdir())), 1)
        self.assertNotIn("groups", read(d / "reader/task.json"))
        self.invoke(0, "inspect", d / "case.json", "--out", self.root / "copy")
        self.assertEqual((self.root / "copy/SHA256SUMS").read_bytes(), (d / "SHA256SUMS").read_bytes())
        self.invoke(0, "assess", d / "case.json", d / "check/reference.json")
        wrong, correct, malformed = [self.root / s for s in ["a.txt", "b.txt", "c.txt"]]
        answer = dict(status="answer", value="10", unit="CZK", citations=["A"])
        wrong.write_text(json.dumps(answer))
        correct.write_text(json.dumps(dict(answer, citations=["B"])))
        malformed.write_text("bad,\nno answer")
        data = self.invoke(1, "assess", d / "case.json", wrong, correct, malformed, "--manual",
                           "--out", summary, "--private-out", work)
        self.assertEqual([r["first"] for r in json.loads(data)["rows"]], ["excluded_citation", None, "invalid_reply"])
        self.assertEqual((work / "003/manual.txt").read_bytes(), malformed.read_bytes())
        for file in summary.iterdir():
            self.assertFalse(any(v in file.read_bytes() for v in [b"bad,", b"CZK", b"Aloe", b"PRIVATE"]))
        self.invoke(2, "assess", d / "case.json", wrong)
        self.invoke(2, "assess", d / "case.json", wrong, "--manual", "--out", self.root/"common",
                    "--private-out", self.root/"common/data")
        self.assertFalse((self.root / "common").exists())
        write(self.root / "missing.json", response(read(d / "case.json"), None))
        self.invoke(3, "assess", d / "case.json", self.root / "missing.json")
        self.invoke(2, "inspect", d / "case.json", "--out", d)
        self.assertEqual(read(d / "key.json")["groups"], [["B"]])

    def test_blocked_task_has_no_reader_and_join_requires_mapping_row(self):
        d = self.root / "invalid"
        self.invoke(2, *self.base, "--out", d)
        self.assertEqual(read(d / "key.json")["state"], "conflicting_values")
        self.assertFalse((d / "reader").exists())
        links = self.root / "links.csv"
        links.write_text("id,label,key\nX,North,N\nY,South,S\n")
        d = self.root / "valid"
        self.invoke(0, *self.base, "--links", links, "--selector", "join", "--match", "North",
                    "--op", "sum", "--out", d)
        key = read(d / "key.json")
        self.assertEqual((key["value"], key["groups"]), ("20", [["A", "B", "X"]]))
