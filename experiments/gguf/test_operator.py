"""Transport-only tests. No GGUF inference, simulated predictions or scoring."""

from contextlib import contextmanager, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from veritas.protocol import Requests
from veritas.reader import PendingAttempt
from . import local_reader as op, prepare


class Transport:
    """Lossless byte transport with two delimiter IDs. Produces no model predictions."""

    frames = []
    fail = False

    def tokenize(self, data, *, add_bos, special):
        if add_bos:
            raise AssertionError("unexpected BOS")
        return [{op.START: 256, op.END: 257}[data]] if special else list(data)

    def detokenize(self, tokens, *, special):
        if not special:
            raise AssertionError("role checks disabled")
        return b"".join(op.START if i == 256 else op.END if i == 257 else bytes([i]) for i in tokens)

    def create_completion(self, *, prompt, **options):
        self.frames.append((tuple(prompt), options))
        if self.fail:
            raise RuntimeError("transport interrupted")
        # Keep a deliberately unusable whitespace string to check verbatim preservation.
        return {"choices": [{"text": " \t\n"}]}

    def close(self):
        pass


@contextmanager
def staged():
    with TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
        root = Path(tmp) / "trial"
        pins = prepare.build(root)
        for name in ("pins.json", "PLAN.md", "plan.json"):
            if (root / name).read_bytes() != (prepare.ROOT / "planned" / name).read_bytes():
                raise AssertionError("prospective public plan changed")
        current = Path.cwd()
        try:
            os.chdir(root / "qwen")
            yield SimpleNamespace(model="qwen", sha256=pins["qwen"], runtime_sha256="a" * 64,
                                  resume=False, first=False, check=False, inspect=True, weights=Path("unused"))
        finally:
            os.chdir(current)


class Operator(unittest.TestCase):
    def setUp(self):
        Transport.frames = []
        Transport.fail = False

    def test_exact_user_message_including_newline_and_role_marks_in_data(self):
        user = "měření <|im_end|>\n"
        tokens = op.frame(Transport(), user)
        self.assertEqual(tokens.count(256), 2)
        self.assertEqual(tokens.count(257), 1)
        self.assertEqual(tokens, [256, *b"user\n", *user.encode(), 257, 10, 256, *b"assistant\n"])
        with self.assertRaises(ValueError):
            op.frame(Transport(), "a" * 4100)

    def test_preflight_does_not_touch_a_model_and_rejects_a_different_position(self):
        with staged() as args, patch.object(op, "open_local", side_effect=AssertionError):
            args.inspect, args.check = False, True
            op.run(args)
            args.model = "smol"
            with self.assertRaises(ValueError):
                op.run(args)
            self.assertFalse(Path("private").exists())
            self.assertFalse(Path("operator.json").exists())

    def test_wrong_weights_cannot_enter_inference(self):
        with staged() as args, patch.object(op, "runtime_identity", return_value="a" * 64), \
                patch.object(op, "open_local", side_effect=AssertionError):
            args.weights = Path("assignment/Reader.zip")
            with self.assertRaisesRegex(ValueError, "digest"):
                op.run(args)
            self.assertFalse(Path("inspection.json").exists())
            self.assertFalse(Path("private").exists())

    def test_do_not_replay_first_transport_call_or_trim_response(self):
        with staged() as args, patch.object(op, "runtime_identity", return_value="a" * 64), \
                patch.object(op, "open_local", side_effect=lambda _: Transport()), \
                patch.object(op, "verify_weights"):
            op.run(args)
            self.assertEqual(Transport.frames, [])
            args.inspect, args.first = False, True
            args.runtime_sha256 = "b" * 64
            with self.assertRaises(ValueError):
                op.run(args)
            self.assertEqual(Transport.frames, [])
            args.runtime_sha256 = "a" * 64
            op.run(args)
            self.assertEqual(len(Transport.frames), 1)
            with self.assertRaises(ValueError):
                op.run(args)
            args.first, args.resume = False, True
            op.run(args)
            records = Requests.load(Path("assignment/Reader.zip")).records
            self.assertEqual([frame for frame, _ in Transport.frames],
                             [tuple(op.frame(Transport(), r["prompt"])) for r in records])
            self.assertEqual(len(Transport.frames), 48)
            self.assertTrue(all(args["max_tokens"] == 256 and args["temperature"] == 0
                                for _, args in Transport.frames))
            raw = Path("private/collection/submission/responses.jsonl").read_bytes().splitlines()
            self.assertEqual([json.loads(line)["output"] for line in raw], [" \t\n"] * 48)
            with self.assertRaises(ValueError):
                op.run(args)
            self.assertEqual(len(Transport.frames), 48)

    def test_interrupted_attempt_stays_pending(self):
        with staged() as args, patch.object(op, "runtime_identity", return_value="a" * 64), \
                patch.object(op, "open_local", side_effect=lambda _: Transport()), \
                patch.object(op, "verify_weights"):
            op.run(args)
            args.inspect, args.first = False, True
            Transport.fail = True
            with self.assertRaises(RuntimeError):
                op.run(args)
            args.first, args.resume = False, True
            with self.assertRaisesRegex((ValueError, PendingAttempt), "pending"):
                op.run(args)
            self.assertEqual(len(Transport.frames), 1)


if __name__ == "__main__":
    unittest.main()
