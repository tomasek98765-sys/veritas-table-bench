"""Single-turn test of the actual guided prompts. Use only in an empty reader folder."""
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import sys


def stamp():
    return datetime.now(timezone.utc).isoformat()


def serialize(obj):
    return json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n"


def append(target, obj):
    with target.open("a", encoding="ascii", newline="") as stream:
        stream.write(serialize(obj))
        stream.flush()
        os.fsync(stream.fileno())


def main(reader, step, weights):
    if (not sys.flags.isolated or Path(__file__).resolve().parent != Path.cwd()
            or reader not in ("A", "B") or step not in ("inspect", "record")):
        raise ValueError("use python -IB collect.py inside the new reader folder")
    sys.path.insert(0, str(Path.cwd()))
    import local_reader as cpu
    import constrained as fixed
    from llama_cpp import LlamaGrammar
    plan = json.loads(Path("plan.json").read_bytes())
    spec = plan["models"][reader]
    work = Path("requests.jsonl").read_bytes()
    records = [json.loads(s) for s in work.splitlines()]
    if (sha256(work).hexdigest() != plan["flat"] or len(records) != 24
            or len({r["id"] for r in records}) != len(records)
            or any(set(r) != {"id", "prompt_sha256", "prompt"} or
                   sha256(r["prompt"].encode()).hexdigest() != r["prompt_sha256"] for r in records)):
        raise ValueError("wrong or damaged packet")
    if cpu.file_sha256(Path(weights)) != spec["digest"]:
        raise ValueError("wrong weights")
    for name, wanted in plan["adapter"].items():
        if cpu.file_sha256(Path(Path(name).name)) != wanted:
            raise ValueError("collector changed")
    receipt = dict(reader=reader, name=spec["name"], weights_sha256=spec["digest"],
                   requests_sha256=plan["flat"], runtime_sha256=cpu.runtime_identity(),
                   runtime=cpu.RUNTIME, python=platform.python_version(), machine=platform.machine(),
                   collector_sha256=cpu.file_sha256(Path(__file__)))
    inspection = Path("inspection.json")
    target = Path("journal.jsonl")
    if step == "inspect":
        with closing(cpu.open_local(Path(weights))) as model:
            fixed.inspect_model(model, records)
        with inspection.open("x", encoding="ascii", newline="") as stream:
            stream.write(serialize(dict(receipt=receipt, inspected=stamp())))
        print("Checked all prompts without inference", reader, receipt["runtime_sha256"])
        return
    if json.loads(inspection.read_bytes())["receipt"] != receipt:
        raise ValueError("inspection changed")
    target.touch(exist_ok=False)
    for index, row in enumerate(records, 1):
        info = dict(reader=reader, position=index, id=row["id"], prompt_sha256=row["prompt_sha256"])
        append(target, dict(info, stage="start", time=stamp()))
        grammar = LlamaGrammar.from_string(fixed.GRAMMAR.read_text(encoding="utf-8"), verbose=False)
        with closing(cpu.open_local(Path(weights))) as model:
            output = fixed.one(model, row["prompt"], grammar)
        append(target, dict(info, stage="response", output=output, time=stamp()))
        print("Recorded", reader, index, "of", len(records), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
