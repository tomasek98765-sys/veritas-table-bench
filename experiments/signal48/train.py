"""Teacher-forced maximum likelihood on the frozen public development packet only."""

from __future__ import annotations

import argparse
import io
import json
from pathlib import Path
import re
import sys
from typing import NamedTuple

import numpy as np

from veritas.protocol import Study, digest, encoded, suites

from . import model as m

TASK = "ded007fe5c9e39127c08908213d554937d39b9f20ac76ef34fb0c80a20d477f5"
GOLD = "1a4fdce6b2d995b633240c7c8a4a962d703b1f0ddabd72e79fdc5aa9e18e2102"
TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|null|[{}\[\],:]')
SEED, ORDER = 19037, 5861
EPOCHS, BATCH = 40, 25
LR = 0.006


def examples() -> list[tuple[str, str]]:
    study = Study.create(suites("all"))
    if (study.packet.sha256, study.references_sha256) != (TASK, GOLD):
        raise ValueError("different development data")
    targets = {}
    for name, suite in study.collection.items():
        for answer in suite.gold:
            uid = study.ids[name, answer["id"]]
            record = {"id": uid, **{k: answer[k] for k in ("status", "citations", "value", "unit")}}
            targets[uid] = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
    return [(r["prompt"], targets[r["id"]]) for r in study.packet.records]


class Batch(NamedTuple):
    rows: np.ndarray
    background: np.ndarray
    inputs: np.ndarray
    history: np.ndarray
    available: np.ndarray
    targets: np.ndarray
    active: np.ndarray

    def take(self, positions) -> Batch:
        return Batch(*(value[positions] for value in self))


def prepare(pairs: list[tuple[str, str]]) -> Batch:
    """Map a word to all its valid source pointers. No oracle pointer labels."""
    sources = [m.Source.read(prompt) for prompt, _ in pairs]
    sequences = [TOKEN.findall(target) + [m.END] for _, target in pairs]
    b, t, r = len(sources), max(map(len, sequences)), max(len(s.rows) for s in sources)
    k = m.STATIC + m.F * r
    batch = Batch(np.zeros((b, r, m.FEATURES)), np.zeros((b, m.GLOBAL)),
                  np.full((b, t), m.START), np.zeros((b, t, r)),
                  np.zeros((b, 1, k), bool), np.zeros((b, t, k), bool), np.zeros((b, t)))
    for i, (source, sequence, pair) in enumerate(zip(sources, sequences, pairs, strict=True)):
        if "".join(sequence[:-1]) != pair[1]:
            raise ValueError("unsupported token")
        n = len(source.rows)
        batch.rows[i, :n] = source.rows
        batch.background[i] = source.context
        positions = np.r_[0:m.STATIC, (m.STATIC + np.arange(m.F)[:, None] * r + np.arange(n)).ravel()]
        batch.available[i, 0, positions] = True
        batch.active[i, :len(sequence)] = 1
        for t0, token in enumerate(sequence):
            if t0:
                batch.inputs[i, t0] = source.feed(sequence[t0 - 1])
            batch.history[i, t0, :n] = source.history(sequence[:t0])
            batch.targets[i, t0, positions] = np.asarray(source.symbols, dtype=object) == token
        # A padding step has zero weight. Give it a defined normalization.
        batch.targets[i, len(sequence):, 0] = True
    if not batch.targets.any(axis=-1).all():
        raise ValueError("development token outside the vocabulary")
    return batch


def _normalization(logits, support):
    masked = np.where(support, logits, -np.inf)
    shift = masked.max(axis=-1, keepdims=True)
    exp = np.exp(masked - shift)
    total = exp.sum(axis=-1, keepdims=True)
    return (np.log(total) + shift)[:, :, 0], exp / total


def _outer(a, b):
    return a.reshape(-1, a.shape[-1]).T @ b.reshape(-1, b.shape[-1])


def _gru_backward(w, g, batch, cache, dh):
    """Back-propagation through every generated position, including punctuation."""
    b, t = batch.inputs.shape
    dc = np.zeros((b, m.CONTEXT))
    carry = np.zeros((b, m.STATE))
    for j in reversed(range(t)):
        combined, reset, update, gated, candidate, previous = cache[j]
        grad = dh[:, j] + carry
        du = grad * (previous - candidate)
        da = grad * (1 - update) * (1 - candidate ** 2)
        g["candidate"] += gated.T @ da
        g["intercept"] += da.sum(axis=0)
        dx = da @ w["candidate"].T
        dr = dx[:, -m.STATE:] * previous
        gates = np.concatenate((dr * reset * (1 - reset), du * update * (1 - update)), axis=1)
        g["gates"] += combined.T @ gates
        g["gate_bias"] += gates.sum(axis=0)
        dz = gates @ w["gates"].T
        carry = grad * update + dz[:, -m.STATE:] + reset * dx[:, -m.STATE:]
        layer = dz[:, :-m.STATE] + dx[:, :-m.STATE]
        dc += layer[:, :m.CONTEXT]
        np.add.at(g["embed"], batch.inputs[:, j], layer[:, m.CONTEXT:])
    return dc


def loss(w, batch: Batch) -> tuple[float, dict[str, np.ndarray]]:
    cond, keys, (memory, pooled) = m.encode(w, batch.rows, batch.background)
    states, cache = m.decode(w, cond, batch.inputs)
    logits, queries = m.scores(w, states, keys, batch.history)
    norm, probabilities = _normalization(logits, batch.available)
    target_norm, compatible = _normalization(logits, batch.targets)
    weights = batch.active / batch.active.sum()
    cost = float(((norm - target_norm) * weights).sum())
    delta = (probabilities - compatible) * weights[:, :, None]

    b, t = batch.inputs.shape
    g = {name: np.zeros_like(arr) for name, arr in w.items()}
    copy = delta[:, :, m.STATIC:].reshape(b, t, m.F, -1)
    base = np.concatenate((delta[:, :, :m.STATIC], copy.sum(axis=-1)), axis=2)
    g["readout"] = _outer(states, base)
    g["bias"] = base.sum(axis=(0, 1))
    g["coverage"] = (copy * batch.history[:, :, None]).sum(axis=(0, 1, 3))
    attention = copy.reshape(b, t * m.F, -1) / m.KEY ** 0.5
    dq = (attention @ keys).reshape(b, t, m.F * m.KEY)
    dk = attention.swapaxes(1, 2) @ queries
    g["query"] = _outer(states, dq)
    g["key"] = _outer(memory, dk)
    dh = base @ w["readout"].T + dq @ w["query"].T
    if "window" in w:
        joined, windows = cache
        dx = dh * (1 - states ** 2)
        g["window"] = _outer(joined, dx)
        g["intercept"] = dx.sum(axis=(0, 1))
        layer = dx @ w["window"].T
        dc = layer[:, :, :m.CONTEXT].sum(axis=1)
        np.add.at(g["embed"], windows, layer[:, :, m.CONTEXT:].reshape(b, t, m.WINDOW, m.EMBED))
    else:
        dc = _gru_backward(w, g, batch, cache, dh)
    dp = dc * (1 - cond ** 2)
    g["pool"] = pooled.T @ dp
    g["offset"] = dp.sum(axis=0)
    dm = (dp @ w["pool"].T)[:, None, :m.MEMORY] + dk @ w["key"].T
    g["encoder"] = _outer(batch.rows, dm * (1 - memory ** 2))
    return cost, g


def fit(kind: str, data: Batch, epochs: int = EPOCHS):
    rng = np.random.default_rng(ORDER)
    w = m.initialized(kind, SEED)
    first = {name: np.zeros_like(p) for name, p in w.items()}
    second = {name: np.zeros_like(p) for name, p in w.items()}
    losses = []
    step = 0
    for epoch in range(epochs):
        total = 0
        order = rng.permutation(len(data.rows))
        for i in range(0, len(order), BATCH):
            batch = data.take(order[i:i + BATCH])
            cost, gradients = loss(w, batch)
            if not np.isfinite(cost):
                raise ArithmeticError("nonfinite loss")
            step += 1
            total += cost * len(batch.rows)
            for name, g in gradients.items():
                first[name] = 0.9 * first[name] + 0.1 * g
                second[name] = 0.999 * second[name] + 0.001 * g * g
                mu = first[name] / (1 - 0.9 ** step)
                var = second[name] / (1 - 0.999 ** step)
                w[name] -= LR * mu / (np.sqrt(var) + 1e-8)
        losses.append(total / len(order))
        if (epoch + 1) % 5 == 0 or not epoch:
            print(f"{kind}  epoch {epoch + 1:2d}  mean batch NLL {losses[-1]:.6f}", flush=True)
    return w, losses


def archive(w) -> bytes:
    out = io.BytesIO()
    np.savez(out, **w)
    return out.getvalue()


def train(folder: Path) -> None:
    pairs = examples()
    folder.mkdir(parents=True, exist_ok=False)
    data = prepare(pairs)
    info = dict(training_requests_sha256=TASK, development_references_sha256=GOLD,
                python=sys.version.split()[0], numpy=np.__version__, training_cases=len(pairs),
                epochs=EPOCHS, batch_size=BATCH, optimizer="Adam", learning_rate=LR,
                initialization_seed=SEED, shuffle_seed=ORDER, models={})
    for kind in ("window", "gru"):
        w, losses = fit(kind, data)
        raw = archive(w)
        check = m.load_weights(raw, kind)
        if any(not np.array_equal(w[name], check[name]) for name in w):
            raise ArithmeticError("weight roundtrip failed")
        (folder / (kind + ".npz")).write_bytes(raw)
        info["models"][kind] = dict(parameters=sum(v.size for v in w.values()), sha256=digest(raw),
                                     epoch_mean_batch_nll=losses)
    (folder / "training.json").write_bytes(encoded(info) + b"\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    train(ap.parse_args().out)
