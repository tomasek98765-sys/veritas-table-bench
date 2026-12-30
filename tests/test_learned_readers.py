"""The two local classifiers have identical inputs and a common deterministic decoder."""

import importlib.util
import unittest
from unittest.mock import patch

from tools.learned_reader import FEATURES, candidates, load_model, predict, probability, run
from tools.train_readers import PARAMETERS, training_data
from veritas.protocol import Requests, Study, digest, encoded, suites
from veritas.study_metrics import score


class LearnedReaderTests(unittest.TestCase):
    needs_inference = True

    @classmethod
    def setUpClass(cls):
        cls.study = Study.create(suites("all"))
        cls.models = [load_model(name) for name in ("bayes", "tree")]
        cls.x, cls.y = training_data(cls.study)

    def test_frozen_training_set_and_features(self):
        self.assertEqual((len(self.y), sum(self.y)), (1672, 922))
        self.assertTrue(all(len(row) == len(FEATURES) and set(row) <= {0, 1} for row in self.x))
        for model in self.models:
            training = model["training"]
            self.assertEqual(training["requests_sha256"], self.study.packet.sha256)
            self.assertEqual(training["references_sha256"], self.study.references_sha256)
            self.assertEqual(training["examples_sha256"], digest(encoded([self.x, self.y])))
            self.assertEqual(training["positives"], sum(self.y))
            self.assertEqual(training["mentions"], len(self.y))

    def test_development_diagnostic_and_any_subset_are_always_marked_as_training(self):
        runs = [run(self.study.packet, model, "unseen") for model in self.models]
        for entry in runs:
            self.assertEqual(entry.system["exposure"], "trained")
        counts, _ = score(self.study, runs)
        self.assertEqual([r["counts"]["passed"] for r in counts["runs"]], [386, 400])
        subset = Requests.create(self.study.packet.records[217:218])
        self.assertEqual(run(subset, self.models[0], "unseen").system["exposure"], "trained")

    def test_inference_does_not_need_original_id_query_or_author_metadata(self):
        for suite in self.study.collection.values():
            for q in suite.questions[:3]:
                rows = suite.documents[q["doc"]]
                hidden = dict(q, query={"id": "not a term", "label": "not a term"}, gold={"status": "unknown"})
                for field in ("label", "id"):
                    minimal = {"lang": q["lang"], "question": q["question"]}
                    self.assertEqual(list(candidates(minimal, rows, field)), list(candidates(hidden, rows, field)))
                for model in self.models:
                    self.assertEqual(predict(model, hidden, rows), predict(model, q, rows))

    def test_decoder_abstains_on_ties_and_never_resolves_them_by_row_order(self):
        rows = [dict(id="A", label="First", value="1", unit="kg"),
                dict(id="B", label="Second", value="2", unit="m")]
        question = dict(id="q", question="A B First", lang="en")
        for confidence, expected in ((0.9, "abstain"), (0.5, "unknown")):
            with patch("tools.learned_reader.probability", return_value=confidence):
                for table in (rows, list(reversed(rows))):
                    self.assertEqual(predict(self.models[0], question, table)["status"], expected)

    @unittest.skipUnless(importlib.util.find_spec("sklearn"), "optional scikit-learn training check")
    def test_inference_matches_scikit_learn_for_all_training_mentions(self):
        from sklearn import __version__
        if __version__ != self.models[0]["training"]["environment"]["scikit-learn"]:
            self.skipTest("use the pinned scikit-learn version to reproduce the fit")
        from sklearn.naive_bayes import BernoulliNB
        from sklearn.tree import DecisionTreeClassifier

        for name, model, kind in zip(("bayes", "tree"), self.models, (BernoulliNB, DecisionTreeClassifier)):
            estimator = kind(**PARAMETERS[name]).fit(self.x, self.y)
            fitted = estimator.predict_proba(self.x)[:, 1]
            for vector, expected in zip(self.x, fitted, strict=True):
                self.assertAlmostEqual(probability(model, vector), expected, delta=1e-10)
