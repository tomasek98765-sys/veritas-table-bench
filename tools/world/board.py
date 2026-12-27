"""Reduce archived paired studies to a small, read-only view for GitHub Pages."""
from __future__ import annotations

import json

from veritas.protocol import digest, read_file
from veritas.submission import check_conditions
from .portable import ROOT

# The order here is editorial. Never sort different tasks or decoding methods by score.
GROUPS = ("constrained", "matched", "gguf", "districts", "signal48")
ARCHIVE = "6c6c81e4de2cff9c0d417a120299240e45301e7f"
SIZE_ARCHIVE = "febfcdfa1c05a364fe983630f5f2ba69c2ee95bc"
PACKETS = {
    "Districts-576": (576, "2c90e7786511d4c7ff10a3f9c084102be0b5e2266798ef3ebb77bef6c013efdf",
                      "b240bf9a4ade85df36586e03fe4099f1ba4b934e751b0d4a614ab77aaff2e703"),
    "Signal-48": (48, "cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f",
                  "f74cf26ba2e1d7914c065bbfcc05a284127339667d19d8fe1cdaf2942f617efe"),
}
PLANS = {
    "matched": "a6a5bd40e639721fc00f23ea8cad1a7f4c12a90c6b1eb5b88c9fd602e7bf8739",
    "districts": "a0485d548356909ad7fbb3bc14476420f110b1a199450a73bb87a0e858dba998",
    "signal48": "5f07464d125af7cfe215fa63337e82daf0b9aa3d3128a9b02851c68f46ab78a2",
    "gguf": "401d87fab38501000c5652942a34b47b6f15dded8495fdf974b804112791f703",
    "constrained": "767d9fb534e872202aef2b37b519a31e348f68a383cf9f1fd64f26b99d8a4a4a",
}
SIZES = (("small", "qwen2.5-0.5b-instruct-q8_0.gguf", "Qwen2.5-0.5B Q8_0"),
         ("large", "qwen2.5-1.5b-instruct-q8_0.gguf", "Qwen2.5-1.5B Q8_0"))
SMALL = (("window", "Window 6 conditional LM", "Window 6"), ("gru", "GRU conditional LM", "GRU"))
GGUF = (("qwen", "Qwen3-1.7B-Q8_0.gguf", "Qwen3-1.7B Q8_0"),
        ("smol", "SmolLM3-Q4_K_M.gguf", "SmolLM3-3B Q4_K_M"))


def fraction(n: int, total: int) -> list[int]:
    if type(n) is not int or type(total) is not int or not (0 <= n <= total and total > 0):
        raise ValueError("invalid study count")
    return [n, total]


def group(name: str, report: dict) -> dict:
    task = "Districts-576" if name == "districts" else "Signal-48"
    total, packet, references = PACKETS[task]
    if (report["schema"] != "veritas-study-results-v1" or report["protocol"] != "veritas-single-turn-v1"
            or report["requests_sha256"] != packet or report["references_sha256"] != references
            or report["plan"]["sha256"] != PLANS[name] or report["plan"]["expected_digest_supplied"] is not True):
        raise ValueError(f"{name} requires its pinned packet, references and plan")
    systems = [r["manifest"]["system"] for r in report["runs"]]
    check_conditions(systems, require_known=True)
    paired = {"constrained": GGUF, "gguf": GGUF, "matched": SIZES}.get(name, SMALL)
    models = []
    for (folder, model, label), run in zip(paired, report["runs"], strict=True):
        manifest = run["manifest"]
        system = manifest["system"]
        if (system["model"] != model or manifest["requests_sha256"] != packet or manifest["count"] != total
                or system["date"] != systems[0]["date"] or system["conditions"] != {
                    "attempts": 1, "fresh_context": True, "edited": False, "tools": False,
                    "extra_instructions": False}):
            raise ValueError(f"{name} requires the recorded first attempts for both systems")
        source = None
        if name != "gguf":
            path = f"experiments/{name}/original/{folder}/"
            source = path + "responses.jsonl"
            if (json.loads(read_file(ROOT / path / "run.json")) != manifest
                    or digest(read_file(ROOT / source)) != manifest["responses_sha256"]):
                raise ValueError(f"{name} has a different manifest or original replies")
        counts, langs = run["counts"], run["by_language"]
        if (counts["total"] != total or set(langs) != {"cs", "en"}
                or any(2 * loc["total"] != total for loc in langs.values())
                or any(sum(loc[k] for loc in langs.values()) != n for k, n in counts.items())
                or counts["passed"] + counts["invalid"] > total):
            raise ValueError(f"{name} has inconsistent denominators or language counts")
        values = {code: fraction(lang["passed"], lang["total"]) for code, lang in langs.items()}
        values.update(exact=fraction(counts["passed"], total), invalid=fraction(counts["invalid"], total),
                      grounded=fraction(counts["grounded_decision"], counts["citation_cases"]),
                      unsupported=fraction(counts["unsupported_number"],
                                           counts["unknown_total"] + counts["conflict_total"]))
        # An entirely unparseable run cannot demonstrate reliable evidence or safe abstention.
        if counts["invalid"] == total:
            values.update(grounded=None, unsupported=None)
        models.append(dict(model=label, source=source, values=values))
    return dict(name=name, task=task, date=systems[0]["date"], models=models)


def studies() -> list[dict]:
    result = []
    for name in GROUPS:
        path = f"experiments/{name}/results/" + ("signal.json" if name == "gguf" else "study.json")
        data = group(name, json.loads(read_file(ROOT / path)))
        data["commit"] = SIZE_ARCHIVE if name == "matched" else ARCHIVE
        data["report"] = path
        if name in ("constrained", "matched"):
            data["cases"] = f"experiments/{name}/results/CASES.md"
        result.append(data)
    return result
