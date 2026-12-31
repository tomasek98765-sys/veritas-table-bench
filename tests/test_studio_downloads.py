"""Data-only checks. Small fixtures model the release layout without downloading anything."""
from __future__ import annotations

import base64
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools.package_release import _write_entries
from tools.studio import landing, package, verify as v
from tools.verify_release import inventory
from veritas import __version__


def compress(files, root=""):
    stream = BytesIO()
    _write_entries(stream, [(root + name, body) for name, body in sorted(files.items())])
    return stream.getvalue()


def wheel(source, entries=v.SCRIPTS):
    info = f"veritas_table_bench-{__version__}.dist-info/"
    files = {k: b for k, b in source.items() if k.startswith("veritas/")}
    files[info + "entry_points.txt"] = entries
    files[info + "METADATA"] = (
        f"Name: veritas-table-bench\nVersion: {__version__}\nRequires-Python: >=3.10\n"
        "License-Expression: MIT AND ISC AND Bitstream-Vera AND CC-BY-4.0\n"
    ).encode()
    files[info + "WHEEL"] = b"Root-Is-Purelib: true\nTag: py3-none-any\n"
    files[info + "top_level.txt"] = b"veritas\n"
    for src in v.LICENSES:
        files[info + "licenses/" + src] = source[src]
    lines = []
    for name, data in files.items():
        pin = base64.urlsafe_b64encode(sha256(data).digest()).decode().rstrip("=")
        lines.append(f"{name},sha256={pin},{len(data)}\n")
    files[info + "RECORD"] = ("".join(lines) + info + "RECORD,,\n").encode()
    return compress(files)


class Downloads(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = b"offline page"
        cls.commit = "d" * 40
        cls.source = {p: b"content" for p in v.ROOT_FILES | set(v.COPIES.values()) | set(v.LICENSES)}
        cls.source["veritas/studio/LICENSE.txt"] = cls.source["LICENSE"]
        guide = "docs/studio-tryout.md"
        cls.source[guide] = (Path(__file__).resolve().parents[1] / guide).read_bytes()
        for path in ("veritas/__init__.py", "veritas/studio/__init__.py"):
            cls.source[path] = f'__version__ = "{__version__}"\nraise RuntimeError("never import")\n'.encode()
        cls.source["experiments/bench20/CREDIT.txt"] = v.catalog.credit().encode()
        cls.old = {f"x{i}.txt": b"old" for i in range(1905)}
        cls.old["BUILD.txt"] = f"Veritas Table Bench 1.9.0\nGit commit {v.BASE_COMMIT}\n".encode()
        cls.old["SHA256SUMS"] = inventory(cls.old)
        cls.package = wheel(cls.source)
        cls.files = package.complete(cls.commit, cls.source, cls.old, cls.app, cls.package)
        cls.data = {v.HTML: cls.app, v.WHEEL: cls.package, v.ZIP: compress(cls.files, v.FULL + "/"),
                    v.QUICK: compress({landing.APP: cls.app}, v.SMALL + "/")}

    def setUp(self):
        for setting in (patch.object(v, "BASE_FILES", v.sha(self.old["SHA256SUMS"])),
                        patch.object(v.webpage, "build", return_value=self.app)):
            setting.start()
            self.addCleanup(setting.stop)

    def test_participant_zip_and_guide_are_self_contained(self):
        article = self.files["tryout/guide.md"]
        self.assertIn(b"](../examples/studio/tryout/", self.source["docs/studio-tryout.md"])
        self.assertNotIn(b"](../", article)
        for link in ("TASK.txt", "OBSERVER.html", landing.PARTICIPANT + ".zip"):
            self.assertIn(f"]({link})".encode(), article)
            self.assertIn("tryout/" + link, self.files)
        items = v.archive(self.files[v.HANDOUT], landing.PARTICIPANT + "/", 4 * v.MB)
        self.assertEqual(items, {landing.APP: self.app, "TASK.txt": self.files["tryout/TASK.txt"]})
        for change in ({"OBSERVER.html": b"private"}, {"TASK.txt": b"changed"}, {landing.APP: b"old"}):
            files = dict(self.files)
            files[v.HANDOUT] = compress({**items, **change}, landing.PARTICIPANT + "/")
            del files["SHA256SUMS"]
            files["SHA256SUMS"] = inventory(files)
            with self.assertRaisesRegex(ValueError, "participant ZIP"):
                v.verify_payload({**self.data, v.ZIP: compress(files, v.FULL + "/")})

    def test_strict_four_download_set_and_source(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            listing = inventory(self.data)
            (folder / "SHA256SUMS").write_bytes(listing)
            for name, data in self.data.items():
                (folder / name).write_bytes(data)
            check = v.verify(folder, commit=self.commit, expected=v.sha(listing), trusted_source=self.source)
            self.assertTrue(check["external_manifest_pin"])
            self.assertTrue(check["checked_against_snapshot"])
            self.assertEqual(check["files"], len(self.files))
            with self.assertRaisesRegex(ValueError, "manifest pin"):
                v.verify(folder, expected="d" * 64)
            with self.assertRaisesRegex(ValueError, "declared commit"):
                v.verify(folder, commit="1" * 40)
            with self.assertRaisesRegex(ValueError, "clean snapshot"):
                v.verify(folder, trusted_source={**self.source, "docs/changed.md": b"edit"})
            (folder / v.HTML).write_bytes(b"edited")
            with self.assertRaisesRegex(ValueError, "hashes"):
                v.verify(folder)
            (folder / "local.csv").write_bytes(b"not part of delivery")
            with self.assertRaisesRegex(ValueError, "directory inventory"):
                v.verify(folder)
            with self.assertRaisesRegex(ValueError, "fresh"):
                package.build(folder / "absent", folder)
            self.assertEqual((folder / v.HTML).read_bytes(), b"edited")

    def test_recomputed_internal_manifest_cannot_replace_the_classic_or_participant_kit(self):
        for path in ("classic/x31.txt", "tryout/TASK.txt", "index.cs.html", "Veritas-Studio.html",
                     "install/" + v.WHEEL, "private/sessions.json", "developer/runs/pilot.json"):
            with self.subTest(path=path):
                bad = dict(self.files)
                bad[path] = b"changed"
                if path.startswith("classic/"):
                    old = v.partition(bad, "classic/")
                    del old["SHA256SUMS"]
                    bad["classic/SHA256SUMS"] = inventory(old)
                del bad["SHA256SUMS"]
                bad["SHA256SUMS"] = inventory(bad)
                with self.assertRaises(ValueError):
                    v.verify_payload({**self.data, v.ZIP: compress(bad, v.FULL + "/")})

    def test_refuse_extra_inputs_in_the_small_zip(self):
        for source in ({landing.APP: b"changed"}, {landing.APP: self.app, "answers.json": b"{}"}):
            with self.assertRaisesRegex(ValueError, "compact"):
                v.verify_payload({**self.data, v.QUICK: compress(source, v.SMALL + "/")})
        with self.assertRaisesRegex(ValueError, "page differs"):
            v.verify_payload({**self.data, v.HTML: self.app + b"!"})

    def test_no_ambient_data_or_paths(self):
        for name in ("runs/f.json", "experiments/reserve/answers.json", "docs/.env.local",
                     "models/local.gguf", "tools/back.bundle", "experiments/private/log.txt", "secrets.key"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                v.public_tree({**self.source, name: b"private"})
        for names in (["foo", "foo/a"], ["foo/b", "FOO"], ["x/A", "x/a"], ["x/com1.txt"],
                      ["dir//file.txt"], ["foo/../x"], ["a\\b"], ["foo."], ["/foo"]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                v.portable(names)
        with self.assertRaisesRegex(ValueError, "commit"):
            v.build_info("not a commit", self.source)

    def test_wheel_checks_scripts_even_with_a_recomputed_record(self):
        with self.assertRaisesRegex(ValueError, "console scripts"):
            v.wheel(wheel(self.source, b"[console_scripts]\nunexpected = foo:main\n"), self.source)
        with self.assertRaisesRegex(ValueError, "license"):
            v.wheel(self.package, {**self.source, "docs/font-notice.txt": b"edited"})
        with self.assertRaisesRegex(ValueError, "code or datasets"):
            v.wheel(self.package, {**self.source, "veritas/archive.py": b"extra"})

    def test_archive_shape_and_budgets(self):
        stream = BytesIO()
        with ZipFile(stream, "w") as archive:
            archive.writestr("a", "ordinary ZIP but outside release profile")
        data = compress({"root/item.txt": b"abc"})
        self.assertEqual(v.archive(data, "root/", 3), {"item.txt": b"abc"})
        for raw in (stream.getvalue(), b"prefix" + data, data + b"tail"):
            with self.assertRaises(ValueError):
                v.archive(raw, "", 128)
        with self.assertRaises(ValueError):
            v.archive(data, "root/", 2)
        with self.assertRaises(ValueError):
            v.archive(data, "other/", 3)


if __name__ == "__main__":
    unittest.main()
