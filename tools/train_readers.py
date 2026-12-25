"""Train and export the two study baselines from the public 500 development cases."""

from __future__ import annotations

import argparse
from importlib.metadata import version
from pathlib import Path
import sys

from veritas.cli import _new_output
from veritas.data import key
from veritas.protocol import Study, digest, encoded, suites
from .learned_reader import FEATURES, candidates, probability

PARAMETERS = {
    "bayes": {"alpha": 1.0, "fit_prior": True},
    "tree": {"criterion": "gini", "max_depth": 5, "min_samples_leaf": 5, "random_state": 1729},
}


def training_data(study: Study) -> tuple[list, list]:
    x, y = [], []
    for suite in study.collection.values():
        for q in suite.questions:
            rows = suite.documents[q["doc"]]
            public = {k: q[k] for k in ("question", "lang")}
            for field in ("id", "label"):
                for i, vector in candidates(public, rows, field):
                    value, target = rows[i][field], q["query"][field]
                    matched = value == target if field == "id" else key(value) == key(target)
                    x.append(vector)
                    y.append(int(matched))
    return x, y


def _state(name, classifier):
    if name == "bayes":
        return {"log_prior": classifier.class_log_prior_.tolist(),
                "log_probability": classifier.feature_log_prob_.tolist()}
    tree = classifier.tree_
    nodes = []
    for index in range(tree.node_count):
        if tree.children_left[index] == tree.children_right[index]:
            weights = tree.value[index][0]
            nodes.append({"probability": float(weights[1] / weights.sum())})
        else:
            if tree.threshold[index] != 0.5:
                raise ValueError("expected binary feature splits")
            nodes.append({"feature": int(tree.feature[index]), "left": int(tree.children_left[index]),
                          "right": int(tree.children_right[index])})
    return {"nodes": nodes}


def train(target: Path) -> None:
    # Keep third-party imports out of inference and the core installation.
    from sklearn.naive_bayes import BernoulliNB
    from sklearn.tree import DecisionTreeClassifier

    study = Study.create(suites("all"))
    x, y = training_data(study)
    identities = "".join(r["id"] + "\n" for r in study.packet.records).encode()
    training = {
        "requests_sha256": study.packet.sha256, "references_sha256": study.references_sha256,
        "ids_sha256": digest(identities),
        "examples_sha256": digest(encoded([x, y])), "questions": len(study.ids),
        "mentions": len(y), "positives": sum(y),
        "environment": {pkg: version(pkg) for pkg in ("scikit-learn", "numpy", "scipy", "joblib", "threadpoolctl")},
        "python": ".".join(map(str, sys.version_info[:3])),
    }
    with _new_output(target) as folder:
        (folder / "training-ids.txt").write_bytes(identities)
        for name, cls in (("bayes", BernoulliNB), ("tree", DecisionTreeClassifier)):
            classifier = cls(**PARAMETERS[name])
            classifier.fit(x, y)
            if list(classifier.classes_) != [0, 1]:
                raise ValueError("expected binary classes for inactive and active mentions")
            model = {"schema": "veritas-mentions-v1", "algorithm": cls.__name__, "training": training,
                     "parameters": PARAMETERS[name], "features": list(FEATURES), "state": _state(name, classifier)}
            predictions = classifier.predict_proba(x)[:, 1]
            delta = max(abs(probability(model, v) - predicted) for v, predicted in zip(x, predictions, strict=True))
            if not delta <= 1e-10:
                raise ValueError("exported probabilities differ from scikit-learn")
            data = encoded(model) + b"\n"
            (folder / (name + ".json")).write_bytes(data)
            print(f"{cls.__name__} | {sum(y)}/{len(y)} active mentions | maximum export error {delta:.3g}")
            print(f"SHA-256 {digest(data)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new folder for JSON parameters")
    args = parser.parse_args()
    try:
        train(args.out)
    except ImportError:
        parser.error("training requires the optional packages in requirements-models.txt")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
