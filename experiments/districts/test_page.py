"""Self-contained page and parity checks using the original 0.3.0 parser."""

from __future__ import annotations

import json
from html.parser import HTMLParser
import re
import shutil
import subprocess
import unittest

from veritas.scoring import evaluate
from veritas.submission import parse_reply
from . import page
from .audit_inputs import ROOT, canon


class Scanner(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.references = set()
        self.external = []
        self.attributes = []

    def handle_starttag(self, tag, attrs):
        row = dict(attrs)
        if "id" in row:
            if row["id"] in self.ids:
                raise ValueError("duplicate HTML id")
            self.ids.add(row["id"])
        for attr in ("for", "aria-controls"):
            if attr in row:
                self.references.add(row[attr])
        if "src" in row or "srcset" in row or tag in ("form", "iframe", "object"):
            self.external.append(tag)
        self.attributes.extend(k for k in row if k.startswith("on") or k == "style")


def samples(cards, uid):
    row = next(c for c in cards if c["id"] == uid)
    answer = dict(row["expected"], id=uid)
    raw = json.dumps(answer)
    yield uid, raw
    for value in ("43,2", "+043.200", "43.2000000000000000000000000001", "−43.2", "43", None, 43.2, "4.32e1"):
        yield uid, json.dumps(dict(answer, value=value))
    for citations in ([], ["CZ0411"], ["CZ0411", "CZ0411"], ["CZ0413", "CZ0411"], ["not-in-table"],
                      ["CZ0413 "], None, ["<img src=x>"]):
        yield uid, json.dumps(dict(answer, citations=citations))
    for text in ("", "  ", "\t" + raw + "\r\n", raw + "\n" + raw, "~~~json\n" + raw + "\n~~~",
                 "\ufeff" + raw, "null", "[]", "{}", raw.replace(uid, "q-not-it"),
                 '{"id":"other",' + raw[1:], '{"i\\u0064":"bad",' + raw[1:],
                 raw.replace("years", " years "), raw.replace("years", "YEARS"),
                 raw.replace("years", "year\ns"), raw.replace("43.2", "43 2")):
        yield uid, text
    for status in ("unknown", "conflict"):
        item = next(c for c in cards if c["expected"]["status"] == status)
        key = item["id"]
        answer = dict(item["expected"], id=key)
        yield key, json.dumps(answer)
        yield key, json.dumps(dict(answer, citations=list(reversed(answer["citations"]))))
        yield key, json.dumps(dict(answer, citations=["CZ0411"]))
        yield key, json.dumps(dict(answer, status="answer", unit="years", value="43.2"))
        yield key, json.dumps(dict(answer, status="abstain", citations=[]))


def oracle(card, text):
    item, failure = parse_reply(dict(id=card["id"], output=text, outcome="response"))
    if failure:
        return [False, [failure]]
    reference = dict(card["expected"], id=card["id"], pair=None)
    # A standalone prediction uses the same validation and comparison as the
    # full suite, but needs a partner for the scorer's answer/conflict contract.
    if reference["status"] == "unknown":
        scored = evaluate([reference], [item])
    else:
        reference["pair"] = "case"
        peer = dict(id="other", pair="case")
        if reference["status"] == "answer":
            peer.update(status="conflict", citations=reference["citations"] + ["second"], value=None, unit=None)
        else:
            peer.update(status="answer", citations=reference["citations"][:1], value="1", unit="years")
        scored = evaluate([reference, peer], [item, {k: v for k, v in peer.items() if k != "pair"}])
    result = scored["results"][0]
    return [result["passed"], result["errors"]]


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = page.dataset()
        cls.cs, cls.en = [page.render(lang, data=cls.data).decode() for lang in ("cs", "en")]

    def test_hashes_and_offline_document(self):
        for text in (self.cs, self.en):
            doc = Scanner()
            doc.feed(text)
            self.assertFalse(doc.references - doc.ids)
            self.assertFalse(doc.external + doc.attributes)
            self.assertIn("connect-src 'none'", text)
            self.assertIn("form-action 'none'", text)
            self.assertNotIn("'unsafe-inline'", text)
            for tag in ("style", "script"):
                content, = re.findall("<" + tag + ">(.*?)</" + tag + ">", text, re.S)
                self.assertIn("'sha256-" + page.page_hash(content) + "'", text)
            self.assertIn("CC BY 4.0", text)
            self.assertIn("1300722501.pdf?version=1.1#page=2", text)
            self.assertNotIn("@@DATA@@", text)

    def test_same_evidence_in_both_languages(self):
        self.assertEqual(self.cs.replace('<html lang="cs">','<html lang="en">'), self.en)
        raw, = re.findall('<script id="data" type="application/json">(.*?)</script>', self.cs, re.S)
        self.assertEqual(canon(json.loads(raw)), canon(self.data))
        self.assertEqual(len(json.loads(raw)["cards"]), 576)
        self.assertLess(len(self.cs.encode()), 650_000)

    def test_data_cannot_break_the_inline_block(self):
        attack = {"question": "\u2028</script><img src=x onerror=alert(1)>&>\u2029"}
        safe = page.script_data(attack)
        self.assertFalse(any(c in safe for c in "<>&\u2028\u2029"))
        self.assertEqual(json.loads(safe), attack)

    def test_bilingual_controls(self):
        ids = set(re.findall('data-(?:text|aria)="([a-zA-Z]+)"',self.cs))
        providers = set(re.findall(r'(?:^|,)\s*(\w+):\[', (ROOT / "text.js").read_text(encoding="utf-8"),re.M))
        self.assertFalse(ids - providers)
        self.assertGreater(len(ids), 45)

    @unittest.skipUnless(shutil.which("node"), "requires Node for browser parity")
    def test_every_saved_verdict_prompt_and_practice_reply(self):
        cases = {item["id"]: item for item in self.data["cards"]}
        examples = list(samples(self.data["cards"], self.data["first"]))
        expected = [oracle(cases[uid], text) for uid, text in examples]
        payload = canon(dict(data=self.data, manual=examples))
        checked = subprocess.run(["node", str(ROOT / "check_cases.cjs")], input=payload, stdout=subprocess.PIPE,
                                 check=True, timeout=60)
        result = json.loads(checked.stdout)
        self.assertEqual(result["count"], 1152)
        for i, record in enumerate(expected):
            self.assertEqual(record, result["answer"][i], repr(examples[i]))
        self.assertEqual(len(expected), len(result["answer"]))
