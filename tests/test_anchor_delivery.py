"""Pin every study file and verify the literal text stored in the browser release."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

from tools.verify_release import check_anchor
from tools.world import anchor, guide, places, relay


ROOT = Path(__file__).resolve().parents[1]


class AnchorDelivery(unittest.TestCase):
    def replay(self, previous, current, latest=None):
        expected = [previous, current, latest if latest is not None else {"sessions": {}}]
        before = json.dumps(expected, sort_keys=True)
        code = guide.replay_script(previous, current, latest)
        self.assertNotIn("</script", code.lower())
        self.assertEqual(json.dumps(expected, sort_keys=True), before)
        code += "\nprocess.stdout.write(JSON.stringify([RelayData, AnchorData, PlacesData]));"
        restored = subprocess.run(["node", "-"], input=code.encode(), capture_output=True,
                                  check=True, timeout=30)
        self.assertEqual(json.loads(restored.stdout), expected)

    @unittest.skipUnless(shutil.which("node"), "requires Node")
    def test_literal_storage_preserves_unparseable_and_incomplete_replies(self):
        examples = ["", '"', '""', '{"id":"x","id": ', '  "escaped \\" quote" ', "\r\n\t",
                    "🚢 </script> & <svg> \u2028\u2029", "null", "__proto__", "0", "constructor"]
        self.replay({"languages": {"cs": {"outputs": [examples, examples[::-1]]}}},
                    {"sessions": {"custom": {"outputs": [examples, examples]}}})

    @unittest.skipUnless(shutil.which("node"), "requires Node")
    def test_strictly_literal_dictionary_across_all_three_archives(self):
        rare = [str(i) + '~64. " .~"__proto__' for i in range(1100)]
        rare += ['~0.', '~9000.', 'z', '_', '-', '🛰', '~1.~2.', '""', '١٢', '\\', 'x</script>']
        self.replay({"languages": {"en": {"outputs": [rare[:63]]}}},
                    {"sessions": {"custom": {"outputs": [rare[63:66]]}}},
                    {"sessions": {"custom": {"outputs": [rare[66:], rare[::-1]]}}})

    @unittest.skipUnless(shutil.which("node"), "requires Node")
    def test_all_published_studies_survive_the_browser_round_trip(self):
        self.replay(relay.build(), anchor.build(), places.build())

    def test_check_archive_without_executing_a_single_file_from_it(self):
        scope = ROOT / "experiments/anchor"
        source = {p.relative_to(ROOT).as_posix(): p.read_bytes() for p in scope.rglob("*")
                  if p.is_file() and (p.suffix in {".json", ".jsonl", ".csv", ".md", ".py", ".cjs"}
                                      or p.name == "SHA256SUMS")}
        check_anchor(source)
        self.assertIn("experiments/anchor/PROTOCOL.md", source)
        self.assertEqual(len([name for name in source if name.endswith("/journal.jsonl")]), 10)
        for path in source:
            with self.subTest(path=path):
                with self.assertRaisesRegex(ValueError, "Anchor-72"):
                    check_anchor({key: body for key, body in source.items() if key != path})
                with self.assertRaisesRegex(ValueError, "Anchor-72"):
                    check_anchor({**source, path: source[path] + b" "})
        with self.assertRaisesRegex(ValueError, "Anchor-72"):
            check_anchor({**source, "experiments/anchor/original/B/second.jsonl": b"additional"})
