"""Immutable identities of the two saved fits. No imports from training or scoring."""

from hashlib import sha256

SOURCE = "3a21ddae29d7f1ecbe2e8225949983f004a0d3330f26ebe5e8984f4ea13fc67c"
READERS = ("window", "gru")
WEIGHTS = {
    "window": "d176f5016fdd9942512fead6e913310c273626799ee36b618db2bb7bb0482b41",
    "gru": "eded2159b55bbb9543ab2d629e1898f79d6d8ebe10a91654b3684ff0cc316864",
}


def check(kind: str, code: bytes, weights: bytes):
    if sha256(code).hexdigest() != SOURCE or sha256(weights).hexdigest() != WEIGHTS[kind]:
        raise ValueError("changed model source or weights")


def declaration(kind: str) -> dict:
    return {
        "provider": "Veritas local research",
        "model": {"window": "Window 6 conditional LM", "gru": "GRU conditional LM"}[kind],
        "revision": "sha256=" + WEIGHTS[kind],
        "interface": "Veritas NumPy single prompt v1", "kind": "generative", "exposure": "unseen",
        "conditions": dict(fresh_context=True, attempts=1, tools=False, extra_instructions=False, edited=False),
        "parameters": dict(temperature=0, top_p=1, max_output_tokens=64, seed="not-applicable",
                           reasoning_effort="not-applicable", decoding="greedy", precision="float64",
                           model_source_sha256=SOURCE, numpy="2.3.5", threads=1),
    }
