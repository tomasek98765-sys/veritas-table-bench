"""Small conditional language models with row attention and a dynamic copy vocabulary.

Only the standard library and NumPy. This module receives one prompt at a time.
It has no dependency on the evaluator, reference data, training code or study design.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import blake2b
import io
import json
import re

import numpy as np


def literal(text: str) -> str:
    return json.dumps(text, ensure_ascii=False)


# Lexical vocabulary of the development responses. The request and every
# quoted cell form a dynamic vocabulary, scored afresh at every time step.
END = "<end>"
VOCAB = (END, "<request>", ",", ":", "[", "]", "{", "}", "null") + tuple(
    literal(x) for x in ("answer", "citations", "conflict", "id", "status", "unit", "unknown", "value")
)
FIELDS = ("id", "label", "value", "unit")
STATIC, F = len(VOCAB), len(FIELDS)
START = STATIC + F
WINDOW, LIMIT = 6, 64
EMBED, MEMORY, CONTEXT, STATE, KEY = 16, 32, 32, 48, 16
NEAR, GLOBAL = 48, 64
FEATURES = 2 * (12 + NEAR)
WORD = re.compile(r"\w+(?:[-.]\w+)*|[^\w\s]")
TERMINAL = re.compile(r"(?<!\d)[.!?](?=\s|$)")


def _bag(target: np.ndarray, words: list[str], scale: float) -> None:
    """Fixed, signed feature hashing. No dictionary from the evaluation set."""
    for word in words:
        value = int.from_bytes(blake2b(word.casefold().encode(), digest_size=4).digest(), "big")
        target[(value >> 1) % target.size] += scale if value & 1 else -scale


def _lexical(text: str, term: str, ignore_case: bool) -> tuple[np.ndarray, list[tuple[int, int]]]:
    """Overlaps and neighborhoods for one cell. Retain competing and nested spans."""
    words = WORD.findall(term)
    flags = re.IGNORECASE if ignore_case else 0
    pattern = r"(?<!\w)" + r"\s+".join(map(re.escape, term.split())) + r"(?!\w)"
    spans = [m.span() for m in re.finditer(pattern, text, flags)]
    x = np.zeros(12 + NEAR)
    if words:
        parts = [w.casefold() for w in words]
        seen = {w.casefold() for w in WORD.findall(text)}
        x[0] = 0.35 * sum(w in seen for w in parts) / len(parts)
    for left, right in spans:
        before, after = text[:left], text[right:]
        x[1:11] += (
            1.0, left / len(text), 1 - right / len(text), min(1, len(words) / 3),
            bool(TERMINAL.search(before)), bool(TERMINAL.search(after)),
            before.endswith(("“", "„", '"')), after.startswith(("”", "“", '"')),
            before.endswith("("), after.startswith(")"),
        )
        around = (["L" + s for s in WORD.findall(before)[-4:]]
                  + ["R" + s for s in WORD.findall(after)[:4]])
        _bag(x[12:], around, 0.18)
    return x, spans


def _channel(text: str, terms: list[str], ignore_case: bool) -> np.ndarray:
    features, spans = zip(*(_lexical(text, term, ignore_case) for term in terms), strict=True)
    all_spans = [span for matches in spans for span in matches]
    for vec, matches in zip(features, spans, strict=True):
        vec[11] = sum(any(i <= a and b <= j and j - i > b - a for i, j in all_spans)
                      for a, b in matches)
    return np.stack(features)


@dataclass(frozen=True)
class Source:
    rows: np.ndarray
    context: np.ndarray
    symbols: tuple[str, ...]

    @classmethod
    def read(cls, prompt: str) -> Source:
        instructions, document = prompt.removesuffix("\n").rsplit("\n", 1)
        data = json.loads(document)
        question, = data["questions"]
        rows, text = data["rows"], question["question"]
        row_features = np.concatenate([
            _channel(text, [r["id"] for r in rows], False),
            _channel(text, [r["label"] for r in rows], True),
        ], axis=1)
        context = np.zeros(GLOBAL)
        _bag(context, WORD.findall(instructions), 0.003)
        _bag(context, WORD.findall(text), 0.06)
        symbols = (END, literal(question["id"]), *VOCAB[2:],
                   *(literal(r[f]) for f in FIELDS for r in rows))
        return cls(row_features, context, symbols)

    def feed(self, word: str) -> int:
        """Input embedding index for a generated surface token."""
        i = self.symbols.index(word)
        return i if i < STATIC else STATIC + (i - STATIC) // len(self.rows)

    def history(self, recent: list[str]) -> np.ndarray:
        """A soft coverage feature, with learned coefficients and no copy mask."""
        cells = np.array(self.symbols[STATIC:], dtype=object).reshape(F, -1)
        return np.isin(cells, recent[-WINDOW:]).any(axis=0).astype(float)

    def choose(self, logits: np.ndarray) -> str:
        # Marginalize cells that spell the same token, just as in training.
        mass: dict[str, float] = {}
        for word, p in zip(self.symbols, np.exp(logits - logits.max()), strict=True):
            mass[word] = mass.get(word, 0.0) + float(p)
        return max(mass, key=mass.get)


def initialized(kind: str, seed: int) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)

    def matrix(n, m):
        return rng.normal(0.0, (2 / (n + m)) ** 0.5, (n, m))

    weights = {
        "encoder": matrix(FEATURES, MEMORY),
        "pool": matrix(MEMORY + GLOBAL, CONTEXT),
        "offset": np.zeros(CONTEXT),
        "key": matrix(MEMORY, KEY),
        "embed": matrix(START + 1, EMBED),
        "readout": matrix(STATE, STATIC + F),
        "bias": np.zeros(STATIC + F),
        "query": matrix(STATE, KEY * F),
        "coverage": np.zeros(F),
    }
    if kind == "window":
        weights.update(window=matrix(CONTEXT + EMBED * WINDOW, STATE), intercept=np.zeros(STATE))
    elif kind == "gru":
        size = CONTEXT + EMBED + STATE
        weights.update(gates=matrix(size, 2 * STATE), gate_bias=np.zeros(2 * STATE),
                       candidate=matrix(size, STATE), intercept=np.zeros(STATE))
    else:
        raise ValueError("unknown decoder")
    return weights


def load_weights(blob: bytes, kind: str) -> dict[str, np.ndarray]:
    expected = initialized(kind, 0)
    with np.load(io.BytesIO(blob), allow_pickle=False) as arrays:
        if sorted(arrays.files) != sorted(expected):
            raise ValueError("unexpected tensors")
        parameters = {name: arrays[name] for name in expected}
    for name, arr in parameters.items():
        if arr.shape != expected[name].shape or arr.dtype != np.float64 or not np.isfinite(arr).all():
            raise ValueError(f"invalid tensor {name}")
        arr.flags.writeable = False
    return parameters


def encode(w, x, background):
    # The pool is permutation invariant. Row keys retain the association to
    # every individual source cell, including cells absent from the question.
    memory = np.tanh(x @ w["encoder"])
    pooled = np.concatenate((memory.sum(axis=1), background), axis=-1)
    cond = np.tanh(pooled @ w["pool"] + w["offset"])
    return cond, memory @ w["key"], (memory, pooled)


def gru_step(w, current, previous):
    combined = np.concatenate((current, previous), axis=-1)
    raw = combined @ w["gates"] + w["gate_bias"]
    reset, update = np.split(0.5 * (1 + np.tanh(raw / 2)), 2, axis=-1)
    gated = np.concatenate((current, reset * previous), axis=-1)
    candidate = np.tanh(gated @ w["candidate"] + w["intercept"])
    state = update * previous + (1 - update) * candidate
    return state, (combined, reset, update, gated, candidate, previous)


def decode(w, cond, inputs):
    """Teacher-forced states, also used to check incremental generation."""
    b, t = inputs.shape
    context = np.broadcast_to(cond[:, None], (b, t, CONTEXT))
    if "window" in w:
        padded = np.pad(inputs, ((0, 0), (WINDOW - 1, 0)), constant_values=START)
        windows = np.lib.stride_tricks.sliding_window_view(padded, WINDOW, axis=1)
        joined = np.concatenate((context, w["embed"][windows].reshape(b, t, -1)), axis=2)
        return np.tanh(joined @ w["window"] + w["intercept"]), (joined, windows)
    state, states, cache = np.zeros((b, STATE)), [], []
    sequence = np.concatenate((context, w["embed"][inputs]), axis=-1)
    for step in range(t):
        state, saved = gru_step(w, sequence[:, step], state)
        states.append(state)
        cache.append(saved)
    return np.stack(states, axis=1), cache


def scores(w, states, keys, history):
    """Join fixed-word and attention-copy logits in one unmasked vocabulary."""
    b, t, _ = states.shape
    fixed = states @ w["readout"] + w["bias"]
    queries = (states @ w["query"]).reshape(b, t * F, KEY)
    relevance = (queries @ keys.swapaxes(1, 2) / KEY ** 0.5).reshape(b, t, F, -1)
    repeated = w["coverage"][None, None, :, None] * history[:, :, None, :]
    copy = fixed[:, :, STATIC:, None] + relevance + repeated
    return np.concatenate((fixed[:, :, :STATIC], copy.reshape(b, t, -1)), axis=-1), queries


def generate(w, prompt: str) -> str:
    """Greedy conditional language generation. No reference lookup or repairs."""
    source = Source.read(prompt)
    context, keys, _ = encode(w, source.rows[None], source.context[None])
    previous = [START] * WINDOW
    emitted: list[str] = []
    state = np.zeros((1, STATE))
    for _ in range(LIMIT):
        if "window" in w:
            step = np.concatenate((context, w["embed"][previous[-WINDOW:]].reshape(1, -1)), axis=1)
            state = np.tanh(step @ w["window"] + w["intercept"])
        else:
            step = np.concatenate((context, w["embed"][[previous[-1]]]), axis=1)
            state, _ = gru_step(w, step, state)
        logits, _ = scores(w, state[:, None], keys, source.history(emitted)[None, None])
        word = source.choose(logits[0, 0])
        if word == END:
            break
        emitted.append(word)
        previous.append(source.feed(word))
    return "".join(emitted)
