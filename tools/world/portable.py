"""Assemble the multilingual workspace from the same checked sources as the Python command."""
from __future__ import annotations

from pathlib import Path

from tools.engine_030 import classic_member
from tools.queue_app import archive
from veritas import CLASSIC_VERSION
from veritas.protocol import encoded, read_file
from veritas.world import LANGUAGES, PROTOCOL, REPORT, SCHEMA
from veritas.world.catalog import CATALOG
from veritas.world.robust import ALTERNATE
from veritas.world.reminders import REMINDERS
from veritas.world.engine import (CONVERT, MAX_CSV, MAX_OUTPUT, MAX_PACKET, MAX_ROWS, MAX_SAVE, MAX_TABLE,
                     SAMPLE)

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "tools/world"
PROGRAM = "Veritas-Languages.pyz"
PAGE = "Veritas-Languages.html"
MODULES = ("__init__", "data", "scoring", "batches", "ingest", "datasets", "baselines",
           "prompts", "packets", "protocol", "study_files", "submission", "report", "cli",
           "territories", "languages")
WORLD = ("__init__", "__main__", "catalog", "engine", "results", "columns", "guided", "robust", "indicators",
         "gate", "cli", "decision", "review", "diagnostics", "local", "local_run", "reminders", "trial", "trial_cli")


def program() -> bytes:
    paths = ["LICENSE"]
    paths.extend(f"veritas/{name}.py" for name in MODULES)
    paths.extend(f"veritas/world/{name}.py" for name in WORLD)
    paths.extend(f"veritas/world/languages/{code}.json" for code in LANGUAGES)
    parts = {path: classic_member(path, read_file(ROOT / path)) for path in paths}
    parts["__main__.py"] = b"from veritas.world.cli import main\nraise SystemExit(main())\n"
    return archive(parts)


def data() -> dict:
    return dict(version=CLASSIC_VERSION, codes=LANGUAGES, catalog=CATALOG, alternate=ALTERNATE, reminders=REMINDERS,
                protocol=PROTOCOL, schema=SCHEMA,
                reportSchema=REPORT, digits={chr(k): chr(v) for k, v in CONVERT.items()}, sample=SAMPLE,
                limits=dict(csv=MAX_CSV, rows=MAX_ROWS, table=MAX_TABLE, output=MAX_OUTPUT,
                            save=MAX_SAVE, packet=MAX_PACKET))


def script_data(value) -> str:
    return (encoded(value).decode().replace("<", "\\u003c").replace(">", "\\u003e")
            .replace("&", "\\u0026").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def label_script(catalog: dict) -> str:
    """Store the common keys once, keeping the visible translations verbatim and searchable."""
    keys = sorted(catalog["en"])
    if (set(catalog) != set(LANGUAGES) or any(set(row) != set(keys) for row in catalog.values())
            or not all(type(v) is str for row in catalog.values() for v in row.values())):
        raise ValueError("inconsistent translation catalog")
    values = {code: [row[k] for k in keys] for code, row in catalog.items()}
    return """(()=>{
  const [keys,labels]=""" + script_data([keys, values]) + """;
  for(const [code,row] of Object.entries(labels))
    labels[code]=Object.fromEntries(keys.map((k,i)=>[k,row[i]]));
  return labels;
})()"""


def checksums() -> str:
    """A local SHA-256 provider for file viewers with JavaScript but no Web Crypto.

    Wrap only the pinned CommonJS files. No module loader, code generation or global
    mutation happens on the user's device. Keep the third-party terms inside the HTML.
    """
    folder = HERE / "vendor"
    notice = read_file(ROOT / "LICENSE").decode() + "\n" + read_file(folder / "NOTICE.txt").decode()
    if "*/" in notice:
        raise ValueError("unexpected license text")
    modules = (
        ("assert", "assertion", "{}"),
        ("inherits", "inherits", "{}"),
        ("utils", "utils", "{'minimalistic-assert':assertion,inherits}"),
        ("common", "common", "{'minimalistic-assert':assertion,'./utils':utils}"),
        ("sha-common", "shaCommon", "{'../utils':utils}"),
        ("sha256", "sha256", "{'../utils':utils,'../common':common,'./common':shaCommon,"
                             "'minimalistic-assert':assertion}"),
    )
    parts = ["/*\n" + notice + "*/", """const WorldIntegrity=(()=>{
  if (globalThis.crypto?.subtle) return globalThis.crypto;
  function load(dependencies,body) {
    const mod={exports:{}};
    body(mod,mod.exports,k=>dependencies[k]);
    return mod.exports;
  }"""]
    for name, binding, deps in modules:
        parts.append(f"  const {binding}=load({deps},(module,exports,require)=>{{")
        parts.append(read_file(folder / (name + ".js")).decode())
        parts.append("  });")
    parts.append("""  const digest=async(algorithm,bytes)=>{
    if (algorithm!=="SHA-256" || !(bytes instanceof Uint8Array) || bytes.length>32*1024*1024)
      throw new Error("Unsupported checksum input");
    const state=sha256();
    for (let i=0;i<bytes.length;i+=16384) state.update(bytes.subarray(i,i+16384));
    return new Uint8Array(state.digest()).buffer;
  };
  return Object.freeze({subtle:Object.freeze({digest})});
})();""")
    return "\n".join(parts)


def core() -> str:
    assets = ROOT / "veritas/assets"
    sources = [read_file(assets / f"{name}.js").decode() for name in ("score", "csv")]
    sources.append(checksums())
    sources.append("const WorldBuild=((crypto)=>{\n" + read_file(assets / "build.js").decode()
                   + "\nreturn VeritasBuild;\n})(WorldIntegrity);")
    sources.append("const WorldData=" + script_data(data()) + ";\n")
    sources.extend(read_file(HERE / name).decode() for name in (
        "core.js", "columns.js", "robust.js", "trial.js", "guided.js", "decision.js"))
    return "\n".join(sources)
