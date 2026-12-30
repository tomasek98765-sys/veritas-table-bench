"""Render the reviewed local guides. Accept only their limited Markdown conventions."""

from html import escape
import re

from .audit_citations import require
from .collection_page import shell, localize

GUIDES = ("citations", "operator", "assignments")
TOPICS = {
    "plans.md", "assignment-design.md", "territories.md", "territories.cs.md",
    "submissions.md#choose-a-task", "submissions.md#describe-the-reader",
    "submissions.md#submit-for-review", "citation-audit-plan.md",
}
TOKENS = re.compile(r"`([^`\n]+)`|\*\*([^*\n]+)\*\*|\[([^\]\n]+)\]\(([^)\n]+)\)")


def inline(text, *, links=None):
    result = []
    pos = 0
    for match in TOKENS.finditer(text):
        result.append(escape(text[pos:match.start()]))
        code, strong, title, link = match.groups()
        if code:
            result.append("<code>" + escape(code) + "</code>")
        elif strong:
            result.append("<strong>" + escape(strong) + "</strong>")
        else:
            if links is not None and link in links:
                href = links[link]
                if href.endswith(".md"):
                    title += " (Markdown)"
            elif link in TOPICS:
                # In a browser a plain .md file cannot navigate to a Markdown heading.
                href = "../developer/docs/" + link.partition("#")[0]
                title += " (Markdown)"
            else:
                require(link in {name + suffix for name in GUIDES for suffix in (".md", ".cs.md")},
                        "unrecognized link in collection guide")
                href = link.removesuffix(".md") + ".html"
            result.append(f'<a href="{escape(href)}">{escape(title)}</a>')
        pos = match.end()
    result.append(escape(text[pos:]))
    return "".join(result)


def table(block, lang):
    def cells(line):
        require(line.startswith("| ") and line.endswith(" |"), "unsupported table syntax")
        return [item.strip() for item in line[1:-1].split("|")]

    headers, alignment, *rows = [cells(row) for row in block]
    require(all(re.fullmatch(r"---:?", marker) for marker in alignment) and rows
            and all(len(row) == len(headers) for row in (alignment, *rows)), "invalid guide table")
    label = localize(lang)("Results table", "Tabulka výsledků")
    parts = [f'<div class="scroll" tabindex="0" role="region" aria-label="{label}">',
             "<table><thead><tr>"]
    parts.extend(f'<th scope="col">{inline(cell)}</th>' for cell in headers)
    parts.append("</tr></thead><tbody>")
    for row in rows:
        parts.append(f'<tr><th scope="row">{inline(row[0])}</th>')
        parts.extend(f"<td>{inline(cell)}</td>" for cell in row[1:])
        parts.append("</tr>")
    return "".join(parts) + "</tbody></table></div>"


def render(name, lang, source, *, links=None):
    tr = localize(lang)
    require(name in GUIDES or (links is not None and name in ("fresh-study", "batch-responses", "agreement", "omission", "filters", "key-review", "queue", "value-probe", "paired-review", "overlap", "lab", "returns", "compatibility", "review")),
            "unexpected collection guide")
    lines = source.decode("utf-8").splitlines()
    require(lines and lines[0].startswith("# "), "missing guide title")
    title = lines[0][2:]
    paragraph = []
    content = ['<article class="paper">']
    start = tr("index.html", "index.cs.html")
    back = tr("Back to the collection", "Zpět na úvod")
    content.append(f'<p><a href="../{start}">← {back}</a></p>')
    content.append(f"<h1>{escape(title)}</h1>")
    i = 1
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line:
            continue
        if line.startswith("~~~"):
            require(line in ("~~~python", "~~~sh", "~~~csv"), "unsupported guide code block")
            end = lines.index("~~~", i)
            body = "\n".join(lines[i:end])
            content.append(f'<pre><code>{escape(body)}</code></pre>')
            i = end + 1
            continue
        if line.startswith("##"):
            prefix, heading = line.split(" ", 1)
            require(prefix in ("##", "###"), "unsupported guide heading")
            h = f"h{len(prefix)}"
            content.append(f"<{h}>{inline(heading, links=links)}</{h}>")
            continue
        if line.startswith("|"):
            end = i
            while end < len(lines) and lines[end].startswith("|"):
                end += 1
            content.append(table(lines[i - 1:end], lang))
            i = end
            continue
        if re.match(r"(?:-|\d+\.) ", line):
            tag = "ul" if line.startswith("-") else "ol"
            start_at = int(line.partition(".")[0]) if tag == "ol" else 1
            content.append(f'<ol start="{start_at}">' if start_at > 1 else f"<{tag}>")
            i -= 1
            while i < len(lines) and lines[i]:
                marker, body = lines[i].split(" ", 1)
                require(marker == "-" if tag == "ul" else bool(re.fullmatch(r"\d+\.", marker)),
                        "unsupported list syntax")
                content.append(f"<li>{inline(body, links=links)}</li>")
                i += 1
            content.append(f"</{tag}>")
            continue
        require(not line.startswith(("#", ">", " ")), "unsupported guide syntax")
        paragraph.clear()
        paragraph.append(line)
        while i < len(lines) and lines[i]:
            paragraph.append(lines[i])
            i += 1
        content.append("<p>" + inline(" ".join(paragraph), links=links) + "</p>")
    content.append("</article>")
    return shell(lang, title, "\n".join(content), guide=name, research=links is not None)
