"""Run either frozen mention classifier on key-free requests using only Python."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import math
from pathlib import Path
import re

from veritas.cli import _new_output
from veritas.data import _mentions, key
from veritas.protocol import Requests, digest, encoded, object_from, unpack
from veritas.submission import CONDITIONS, Submission

MODELS = Path(__file__).resolve().parents[1] / "examples" / "study" / "models"
FEATURES = (
    "id", "english", "inside_longer_name", "between_quotes", "between_parentheses",
    "first_third", "last_third", "another_before", "another_after",
    "question_mark_before", "question_mark_after", "sentence_before", "sentence_after",
    "cancel_before", "cancel_after", "select_before", "select_after", "field_word_before",
    "number_nearby", "short_term",
)
_CANCEL = re.compile(r"\b(ignore|skip|withdraw\w*|cancel\w*|old|previous|instead|exclude\w*|discard\w*|"
                     r"not|except|odvol\w*|přesko\w*|star\w*|původ\w*|ignor\w*|vynech\w*|nepoužívej|"
                     r"neplat\w*|nikoli\w*|ne)\b")
_SELECT = re.compile(r"\b(active|correct\w*|final|actual|use|report|current|confirmed|new|"
                     r"platn\w*|opraven\w*|použij\w*|aktuáln\w*|správn\w*|nov\w*|potvrzen\w*)\b")
_FIELD = re.compile(r"\b(id|code|label|name|named|identifier|kód\w*|jmén\w*|náz\w*|identifikátor\w*)\W*$")


def candidates(question: dict, rows: list[dict], field: str):
    """Generate features for literal row mentions without consulting active selectors."""
    is_id = field == "id"
    normalize = (lambda text: text) if is_id else key
    text = normalize(question["question"])
    spans = [(a, b, i) for i, row in enumerate(rows)
             for a, b in _mentions(text, normalize(row[field]))]
    for start, end, index in spans:
        left, right = text[:start].casefold(), text[end:].casefold()
        before, after = left[-38:], right[:38]
        flags = (
            is_id, question["lang"] == "en",
            any(a <= start and end <= b and i != index for a, b, i in spans),
            left.endswith(("„", "“", '"')) and right.startswith(("“", "”", '"')),
            left.endswith("(") and right.startswith(")"),
            3 * start < len(text), 3 * end > 2 * len(text),
            any(b <= start and i != index for _, b, i in spans),
            any(a >= end and i != index for a, _, i in spans),
            "?" in left, "?" in right, "." in left, "." in right,
            _CANCEL.search(before), _CANCEL.search(after),
            _SELECT.search(before), _SELECT.search(after), _FIELD.search(before),
            re.search(r"\d", left[-7:] + right[:7]), end - start <= 3,
        )
        yield index, tuple(int(bool(flag)) for flag in flags)


def probability(model: dict, vector: tuple[int, ...]) -> float:
    """Small data-only inference format. No unpickling and no model-supplied code."""
    state = model["state"]
    if model["algorithm"] == "DecisionTreeClassifier":
        node = 0
        for _ in range(model["parameters"]["max_depth"] + 1):
            item = state["nodes"][node]
            if "probability" in item:
                return item["probability"]
            node = item["right" if vector[item["feature"]] else "left"]
        raise ValueError("invalid tree depth")
    if model["algorithm"] != "BernoulliNB":
        raise ValueError("unsupported frozen classifier")
    log_joint = []
    for prior, weights in zip(state["log_prior"], state["log_probability"], strict=True):
        log_joint.append(prior + sum(w if flag else math.log1p(-math.exp(w))
                                     for w, flag in zip(weights, vector, strict=True)))
    return 1.0 / (1.0 + math.exp(log_joint[0] - log_joint[1]))


def _winners(model: dict, question: dict, rows: list[dict], field: str) -> list[int]:
    votes = {}
    for index, features in candidates(question, rows, field):
        votes[index] = max(votes.get(index, 0.0), probability(model, features))
    best = max(votes.values(), default=0.0)
    if best <= 0.5:
        return []
    return [i for i, p in votes.items() if math.isclose(p, best, rel_tol=0.0, abs_tol=1e-12)]


def predict(model: dict, question: dict, rows: list[dict]) -> dict:
    """Identical deterministic decoder for both classifiers."""
    codes, labels = (_winners(model, question, rows, field) for field in ("id", "label"))
    result = {"id": question["id"], "status": "unknown", "value": None, "unit": None, "citations": []}
    if len(codes) > 1 or len(labels) > 1:
        result["status"] = "abstain"
    elif codes and labels:
        a, b = rows[codes[0]], rows[labels[0]]
        if a == b:
            result.update(status="answer", value=a["value"], unit=a["unit"], citations=[a["id"]])
        else:
            result.update(status="conflict", citations=[a["id"], b["id"]])
    return result


def load_model(name: str) -> dict:
    if name not in ("bayes", "tree"):
        raise ValueError("choose bayes or tree")
    data = (MODELS / (name + ".json")).read_bytes()
    model = object_from(data.decode(), name)
    if (model["schema"] != "veritas-mentions-v1" or model["features"] != list(FEATURES)
            or encoded(model) + b"\n" != data):
        raise ValueError("unexpected model format")
    return model


def run(packet: Requests, model: dict, exposure: str) -> Submission:
    identities = (MODELS / "training-ids.txt").read_bytes()
    if digest(identities) != model["training"]["ids_sha256"]:
        raise ValueError("development request IDs differ from the training record")
    trained = set(identities.decode("ascii").splitlines())
    if any(request["id"] in trained for request in packet.records):
        exposure = "trained"
    system = {
        "kind": "classifier", "provider": "Veritas", "model": model["algorithm"],
        "revision": digest(encoded(model) + b"\n"), "interface": "literal mentions v1",
        "date": datetime.now(timezone.utc).date().isoformat(), "conditions": CONDITIONS,
        "exposure": exposure, "parameters": model["parameters"],
    }
    replies = []
    for request in packet.records:
        question, rows = unpack(request)
        raw = encoded(predict(model, question, rows)).decode()
        replies.append({"id": request["id"], "prompt_sha256": request["prompt_sha256"],
                        "outcome": "response", "output": raw})
    return Submission.create(packet, system, replies)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, choices=("bayes", "tree"))
    parser.add_argument("--packet", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--exposure", default="unknown", choices=("unknown", "trained", "public", "unseen"),
                        help="declare the model's exposure to these cases before evaluation")
    args = parser.parse_args()
    try:
        if args.out.resolve().is_relative_to(args.packet.resolve()):
            raise ValueError("choose a destination outside the packet")
        packet = Requests.load(args.packet)
        model = load_model(args.model)
        with _new_output(args.out) as folder:
            result = run(packet, model, args.exposure)
            result.write(folder)
        print(f"{model['algorithm']} wrote {len(result.responses)} responses to {args.out}.")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
