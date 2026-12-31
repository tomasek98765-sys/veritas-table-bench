"""Validate every local anchor and embedded task download in the complete collection."""

from base64 import b64decode
from html.parser import HTMLParser
from posixpath import dirname, join, normpath
from urllib.parse import unquote, urlsplit

from .audit_citations import require
from .collection_guides import GUIDES


REVIEW_EXAMPLE = "?guide=anchor&table=ferries&reader=qwen25-05&set=en&case=f08#"


class Navigation(HTMLParser):
    def __init__(self, html: bytes):
        super().__init__()
        self.ids = set()
        self.links = []
        self.scripts = 0
        self.lang = ""
        self.feed(html.decode())
        self.close()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "html":
            self.lang = attrs.get("lang")
        if "id" in attrs:
            require(attrs["id"] not in self.ids, f"duplicate page ID {attrs['id']}")
            self.ids.add(attrs["id"])
        if "href" in attrs:
            require(tag == "a", "only anchors can carry links")
            # A bare HTML download attribute has a None value in HTMLParser.
            # Keep it distinct from a link with no download attribute.
            download = (attrs["download"] or "") if "download" in attrs else None
            self.links.append((attrs["href"], download))
        if tag == "script":
            self.scripts += 1
        for key in ("src", "srcset", "action", "formaction"):
            require(key not in attrs, f"unexpected external resource attribute {key}")


def check(files, *, more_guides=(), extra_pages=(), citations=None):
    expected = {"index.html": "en", "index.cs.html": "cs"}
    for name in (*GUIDES, *more_guides):
        expected[f"guides/{name}.html"] = "en"
        expected[f"guides/{name}.cs.html"] = "cs"
    targets = set(expected) | {"audit/review.html"} | set(extra_pages)
    targets.update(name for name in files if name.startswith("explore/") and name.endswith(".html"))
    pages = {name: Navigation(files[name]) for name in sorted(targets)}
    local = fragments = embedded = 0
    for name, page in pages.items():
        if name in expected:
            require(page.lang == expected[name] and not page.scripts and "main" in page.ids,
                    f"wrong language, script or missing landmark in {name}")
        for href, download in page.links:
            require(type(href) is str and bool(href), f"empty link in {name}")
            if citations and href in citations.get(name, ()) and href.startswith("https://"):
                require(download is None, "a source citation cannot be a download control")
                continue
            if href.startswith("data:"):
                head, sep, payload = href.partition(",")
                require(name.startswith("explore/") and sep and head.endswith(";base64")
                        and download and "/" not in download and download.endswith(".zip"),
                        "unexpected data link")
                require(files.get("explore/reader-tasks/" + download) == b64decode(payload, validate=True),
                        f"embedded ZIP differs from {download}")
                embedded += 1
                continue
            dest = urlsplit(href)
            path = unquote(dest.path)
            require(not (dest.scheme or dest.netloc or path.startswith("/") or "\\" in path),
                    f"non-local link in {name}")
            if dest.query:
                # Exact shortcuts only. A case in the review guide always uses the English question.
                home = {"index.html": "en", "index.cs.html": "cs"}.get(name)
                guide = {"guides/review.html": "en", "guides/review.cs.html": "cs"}.get(name)
                allowed = {f"languages/Veritas-Languages.html?evidence=p01#{home}",
                           f"languages/Veritas-Languages.html?evidence=p02&view=compare#{home}",
                           f"languages/Veritas-Languages.html?guide=trial#{home}",
                           f"languages/Veritas-Languages.html?guide=anchor&set={home}#{home}",
                           f"languages/Veritas-Languages.html?guide=places&set={home}#{home}"} if home else set()
                if guide:
                    allowed.add("../languages/Veritas-Languages.html" + REVIEW_EXAMPLE + guide)
                require(download is None and href in allowed, f"unexpected guide link in {name}")
            target = normpath(join(dirname(name), path)) if path else name
            require(target in files and not target.startswith("../"), f"missing link from {name} to {target}")
            local += 1
            if dest.fragment:
                require(target in pages and unquote(dest.fragment) in pages[target].ids,
                        f"missing fragment in {target}")
                fragments += 1
    return len(pages), local, fragments, embedded
