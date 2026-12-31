"""Build integrity for a consent-based, local worksheet. No participant entries."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools.studio import worksheet as w
from veritas.studio import __version__, webpage
from veritas.studio.contracts import Invalid


class ParticipantFiles(unittest.TestCase):
    def test_exact_pins_and_reproducible_form(self):
        actual = w.verify()
        self.assertEqual(actual, {"studio": __version__, "app_sha256": sha256(webpage.build()).hexdigest(),
                                  "task_sha256": sha256(w.CARD.read_bytes()).hexdigest()})
        raw = w.FORM.read_bytes()
        self.assertEqual(w.rendered(raw, actual), raw)
        self.assertNotIn(b"unsafe-inline", raw)
        self.assertIn(b"connect-src 'none'", raw)
        self.assertIn(b"form-action 'none'", raw)
        self.assertNotIn(b"localStorage", raw)
        self.assertNotIn(b"sessionStorage", raw)

    def test_verify_does_not_update_an_old_worksheet(self):
        original = w.FORM.read_bytes()
        with TemporaryDirectory() as work:
            copy = Path(work)/"form.html"
            copy.write_bytes(original)
            with patch.object(w, "FORM", copy), patch.object(webpage, "build", return_value=b"other build"):
                with self.assertRaisesRegex(Invalid, "materials changed"):
                    w.verify()
                self.assertEqual(copy.read_bytes(), original)
                changed = w.verify(refresh=True)
                self.assertEqual(changed["app_sha256"], sha256(b"other build").hexdigest())
                self.assertEqual(w.verify(), changed)
                self.assertEqual(copy.read_bytes(), w.rendered(original, changed))
                tampered = copy.read_bytes().replace(b"font-size:1.1rem", b"font-size:1rem")
                copy.write_bytes(tampered)
                with self.assertRaisesRegex(Invalid, "materials changed"):
                    w.verify()
                self.assertEqual(copy.read_bytes(), tampered)
            self.assertEqual(w.FORM.read_bytes(), original)

    def test_malformed_header_is_never_silently_refreshed(self):
        source = w.FORM.read_bytes()
        pins = w.materials()
        for damaged in (source.replace(b"veritas-task-sha256", b"unexpected"),
                        source.replace(b"script-src", b"script"),
                        source.replace(b"style-src", b"style"),
                        source.replace(b"\n", b"\r\n")):
            with self.assertRaises(Invalid):
                w.rendered(damaged, pins)


if __name__ == "__main__":
    unittest.main()
