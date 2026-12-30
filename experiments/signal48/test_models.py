"""Numerical and protocol checks, using development prompts only."""

from __future__ import annotations

from importlib.util import find_spec
import json
from pathlib import Path
import unittest

from veritas.protocol import digest
from veritas.submission import parse_reply

HAS_NUMPY = find_spec("numpy") is not None
if HAS_NUMPY:
    import numpy as np
    from . import model as m, train

FOLDER = Path(__file__).parent / "weights"


@unittest.skipUnless(HAS_NUMPY, "NumPy is optional for stored-response checks")
class Models(unittest.TestCase):
    needs_inference = True

    @classmethod
    def setUpClass(cls):
        cls.pairs = train.examples()
        cls.small = [cls.pairs[i] for i in (0, 1, 2, 4, 9, 12)]
        cls.batch = train.prepare(cls.small)

    def test_surface_likelihood_gradient_for_every_tensor(self):
        # Include both table sizes, repeated units, variable lengths and conflicts.
        self.assertTrue((self.batch.targets.sum(axis=-1) > 1).any())
        self.assertTrue((~self.batch.available).any())
        self.assertTrue((self.batch.active == 0).any())
        for kind in ("window", "gru"):
            w = m.initialized(kind, train.SEED)
            _, g = train.loss(w, self.batch)
            rng = np.random.default_rng(442)
            for name, weight in w.items():
                with self.subTest(decoder=kind, tensor=name):
                    d = rng.normal(size=weight.shape)
                    d /= np.linalg.norm(d)
                    epsilon = 5e-5
                    plus = train.loss({**w, name: weight + epsilon*d}, self.batch)[0]
                    minus = train.loss({**w, name: weight - epsilon*d}, self.batch)[0]
                    self.assertAlmostEqual((plus-minus) / (2*epsilon), (g[name]*d).sum(), delta=1e-8)

    def test_training_logits_are_causal_and_equal_incremental_logits(self):
        for kind in ("window", "gru"):
            w = m.load_weights((FOLDER / (kind + ".npz")).read_bytes(), kind)
            for pair in self.small[:3]:
                b = train.prepare([pair])
                cond, keys, _ = m.encode(w, b.rows, b.background)
                states, _ = m.decode(w, cond, b.inputs)
                logits, _ = m.scores(w, states, keys, b.history)
                src = m.Source.read(pair[0])
                previous, emitted = [m.START] * m.WINDOW, []
                state = np.zeros((1, m.STATE))
                for t, word in enumerate(train.TOKEN.findall(pair[1]) + [m.END]):
                    if kind == "window":
                        x = np.concatenate((cond, w["embed"][previous[-m.WINDOW:]].reshape(1, -1)), axis=1)
                        state = np.tanh(x @ w["window"] + w["intercept"])
                    else:
                        x = np.concatenate((cond, w["embed"][[previous[-1]]]), axis=1)
                        state, _ = m.gru_step(w, x, state)
                    one, _ = m.scores(w, state[:, None], keys, src.history(emitted)[None, None])
                    np.testing.assert_allclose(one[0, 0], logits[0, t], atol=1e-10, rtol=1e-10)
                    previous.append(src.feed(word))
                    emitted.append(word)

    def test_same_cell_spellings_share_probability_mass(self):
        source = m.Source.read(self.small[0][0])
        unit = source.symbols[-1]
        self.assertGreater(source.symbols.count(unit), 1)
        logits = np.full(len(source.symbols), -60.)
        logits[0] = 0.4
        logits[np.array(source.symbols) == unit] = 0
        self.assertEqual(source.choose(logits), unit)

    def test_nothing_repairs_or_completes_invalid_token_sequences(self):
        for kind in ("window", "gru"):
            w = m.initialized(kind, train.SEED)
            for variable in w.values():
                variable.fill(0)
            prompt = self.small[0][0]
            w["bias"][0] = 100
            self.assertEqual(m.generate(w, prompt), "")
            w["bias"][m.VOCAB.index(",")] = 200
            self.assertEqual(m.generate(w, prompt), "," * m.LIMIT)

    def test_generating_in_another_context_does_not_change_output(self):
        metadata = json.loads((FOLDER / "training.json").read_bytes())
        for kind in ("window", "gru"):
            raw = (FOLDER / (kind + ".npz")).read_bytes()
            self.assertEqual(digest(raw), metadata["models"][kind]["sha256"])
            w = m.load_weights(raw, kind)
            self.assertFalse(any(v.flags.writeable for v in w.values()))
            prompt, target = self.small[0]
            first = m.generate(w, prompt)
            m.generate(w, self.small[2][0])
            self.assertEqual(first, m.generate(w, prompt))
            pred, err = parse_reply(dict(id=json.loads(target)["id"], output=first, outcome="response"))
            self.assertIsNone(err)
            self.assertEqual(pred["id"], json.loads(target)["id"])

    def test_wrong_weights_do_not_load(self):
        with self.assertRaises(ValueError):
            m.load_weights((FOLDER / "window.npz").read_bytes(), "gru")
        with self.assertRaises(ValueError):
            m.load_weights(b"not an archive", "window")

    def test_vocabulary_is_the_union_of_development_tokens_and_copy_slots(self):
        self.assertEqual(len(self.pairs), 500)
        static = {m.END}
        for prompt, target in self.pairs:
            document = json.loads(prompt.splitlines()[-1])
            dynamic = {m.literal(row[f]) for row in document["rows"] for f in m.FIELDS}
            dynamic.add(m.literal(document["questions"][0]["id"]))
            static.update(set(train.TOKEN.findall(target)) - dynamic)
        self.assertEqual(static, set(m.VOCAB) - {"<request>"})


if __name__ == "__main__":
    unittest.main()
