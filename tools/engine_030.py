"""Verify the frozen 0.3.0 study implementation independently of the toolkit version.

The reviewed changes cover version labels, dashboard layout and entry links, report
compatibility and platform-independent JUnit serialization. Restore the original sources for
comparison and for packaging the frozen reader.
"""

from __future__ import annotations

from veritas import CLASSIC_VERSION, STUDY_VERSION, __version__
from veritas.protocol import digest

OPERATOR_SHA = {
    "veritas/__init__.py": "0dd7525bc379b5116efb274517a8425d893a92ac81bac6de3b25ae7450c516cd",
    "veritas/reader.py": "228a98bd372a08c34c1dcb2bda01be122aa17a6a6719a5cb5238032469c340e5",
    "tools/assigned_reader.py": "ac469b27374f4e10528386ca937a7eda61e424b4896dfc9c9bb3dbba6a2aa1cc",
    "tools/assigned_example.py": "428132bfe76041e068fa5321b6157249d40a399fba88af28a4508d5370a5e36f",
}
STUDY_MODULES = frozenset(f"veritas/{name}.py" for name in
                          ("reader", "study", "study_plan", "study_metrics", "study_explain", "wordings"))
XML_OUTPUTS = {
    "veritas/junit.py": (b"path", "f3d51b7ff7445ad532953c338a658845b50222dd64665c9e7197393825ffd42b"),
    "veritas/study_checks.py": (b'out / "junit.xml"', "e57dbaf209e49f4b9506770ae6b394bc8c6dcb2f33e97ff1758c4491da59823c"),
}
# These presentation changes open empty dialogs and wrap the dashboard header.
# Once removed, every asset must still match the pins and the frozen distribution.
START_LINKS = {
    "veritas/assets/report.css": (b""".head{flex-wrap:wrap}
@media(max-width:700px){
  .head{padding-block:6px;gap:6px}
  .brand em{display:block;font-size:13px;letter-spacing:0;line-height:1.15}
  #toolbar{gap:6px}
  .head .icon{padding-inline:7px}
}
""",
        "1764c5ff3fe7e8e3435c9154f59921211154cd545d2d34ad0f2a0fc93d01c984"),
    "veritas/assets/files.js": (b'''
// Offline start links open a blank dialog once. A fragment can never supply data or a path.
if (typeof location !== "undefined") {
  const entry = /^#(csv|saved)-(cs|en)$/.exec(location.hash);
  if (entry) {
    language(entry[2]);
    $(entry[1] === "csv" ? "openBuilder" : "openFiles").onclick();
  }
}
''', "980b06741c534b4abd6a78d1c42d49ce1b080028dba2ec08d026cb092c85c74e"),
    "veritas/assets/report.html": ('''  <noscript>
    <p lang="cs"><span id="csv-cs">Import CSV</span> a <span id="saved-cs">otevření výsledků</span> vyžadují JavaScript. Níže najdeš statický přehled.</p>
    <p lang="en"><span id="csv-en">CSV import</span> and <span id="saved-en">opening results</span> require JavaScript. A static summary follows.</p>
  </noscript>
'''.encode(), "cafa60dfa68c4e40714256a223c264c00a1c8e3bd5982962464c3b18db994674"),
}
VERSION_SPLIT = b'''
# The version field in study plans and sessions identifies the frozen study
# engine. Keep it separate from the distribution and interactive report version.
STUDY_VERSION = "0.3.0"
'''


# Studio ships alongside the original report and study engines. Only restore
# the precise version declarations when reconstructing their frozen sources.
_CLASSIC_PINS = {
    "veritas/__init__.py": "b6a4d2eb7f8c7864e5000e2c6816905fd5f53c0fc8772a9d5a1661884c14492c",
    "veritas/archive.py": "8e5397bc5fec7b89bbb86597d7d86e05b4417e1799a246d1e74bc2d461b93812",
    "veritas/report.py": "7f7c2ddb8526ed671cd709b7cbfb4c20775608404e27242abed667dd367cf75d",
}


def classic_member(path: str, data: bytes) -> bytes:
    if path not in _CLASSIC_PINS:
        return data
    if path == "veritas/__init__.py":
        version = f'__version__ = "{__version__}"\nCLASSIC_VERSION = '.encode("ascii")
        if data.count(version) != 1:
            raise ValueError("unexpected distribution version declaration")
        data = data.replace(version, b"__version__ = ")
    else:
        if data.count(b"CLASSIC_VERSION") != 2 or b"__version__" in data:
            raise ValueError("unexpected classic report references in " + path)
        data = data.replace(b"CLASSIC_VERSION", b"__version__")
    if digest(data) != _CLASSIC_PINS[path]:
        raise ValueError("different source for the 1.9.0 engine in " + path)
    return data


def original(path: str, data: bytes) -> bytes:
    data = classic_member(path, data)
    if (CLASSIC_VERSION, STUDY_VERSION) != ("1.9.0", "0.3.0"):
        raise ValueError("review the study engine before changing release versions")
    if path == "veritas/__init__.py":
        if not data.endswith(VERSION_SPLIT):
            raise ValueError("unexpected study version declaration")
        data = data.removesuffix(VERSION_SPLIT).replace(b'__version__ = "1.9.0"', b'__version__ = "0.3.0"')
    elif path == "veritas/archive.py":
        expected = b'    "0.3.0",\n    "0.4.0",\n    "0.5.0",\n    "0.6.0",\n    "0.7.0",\n    "0.8.0",\n    "0.9.0",\n    "1.0.0",\n    "1.1.0",\n    "1.2.0",\n    "1.3.0",\n    "1.4.0",\n    "1.5.0",\n    "1.6.0",\n    "1.7.0",\n    "1.8.0",\n    __version__,'
        if data.count(expected) != 1:
            raise ValueError("expected support for the previous report version")
        data = data.replace(expected, b"    __version__,")
    elif path in START_LINKS:
        addition, expected_sha = START_LINKS[path]
        if data.count(addition) != 1 or digest(data.replace(addition, b"")) != expected_sha:
            raise ValueError("unexpected changes to the dashboard in " + path)
        data = data.replace(addition, b"")
    elif path in XML_OUTPUTS:
        destination, expected_sha = XML_OUTPUTS[path]
        receiver = destination if destination == b"path" else b"(" + destination + b")"
        line = receiver + b'.write_bytes(ET.tostring(root, encoding="utf-8", xml_declaration=True))'
        original_line = b'ET.ElementTree(root).write(' + destination + b', encoding="utf-8", xml_declaration=True)'
        if data.count(line) != 1:
            raise ValueError("unexpected JUnit writer in " + path)
        data = data.replace(line, original_line)
        if digest(data) != expected_sha:
            raise ValueError("different source for the 0.3.0 JUnit writer in " + path)
    elif path in STUDY_MODULES or path in OPERATOR_SHA:
        if data.count(b"STUDY_VERSION") != 2:
            raise ValueError("unexpected study version fields in " + path)
        data = data.replace(b"STUDY_VERSION", b"__version__")
    if path in OPERATOR_SHA and digest(data) != OPERATOR_SHA[path]:
        raise ValueError("different source for the 0.3.0 operator in " + path)
    return data
