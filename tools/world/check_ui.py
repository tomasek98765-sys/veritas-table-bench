"""Optional offline UI checks for a trusted local build. Never navigates to a live site."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import shutil
from struct import unpack
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

from veritas import CLASSIC_VERSION
from veritas.cli import _new_output
from veritas.protocol import digest, encoded, read_file
from veritas.world import LANGUAGES
from veritas.world.catalog import CATALOG, question
from veritas.world.engine import MAX_OUTPUT, SAMPLE, build, parse_csv
from veritas.world.results import practice, report, restore, rules, save
from .board import studies
from .recording import build as recordings
from .hosted import labels, single_cases
from .page import SUPPORT, interface, page, tutorial

LOCALE = interface()
ORIGIN = "https://veritas.invalid/"
LAYOUT = """() => {
  const width = document.documentElement.clientWidth;
  const cut = [...document.querySelectorAll('button,summary,h1,h2,h3,main,td,th,legend,.metric,.pill,.brand,.locale,.panel,footer')]
    .filter(x=>x.getClientRects().length && x.clientWidth>0 && x.scrollWidth>x.clientWidth+2)
    .map(x=>[x.id||x.className||x.tagName,x.scrollWidth,x.clientWidth]);
  return {page:[document.documentElement.scrollWidth,width],cut};
}"""


def require(v, label):
    if not v:
        raise ValueError(f"UI check failed: {label}")


def layout(tab, label):
    tab.evaluate("document.fonts.ready")
    result = tab.evaluate(LAYOUT)
    require(result["page"][0] <= result["page"][1] and not result["cut"], f"{label} {result}")


def shot(tab, out: Path, name: str):
    tab.evaluate("document.fonts.ready")
    tab.screenshot(path=str(out / (name + ".png")), full_page=True)


@contextmanager
def isolated(browser, data: bytes, *, secure=True, mobile=False, scripts=True, shortcut=""):
    size = {"width": 320, "height": 760} if mobile else {"width": 1320, "height": 880}
    ctx = browser.new_context(offline=True, java_script_enabled=scripts, viewport=size, locale="cs-CZ",
                              is_mobile=mobile, has_touch=mobile, accept_downloads=True,
                              service_workers="block", reduced_motion="reduce")
    traffic, errors = [], []

    def serve(route):
        if (route.request.url == ORIGIN + shortcut.split("#")[0]
                and route.request.resource_type == "document" and not traffic):
            traffic.append("memory")
            route.fulfill(status=200, content_type="text/html; charset=utf-8", body=data)
        else:
            errors.append("unexpected request")
            route.abort()

    ctx.route("**/*", serve)
    tab = ctx.new_page()
    tab.set_default_timeout(12000)
    tab.on("pageerror", lambda exc: errors.append(str(exc)[:280]))
    tab.on("console", lambda m: errors.append(m.text[:280]) if m.type == "error" else None)
    try:
        if secure:
            tab.goto(ORIGIN + shortcut)
        else:
            tab.set_content(data.decode())
        yield tab
        require(not errors, errors[:2])
        require(traffic == (["memory"] if secure else []), "unexpected traffic")
    finally:
        ctx.close()


def switch(tab, code):
    tab.locator("#language").select_option(code)
    meta = CATALOG[code]
    require(tab.locator("html").get_attribute("lang") == meta["tag"], code + " lang")
    require(tab.locator("html").get_attribute("dir") == meta["dir"], code + " direction")
    require(tab.locator("#language").input_value() == code, code + " selected")
    require(tab.locator("footer").inner_text().endswith(LOCALE[code]["note"]), code + " disclaimer")


def visit(tab, code, name):
    key = {"practice": "title", "build": "buildTitle", "results": "resultsTitle"}[name]
    tab.locator("#tab-" + name).click()
    tab.locator("#heading").filter(has_text=LOCALE[code][key]).wait_for()
    require(not tab.locator("#notice").is_visible(), code + " unexpected message")


def tour(tab, out, *, mobile, hosted=False):
    select = "tap" if mobile else "click"
    if hosted:
        tab.evaluate(LOCAL_CONTROLS)
        quests, copy, papers = single_cases(tutorial()), labels(), studies()
    for j, code in enumerate(LANGUAGES):
        print(("touch" if mobile else "desktop"), code, flush=True)
        local = LOCALE[code]
        switch(tab, code)
        visit(tab, code, "practice")
        require(tab.locator("a.support").count() == int(hosted), code + " support link count")
        if hosted:
            link = tab.get_by_role("link", name=SUPPORT[code], exact=True)
            require(link.is_visible() and link.bounding_box()["height"] >= 44, code + " support link")
        require(tab.locator("#language option[lang]").count() == len(LANGUAGES), "language menu")
        require(tab.locator('#language option[value="auto"]').text_content() == local["automatic"], "auto")
        if tab.locator("#again").count():
            tab.locator("#again").click()
        first = question(code, {"id": "K-22", "label": "Bříza"})
        require(tab.locator("#task").text_content() == first, code + " first task")
        layout(tab, code + " practice")
        if (mobile and code in ("hi", "bn", "zh", "ur")) or (not mobile and code == "cs"):
            shot(tab, out, ("mobile-" if mobile else "desktop-") + code)
        for k, answer in enumerate((1, 2, 0)):
            if k:
                getattr(tab.locator("#next"), select)()
            getattr(tab.locator("#choice-" + str(answer)), select)()
            require(tab.locator("#feedback.positive").count() == 1, code + f" choice {k}")
            require(tab.locator("#feedback p").last.text_content() == CATALOG[code]["explain"][k],
                    code + f" reason {k}")
            require(tab.locator("tr.highlight").count() == (1, 2, 0)[k], code + " evidence")
            if k == 1:
                if mobile and code == "ar":
                    shot(tab, out, "mobile-ar")
                switch(tab, LANGUAGES[(j + 1) % len(LANGUAGES)])
                require(tab.locator("#choice-2.positive").is_disabled(), "kept first answer")
                switch(tab, code)
            layout(tab, code + f" explanation {k}")
            require(tab.locator(".answers .cit").evaluate_all(
                "els=>els.every(e=>e.getClientRects().length===1 && "
                "e.offsetHeight<1.6*parseFloat(getComputedStyle(e).lineHeight))"), code + " split row ID")
        require(tab.locator(".tally").count() == 1, code + " tally")
        if hosted:
            exercise_hosted(tab, code, quests[code], copy[code], papers)
        visit(tab, code, "build")
        if hosted:
            report_link(tab, code, "build")
        require(tab.locator(".chips input:checked").count() == 14, code + " languages")
        layout(tab, code + " setup")
        if mobile and code == "ja":
            shot(tab, out, "mobile-ja-setup")
        visit(tab, code, "results")
        if hosted:
            report_link(tab, code, "results")
        require(tab.locator(".tile").count() == 2, code + " rule controls")
        tab.locator("#left").select_option(code)
        tab.locator("#filter").select_option("failed")
        require(tab.locator(".case").count() == 2, code + " pair")
        require(tab.locator(".case .questionText").first.get_attribute("lang") == CATALOG[code]["tag"],
                code + " preview language")
        layout(tab, code + " compare")
        if not mobile and code in ("de", "ja"):
            shot(tab, out, "desktop-" + code + "-results")
        tab.locator("#preview summary").click()
        tab.locator("#previewLanguage").select_option(code)
        text = tab.locator("#prompt").input_value()
        require(CATALOG[code]["text"] in text, code + " model instructions")
        layout(tab, code + " request")
        tab.locator("#preview summary").click()
        tab.locator("#import summary").click()
        layout(tab, code + " import")
        tab.locator("#import summary").click()
        tab.locator("#run1").click()
        require(local["noItems"] in tab.locator("main").text_content(), "perfect control has no errors")
        tab.locator("#run0").click()
        tab.locator("#filter").select_option("allResults")


def download(tab, element):
    with tab.expect_download() as grab:
        tab.locator("#" + element).click()
    download = grab.value
    with TemporaryDirectory() as work:
        path = Path(work) / "copy"
        download.save_as(path)
        data = path.read_bytes()
    download.delete()
    return data


def upload(tab, element, filename, data):
    tab.locator("#" + element).set_input_files(
        {"name": filename, "mimeType": "application/octet-stream", "buffer": data})


def jsonl(lines):
    return b"".join(encoded(row) + b"\n" for row in lines)

def roundtrip(tab, out: Path, *, secure: bool):
    from playwright.sync_api import expect

    switch(tab, "de")
    tab.locator("#choice-0").click()
    require(tab.locator("#feedback.negative").count(), "incorrect choice")
    switch(tab, "ja")
    require(tab.locator("#choice-0").is_disabled(), "initial choice kept")
    visit(tab, "ja", "results")
    sample = build(parse_csv(SAMPLE))
    require(download(tab, "requests") == sample.requests(), "downloaded sample requests")
    require(download(tab, "report") == encoded(report(sample, practice())) + b"\n", "rule report")
    require(download(tab, "practiceFile") == jsonl(rules(sample, "id")), "first practice responses")
    tab.locator("#run1").click()
    require(download(tab, "practiceFile") == jsonl(rules(sample, "both")), "second practice responses")
    demo = download(tab, "save")
    require(restore(demo) == (sample, practice()), "workspace compatible with Python")
    switch(tab, "ar")
    visit(tab, "ar", "build")
    tab.locator("#csv").fill("bad")
    tab.locator("#generate").click()
    tab.locator("#notice").wait_for()
    require(LOCALE["ar"]["header"] in tab.locator("#notice").text_content(), "Arabic header error")
    switch(tab, "ur")
    require(LOCALE["ur"]["header"] in tab.locator("#notice").text_content(), "Urdu header error")
    require(tab.locator("#csv").input_value() == "bad", "draft unchanged")
    table = ("id;label;value;unit\n"
             "K-22;東京;−１２,５;kg\n"
             "K-36;نخلة;−১২,৫;kg\n"
             "K-45;<img src=x onerror=alert(1)>;٠,۵;م\n"
             "K-88;{id} {label} </script>;१०,०;g\n")
    upload(tab, "tableFile", "table.csv", table.encode())
    expect(tab.locator("#csv")).to_have_value(table)
    tab.locator("#comma").check()
    tab.locator("#selectOne").click()
    tab.locator("#lang-de").check()
    tab.locator("#lang-ja").check()
    tab.locator("#prompts").select_option("en")
    tab.locator("#track").select_option("structured")
    switch(tab, "hi")
    require(tab.locator("#comma").is_checked(), "comma retained")
    require(tab.locator("#track").input_value() == "structured", "track retained")
    tab.locator("#generate").click()
    tab.locator("#requests").wait_for()
    project = build(parse_csv(table, comma=True), ["de", "ja", "ur"], prompts="en", track="structured")
    require(download(tab, "requests") == project.requests(), "custom reader packet")
    tab.locator("#preview summary").click()
    tab.locator("#previewLanguage").select_option("ja")
    tab.locator("#promptNext").click()
    shown = tab.locator("#prompt").input_value()
    require(any(r["prompt"] == shown for r in project.packet.records), "exact preview")
    switch(tab, "de")
    require(tab.locator("#prompt").input_value() == shown, "preview retained")
    tab.locator("#preview summary").click()
    tab.locator("#evidence summary").click()
    require(tab.locator("#evidence img").count() == 0, "table text only")
    require(tab.locator("#evidence").text_content().count("<img") == 1, "literal untrusted label")
    tab.locator("#evidence summary").click()
    raw, a = [], rules(project, "both")
    for i, (q, pred) in enumerate(zip(project.packet.records, a, strict=True)):
        payload = encoded(pred).decode()
        raw.append(dict(id=q["id"], prompt_sha256=q["prompt_sha256"], outcome="response", output=payload))
        if i == 0:
            raw[-1].update(outcome="timeout", output=None)
        if i == 1:
            raw[-1].update(output="<b>invalid</b>")
        if i == 2:
            raw[-1].update(output=encoded(a[0]).decode())
    b = rules(project, "both")
    wrong = next((p for p, c in zip(b, project.cases, strict=True)
                  if p["citations"] == ["K-36"] and c["lang"] == "ja"))
    wrong["citations"] = ["K-22"]
    tab.locator("#import summary").click()
    tab.locator("#answers0").fill("bad")
    tab.locator("#evaluate").click()
    require(LOCALE["de"]["count"] in tab.locator("#notice").text_content(), "localized count")
    require(tab.locator(".tile").count() == 2, "previous report retained after failure")
    file_a = jsonl(raw)
    file_b = jsonl(b)
    upload(tab, "answers0File", "run.jsonl", file_a)
    expect(tab.locator("#answers0")).to_have_value(file_a.decode())
    tab.locator("#answers1").fill(file_b.decode())
    switch(tab, "ja")
    require(tab.locator("#answers1").input_value() == file_b.decode(), "answers retained")
    tab.locator("#evaluate").click()
    tab.locator("#overview").wait_for()
    sources = [{"answers": text.decode()} for text in (file_a, file_b)]
    expected = encoded(report(project, sources)) + b"\n"
    require(download(tab, "report") == expected, "external report exact")
    tab.locator("#run1").click()
    tab.locator("#left").select_option("de")
    tab.locator("#right").select_option("ja")
    tab.locator("#filter").select_option("differentOnly")
    require(tab.locator(".issues").count() == 1, "single citation discrepancy")
    require(LOCALE["ja"]["bad_citations"] in tab.locator(".issues").text_content(), "citation diagnostic")
    if secure:
        shot(tab, out, "ja-de-evidence")
    tab.locator("#right").select_option("de")
    require(tab.locator("#left").input_value() == "ja", "comparison reversal")
    require(tab.locator(".issues").count() == 1, "reverse evidence")
    upload(tab, "workspace", "old.json", demo)
    tab.locator("#cancel").click()
    require(download(tab, "report") == expected, "cancel keeps results")
    saved = download(tab, "save")
    require(saved == save(project, sources), "browser to CLI archive")
    upload(tab, "workspace", "broken.json", saved.replace(b"K-22", b"K-99"))
    tab.locator("#notice").wait_for()
    require(LOCALE["ja"]["workspace"] in tab.locator("#notice").text_content(), "corrupted archive")
    require(download(tab, "report") == expected, "failure preserves workspace")
    upload(tab, "workspace", "demo.json", demo)
    tab.locator("#practiceFile").wait_for()
    require(download(tab, "requests") == sample.requests(), "restored practice")
    upload(tab, "workspace", "work.json", save(project, sources))
    tab.locator("#practiceFile").wait_for(state="detached")
    require(download(tab, "report") == expected, "restored and re-scored")
    # Reject an invalid UTF-8 byte instead of replacing it with U+FFFD.
    upload(tab, "workspace", "bad.json", b"\xff")
    tab.locator("#notice").wait_for()
    require(LOCALE["ja"]["read"] in tab.locator("#notice").text_content(), "UTF-8 check")
    return dict(sample=sample.packet.sha256, custom=project.packet.sha256, external_report=digest(expected))


def preferences(browser, data: bytes):
    """Verify actual browser locales, reloads and storage. No external documents."""
    tags = ("cs-CZ", "de-AT", "en-GB", "es-MX", "fr-CA", "pt-BR", "ru-RU",
            "zh-Hans-CN", "ja-JP", "hi-IN", "bn-BD", "id-ID", "ar-EG", "ur-PK", "fi-FI")
    selected = {}
    for tag, code in zip(tags, (*LANGUAGES, "en"), strict=True):
        context = browser.new_context(offline=True, locale=tag, service_workers="block")
        errors = []

        def serve(route):
            if route.request.url == ORIGIN and route.request.resource_type == "document":
                route.fulfill(status=200, content_type="text/html; charset=utf-8", body=data)
            else:
                errors.append("unexpected request")
                route.abort()

        context.route("**/*", serve)
        try:
            tab = context.new_page()
            tab.set_default_timeout(10000)
            tab.on("pageerror", lambda exc: errors.append(str(exc)[:240]))
            tab.goto(ORIGIN)
            selected[tag] = tab.locator("#language").input_value()
            require(selected[tag] == code and tab.locator("html").get_attribute("lang") == CATALOG[code]["tag"],
                    tag + " automatic language")
            require(tab.evaluate("localStorage.length") == 0, "automatic choice must not write")
            choice = "ja" if code != "ja" else "de"
            switch(tab, choice)
            visit(tab, choice, "build")
            tab.locator("#csv").fill("local draft")
            require(tab.evaluate("Object.entries(localStorage)") == [["veritas-table-bench.ui-language.v1", choice]],
                    "only the UI choice may persist")
            tab.reload()
            require(tab.locator("#language").input_value() == choice, "saved preference")
            tab.goto("about:blank")
            tab.goto(ORIGIN + "#ar")
            require(tab.locator("#language").input_value() == "ar", "shortcut overrides saved choice")
            require(tab.evaluate("Object.values(localStorage)") == [choice], "shortcut must not persist")
            switch(tab, "ur")
            tab.reload()
            require(tab.locator("#language").input_value() == "ur", "manual override survives shortcut reload")
            tab.locator("#language").select_option("auto")
            require(tab.locator("#language").input_value() == code, "reset")
            require(tab.evaluate("localStorage.length") == 0, "reset must remove the preference")
            require(not errors, errors[:2])
        finally:
            context.close()
    return selected


# No OS clipboard, native share dialog or GitHub submission is involved in these checks.
LOCAL_CONTROLS = """() => {
  window.probe={text:null,sent:[],copy:true,share:true};
  Object.defineProperties(navigator,{
    clipboard:{value:{writeText:async text=>{
      if(!probe.copy) throw new Error("unavailable");
      probe.text=text;
    }}},
    canShare:{value:data=>probe.share && data.files.length===1},
    share:{value:async data=>{probe.sent.push(data)}}
  });
}"""


def report_link(tab, code, view):
    link = tab.locator("#report-issue")
    target = urlsplit(link.get_attribute("href"))
    require(target.scheme == "https" and target.netloc == "github.com"
            and target.path == "/tomasek98765-sys/veritas-table-bench/issues/new"
            and not target.fragment and link.get_attribute("rel") == "noopener noreferrer", "issue link")
    require(parse_qs(target.query) == {
        "template": ["bug_report.yml"],
        "environment": [f"Veritas {CLASSIC_VERSION} · GitHub Pages · {view} · {code}"],
        "title": [f"[Demo / {view} / {code}] "]}, code + " safe issue context")


def check_card(tab, code, kind, *, native=True):
    tab.evaluate("enabled=>{probe.sent=[];probe.share=enabled}", native)
    tab.locator("#share-" + kind).click()
    tab.locator("#card-save").wait_for()
    layout(tab, code + " preview")
    require(tab.evaluate("probe.sent") == [], "sharing must be opt-in")
    png = download(tab, "card-save")
    require(png[:8] == b"\x89PNG\r\n\x1a\n" and unpack(">II", png[16:24]) == (1200, 630), "PNG size")
    if native:
        tab.locator("#card-send").click()
        payload = tab.evaluate("""() => Promise.all(probe.sent.map(async data=>{
          const file=data.files[0];
          const hash=await crypto.subtle.digest("SHA-256",await file.arrayBuffer());
          return [Object.keys(data),data.files.length,file.name,file.type,
                  [...new Uint8Array(hash)].map(x=>x.toString(16).padStart(2,"0")).join("")];
        }))""")
        require(payload == [[["files"], 1, f"Veritas-{kind}-{code}.png",
                             "image/png", digest(png)]], "explicit share sends only PNG")
    else:
        require(tab.locator("#card-send").count() == 0, "no native sharing")
    tab.keyboard.press("Escape")
    require(not tab.locator("#card-preview").is_visible(), "preview closed")
    return digest(png)


def exercise_hosted(tab, code, case, words, papers):
    report_link(tab, code, "practice")
    check_card(tab, code, "quiz")
    tab.locator("#try-ai").click()
    require(urlsplit(tab.url).query == "try=1", code + " quick route")
    tab.locator("#one-copy").click()
    require(tab.evaluate("probe.text") == case["request"]["prompt"], code + " public prompt")
    correct = {k: v for k, v in case["item"]["gold"].items() if k != "pair"}
    field = tab.locator("#one-reply")
    hashes = []
    for value, expected in (("{}", "invalid_format"), (encoded(correct).decode(), "correct"),
                            (encoded(dict(correct, citations=["K-36"])).decode(), "wrongRow"),
                            (encoded(dict(correct, citations=["PRIVATE_SENTINEL"])).decode(), "wrongRow")):
        field.fill(value)
        require(not tab.locator("#one-verdict").count(), code + " stale verdict")
        tab.locator("#one-evaluate").click()
        status = words if expected == "wrongRow" else LOCALE[code]
        require(status[expected] in tab.locator("#one-verdict h3").text_content(), "one reply " + expected)
        layout(tab, code + " " + expected)
        if expected == "wrongRow":
            require(tab.locator("tr.highlight th").text_content() == "K-22", "expected row")
            require(tab.locator("tr.misquoted").count() == int("K-36" in value), "cited row")
            report_link(tab, code, "quick")
            hashes.append(check_card(tab, code, "reply", native=not hashes))
    require(len(set(hashes)) == 1, code + " private row changed shared bytes")
    tab.locator("#board-open").click()
    report_link(tab, code, "models")
    require(parse_qs(urlsplit(tab.url).query).get("models") == ["1"], code + " model view")
    for paper in papers:
        key = paper["name"]
        tab.locator("#study-" + key).click()
        require(tab.locator(".study-choice[aria-pressed=true]").get_attribute("id") == "study-" + key,
                code + " study selection")
        require(tab.locator("#study-table tbody td").count() == 12, "model table")
        require(parse_qs(urlsplit(tab.url).query)["study"] == [key], "shareable study URL")
        require(tab.locator(".board-sources a").count() == (2 if key == "gguf" else 4) + int(bool(paper.get("cases"))),
                "source count")
        for link in tab.locator(".board-sources a").all():
            require("/blob/" + paper["commit"] + "/" in link.get_attribute("href"), "fixed study links")
        require(tab.locator("#study-table thead bdi").all_text_contents() ==
                [m["model"] for m in paper["models"]], code + " models")
        layout(tab, code + " " + key)
    tab.locator("#study-guide summary").click()
    layout(tab, code + " methodology")
    tab.locator("#try-ai").click()
    require("PRIVATE_SENTINEL" in field.input_value(), "kept draft")
    field.fill("")
    tab.locator("#one-back").click()
    require(not urlsplit(tab.url).query and tab.locator(".tally").is_visible(), code + " kept quiz")


def check_shortcuts(browser, data):
    with isolated(browser, data, mobile=True, shortcut="?try=1#ja") as tab:
        require(tab.locator("#language").input_value() == "ja", "quick shortcut")
        tab.evaluate(LOCAL_CONTROLS)
        tab.evaluate("probe.copy=false")
        tab.locator("#one-copy").click()
        require(tab.locator("#one-prompt").evaluate(
            "e=>e===document.activeElement&&e.selectionStart===0&&e.selectionEnd===e.value.length"),
            "manual copy fallback")
        tab.locator("#one-reply").fill("local draft")
        switch(tab, "ar")
        require(tab.locator("#one-reply").input_value() == "", "distinct language drafts")
        switch(tab, "ja")
        require(tab.locator("#one-reply").input_value() == "local draft", "draft restored")
        require(tab.evaluate("Object.values(localStorage)") == ["ja"], "draft stays in memory")
    with isolated(browser, data, shortcut="?models=1&study=districts#en") as tab:
        require(tab.locator("#study-table").is_visible() and tab.locator("#language").input_value() == "en",
                "model shortcut")
        require(tab.locator("#study-districts").get_attribute("aria-pressed") == "true", "study shortcut")
        tab.locator("#board-back").click()
        require(tab.locator("#task").is_visible() and tab.url == ORIGIN + "#en", "back to practice")


def check_popup(other, target, title):
    """The popup event may arrive while Chromium still has the initial blank page."""
    try:
        # Match the entire URL literally, including the feedback query string.
        other.wait_for_url(lambda url: url == target, wait_until="domcontentloaded", timeout=12000)
        require(other.title() == title and other.evaluate("window.opener === null"),
                "expected destination in an isolated tab")
    finally:
        other.close()


def check_support(tab):
    """Intercept the explicit click in memory. No real GitHub request or account action."""
    target = "https://github.com/tomasek98765-sys/veritas-table-bench"
    requests = []

    def intercept(route):
        req = route.request
        requests.append((req.method, req.url, req.headers.get("referer"), req.post_data))
        route.fulfill(content_type="text/html", body="<title>Repository</title>")

    tab.context.route(target, intercept)
    visit(tab, "cs", "build")
    tab.locator("#csv").fill("local draft")
    with tab.expect_popup() as popup:
        tab.get_by_role("link", name=SUPPORT["cs"], exact=True).press("Enter")
    check_popup(popup.value, target, "Repository")
    require(requests == [("GET", target, None, None)], "plain repository link without referrer")
    require(tab.locator("#csv").input_value() == "local draft", "preserved local CSV")


def check_study_return(browser, data):
    """Stay on the same public request, even when comparing a different pair."""
    catalog = recordings()
    sample = catalog["cases"]["s01"]
    models = catalog["models"]
    for study, case, key in (("matched", "s29", "small"), ("constrained", "s09", "qwen")):
        with isolated(browser, data, mobile=True, shortcut=f"?models=1&study={study}#cs") as tab:
            button = tab.locator("#board-replay")
            source = tab.locator(".cases-link")
            require(case in button.text_content() and "GitHub" in source.text_content()
                    and source.get_attribute("href").endswith(f"/{study}/results/CASES.md"),
                    "distinguish the external case list from the interactive example")
            button.tap()
            require(tab.locator("#replay-index").input_value() == case and
                    tab.locator("#replay-model-" + key).get_attribute("aria-pressed") == "true" and
                    tab.locator(".replay-summary.is-bad").is_visible() and
                    tab.locator("#replay-number.is-good").is_visible(),
                    "direct example opens a correct reading with a citation error")
    with isolated(browser, data, mobile=True, shortcut="?replay=s01#cs") as tab:
        for key, model in models.items():
            tab.locator("#replay-model-" + key).tap()
            tab.locator("#replay-board").tap()
            require(tab.locator("#study-" + model["study"]).get_attribute("aria-pressed") == "true",
                    "the table opens the selected model's own study")
            back = tab.locator("#board-replay")
            require("s01" in back.text_content() and model["name"].split()[0] in back.text_content(),
                    "study return identifies case and model")
            layout(tab, "return to " + key)
            back.tap()
            require(tab.locator("#replay-index").input_value() == "s01" and
                    tab.locator("#replay-model-" + key).get_attribute("aria-pressed") == "true" and
                    tab.locator(".replay-output").text_content() == sample["replies"][key]["output"],
                    "exact original reply after a table visit")
        for study in dict.fromkeys(model["study"] for model in models.values()):
            tab.locator("#replay-board").tap()
            if tab.locator("#study-" + study).get_attribute("aria-pressed") != "true":
                tab.locator("#study-" + study).tap()
            tab.locator("#board-replay").tap()
            active = tab.locator(".replay-systems [aria-pressed=true]").get_attribute("id")
            key = active.removeprefix("replay-model-")
            require(models[key]["study"] == study and
                    tab.locator("#replay-prompt").input_value() == sample["request"]["prompt"] and
                    tab.locator(".replay-output").text_content() == sample["replies"][key]["output"],
                    "same exact request after changing study")


def check_feedback_destination(browser, data):
    """Capture a keyboard activation in memory. Do not visit GitHub or create an issue."""
    with isolated(browser, data, shortcut="?replay=s02&model=own&extra=PRIVATE_MARKER#cs") as tab:
        tab.locator("#replay-input").fill("PRIVATE_DRAFT")
        tab.locator("#replay-feedback summary").click()
        tab.locator("#replay-subject").select_option("translation")
        link = tab.locator("#replay-draft")
        target = link.get_attribute("href")
        require("PRIVATE" not in target and parse_qs(urlsplit(target).query) == {
            "template": ["demo_feedback.yml"],
            "context": [f"Veritas {CLASSIC_VERSION} · Signal-48 · "
                        "https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s02&model=own#cs"],
            "title": ["[Signal-48 / s02 / cs / translation] "],
        }, "public details and no other fields")
        requests = []

        def capture(route):
            req = route.request
            requests.append((req.method, req.url, req.headers.get("referer"), req.post_data))
            route.fulfill(content_type="text/html", body="<title>Public draft</title>")

        tab.context.route(target, capture)
        with tab.expect_popup() as popup:
            link.press("Enter")
        check_popup(popup.value, target, "Public draft")
        require(requests == [("GET", target, None, None)], "no referrer, response text or submission")
        require(tab.locator("#replay-input").input_value() == "PRIVATE_DRAFT", "draft remains local")


def replay_tour(tab, out: Path, *, mobile, hosted):
    """Check all four original first replies and a private attempt for both prompts."""
    data = recordings()
    tab.evaluate(LOCAL_CONTROLS)
    action = "tap" if mobile else "click"

    def click(name):
        getattr(tab.locator("#replay-" + name), action)()

    def row(role):
        return tab.locator("#replay-rows tr.is-" + role).get_attribute("data-row")

    def check_model(case, model, code):
        sample = data["cases"][case]
        raw = sample["replies"][model]
        local = data["labels"][code]
        description = f"{code} {case} {model}"
        require(tab.locator("#replay-question").text_content() == sample["item"]["question"], description)
        if mobile:
            shortcut = tab.locator("#replay-to-score")
            spoken = shortcut.get_attribute("aria-label")
            require(shortcut.is_visible() and local["jumpScore"] in spoken and
                    data["models"][model]["name"] in spoken and
                    (raw["failure"] or LOCALE[code]["citations"] in spoken), description + " spoken summary")
        require(tab.locator("#replay-prompt").input_value() == sample["request"]["prompt"], "prompt changed")
        require(tab.locator(".replay-output").text_content() == raw["output"], "archived first output changed")
        require(tab.locator("#replay-verdict .replay-summary.is-good").count() == int(raw["passed"]), description)
        if raw["failure"]:
            require(not tab.locator(".replay-detail").count(), "must not score malformed contents")
            reason = "invalid"
        else:
            require(tab.locator("#replay-number.is-good").count() == 1, description + " measurement")
            require(tab.locator("#replay-citation.is-good").count() == int(raw["passed"]), description)
            reason = "matched" if raw["passed"] else "same" if model == "qwen" else "missing"
        require(tab.locator(".replay-summary p").first.text_content() == local[reason], description + " reason")
        require(row("both" if raw["passed"] else "expected") == "SVP-861", description + " requested")
        require(row("cited" if reason == "same" else "excluded") == "SVP-672", description + " excluded")
        if hosted:
            links = tab.locator(".replay-links a").evaluate_all("list=>list.map(x=>x.href)")
            require(len(links) == 3 and all("/blob/" + data["commit"] + "/" in href for href in links),
                    "immutable sources")
            require(links[0].endswith("questions.jsonl#L" + str(sample["line"])) and
                    links[1].endswith(data["models"][model]["path"] + "#L" + str(raw["line"])), description)
            report_link(tab, code, "replay")
        else:
            require(not tab.locator('a[href^="http"]').count(), "an offline recording must not link out")
        layout(tab, description)

    click("open")
    for code in LANGUAGES:
        switch(tab, code)
        print("replay", "touch" if mobile else "desktop", code, flush=True)
        for case in ("s09", "s10"):
            click("case-" + case)
            for model in ("qwen", "smol"):
                click("model-" + model)
                check_model(case, model, code)
                if case == "s09" and model == "qwen" and code in ("cs", "en", "ar", "ja"):
                    shot(tab, out, ("touch-" if mobile else "desktop-") + code + "-replay")
            tab.locator("#replay-raw summary").click()
            layout(tab, code + " original")
            tab.locator("#replay-raw summary").click()
            click("table")
            require(tab.locator("#replay-rows tbody tr").count() == 10, "full table")
            require(tab.locator("#replay-table").get_attribute("aria-expanded") == "true", "expanded")
            layout(tab, code + " rows")
            click("table")
            require(tab.locator("#replay-rows tbody tr").count() == 2, "focused rows")
            click("copy")
            sample = data["cases"][case]
            require(tab.evaluate("probe.text") == sample["request"]["prompt"], "copy the original only")
            require(tab.locator("#replay-copied").text_content() == LOCALE[code]["copied"], "copy status")
            if hosted:
                require(tab.locator(".replay-links a").count() == 2, "no attribution to a model for user input")
            field = tab.locator("#replay-input")
            require(field.input_value() == "", "no pre-filled answer")
            valid = {k: v for k, v in sample["item"]["gold"].items() if k != "pair"}
            field.fill(encoded(valid).decode())
            click("evaluate")
            require(tab.locator(".replay-summary.is-good").is_visible() and row("both") == "SVP-861", "correct")
            layout(tab, code + " own reply")
            field.fill(encoded(dict(valid, citations=["SVP-792"])).decode())
            require(not tab.locator("#replay-verdict").count(), "editing must clear stale grades")
            click("evaluate")
            require(row("cited") == "SVP-792" and row("expected") == "SVP-861", "show other cited row")
            require(tab.locator("#replay-rows tbody tr").count() == 3, "extra evidence")
            layout(tab, code + " new citation")
            click("clear")
            require(not tab.locator("#replay-verdict").count() and not field.input_value(), "cleared")
    click("back")
    require(tab.locator("#task").is_visible() and not urlsplit(tab.url).query, "back to practice")


def replay_edges(browser, data: bytes, *, hosted):
    samples = recordings()["cases"]
    with isolated(browser, data, mobile=True, shortcut="?replay=s10&model=smol#ja") as tab:
        tab.evaluate(LOCAL_CONTROLS)
        require(tab.locator("#language").input_value() == "ja", "UI shortcut")
        require(tab.locator(".replay-output").text_content() == samples["s10"]["replies"]["smol"]["output"],
                "case and model shortcut")
        tab.locator("#replay-repeat").click()
        require(tab.locator("#replay-rows tr.is-cited").count() == 0, "invalid is not a citation error")
        tab.evaluate("probe.copy=false")
        tab.locator("#replay-copy").click()
        require(tab.locator("#replay-prompt").evaluate(
            "e=>e===document.activeElement&&e.selectionStart===0&&e.selectionEnd===e.value.length"),
            "manual copy selects original prompt")
        value = "PRIVATE_SENTINEL <img src=x onerror=alert(1)>"
        field = tab.locator("#replay-input")
        field.fill(value)
        tab.locator("#replay-evaluate").click()
        require(not tab.locator("img").count() and not tab.locator(".replay-detail").count(),
                "invalid reply is never markup")
        switch(tab, "ar")
        require(field.input_value() == value, "UI switch preserves the same task")
        tab.locator("#replay-case-s09").click()
        require(not field.input_value() and not tab.locator("#replay-verdict").count(), "isolated drafts")
        field.fill(samples["s10"]["replies"]["qwen"]["output"])
        tab.locator("#replay-evaluate").click()
        require(tab.locator(".replay-summary h2").text_content() == LOCALE["ar"]["wrong_id"], "wrong request")
        require(samples["s09"]["request"]["id"] in tab.locator(".replay-summary p").first.text_content(),
                "identify the expected request without echoing pasted content")
        tab.locator("#replay-case-s10").click()
        require(field.input_value() == value and tab.locator(".replay-summary h2").text_content()
                == LOCALE["ar"]["invalid_format"], "restored draft with its grade")
        require(tab.evaluate("Object.values(localStorage)") == ["ar"], "only language persists")
        require("PRIVATE" not in tab.url and tab.locator('a[href*="PRIVATE"]').count() == 0, "no private links")
        if hosted:
            report_link(tab, "ar", "replay")
            tab.locator("#replay-board").click()
            require(tab.locator("#study-constrained").get_attribute("aria-pressed") == "true", "study")
            tab.locator("#board-replay").click()
            require(parse_qs(urlsplit(tab.url).query) == {"replay": ["s10"], "model": ["own"]},
                    "the question and draft selector survive a study visit")
            require(field.input_value() == value and tab.locator(".replay-summary h2").text_content()
                    == LOCALE["ar"]["invalid_format"], "a board visit keeps the private draft and verdict")
            require("PRIVATE" not in tab.url and not tab.locator('a[href*="PRIVATE"]').count(),
                    "no private content on return from the model table")
        tab.locator("#tab-build").click()
        require(tab.locator("#csv").is_visible() and not urlsplit(tab.url).query, "exit replay")
    with isolated(browser, data, shortcut="?replay=__proto__&model=toString#en") as tab:
        require(tab.locator("#task").is_visible(), "unknown selectors do not run")
        tab.locator("#choice-1").click()
        tab.locator("#replay-open").click()
        tab.locator("#replay-back").click()
        require(tab.locator("#choice-1.positive").is_disabled(), "quiz retained")
    with isolated(browser, data, secure=False) as tab:
        tab.locator("#replay-open").click()
        tab.locator("#replay-copy").click()
        require(tab.locator("#replay-prompt").input_value() == samples["s09"]["request"]["prompt"],
                "opaque document prompt")


def replay_grid(tab, data, hosted):
    """Check each rendered verdict against an independently replayed archive.

    A single turn avoids the cost of hundreds of separate browser RPCs. Exercise
    native inputs separately below, including focus and clipboard fallbacks.
    """
    observed = tab.evaluate("""() => {
      const byId=id=>document.getElementById("replay-"+id);
      const options=Array.from(byId("index").options, option=>option.value);
      const results=[];
      for (const id of options) {
        byId("index").value=id;
        byId("index").dispatchEvent(new Event("change"));
        const rawRows=[...document.querySelectorAll(".replay-systems button")].map(b=>b.id);
        for (const control of rawRows) {
          if (control==="replay-model-own") continue;
          document.getElementById(control).click();
          const item=document.querySelector(".replay-summary");
          const score=name=>byId(name)?.classList.contains("is-plain")?"neutral":
            (byId(name)?.classList.contains("is-good")??null);
          const rows=[...document.querySelectorAll("#replay-rows [data-row]")];
          results.push({
            id, model:control.slice("replay-model-".length), title:byId("question").textContent,
            accessible:document.getElementById(control).getAttribute("aria-label"),
            shortcut:byId("to-score").getAttribute("aria-label"),
            lang:document.documentElement.lang.split("-")[0],
            output:document.querySelector(".replay-output").textContent, prompt:byId("prompt").value,
            passed:item.classList.contains("is-good"), decision:score("number"), citations:score("citation"),
            sources:[...document.querySelectorAll("#replay-citation .replay-term")].map(e=>e.textContent),
            focus:rows.map(r=>r.dataset.row),
            cited:rows.filter(r=>r.classList.contains("is-cited")).map(r=>r.dataset.row),
            witnesses:rows.filter(r=>r.querySelector(".replay-witness")).map(r=>r.dataset.row),
            hrefs:[...document.querySelectorAll(".replay-links a")].map(a=>a.href),
            error:document.getElementById("notice").textContent,
            rendered:item.textContent
          });
        }
      }
      return results;
    }""")
    expected = {(case, model) for case in data["cases"] for model in data["models"]}
    require(len(observed) == len(expected) and {(v["id"], v["model"]) for v in observed} == expected,
            "all case and model combinations")
    require([v["model"] for v in observed] == list(data["models"]) * len(data["cases"]),
            "replay buttons follow both studies in their original column order")
    for result in observed:
        case, key = result["id"], result["model"]
        label = f"{case} {key}"
        sample = data["cases"][case]
        request = sample["request"]
        model = data["models"][key]
        raw = sample["replies"][key]
        item, gold = sample["item"], sample["item"]["gold"]
        t = LOCALE[result["lang"]]
        words = [t["exact"]] if raw["passed"] else [t[issue] for issue in raw["errors"]]
        require(result["accessible"] == " · ".join([model["name"], *words]) and
                model["name"] in result["shortcut"] and "undefined" not in result["shortcut"],
                label + " spoken model and verdict")
        require(not result["error"] and result["title"] == item["question"] and
                result["prompt"] == request["prompt"] and result["output"] == raw["output"] and
                result["passed"] == raw["passed"], label + " original and verdict")
        require(not any(x in result["rendered"] for x in ("undefined", "{row}", "{id}", "{label}")),
                label + " interpolation")
        if gold["status"] == "conflict":
            require(all(x in result["rendered"] for x in (*gold["citations"], item["query"]["label"])),
                    label + " both sides of conflict")
        if gold["status"] == "unknown":
            missing = "label" if sample["byCode"] else "id"
            require(item["query"][missing] in result["rendered"], label + " missing selector")
        matches = {sample["byCode"], sample["byLabel"]} - {None}
        required = set(gold["citations"])
        cited = set()
        wrong = set()
        if raw["failure"]:
            require(result["decision"] is result["citations"] is None, label + " ungraded invalid")
        else:
            p = json.loads(raw["output"])
            require(result["sources"] == p["citations"], label + " individual row IDs in citation order")
            cited = set(p["citations"])
            wrong = cited - required
            if gold["status"] == "conflict" and p["status"] == "answer":
                wrong = cited
            decision = p["status"] == gold["status"] and not (set(raw["errors"]) & {"wrong_unit", "wrong_value"})
            evidence = "neutral" if not decision and not required and not cited else cited == required and not wrong
            require(result["decision"] == decision and result["citations"] == evidence,
                    label + " split verdict")
            if gold["status"] == "answer":
                explanation = data["labels"][result["lang"]]["extraRows"].format(id=item["query"]["id"])
                require((explanation in result["rendered"]) == (decision and required < cited),
                        label + " distinguish extra citations from wrong or missing rows")
        existing = {row["id"] for row in json.loads(request["prompt"].splitlines()[-1])["rows"]}
        focused = (matches | cited | {sample["excluded"]} | set(sample["tied"])) & existing
        require(set(result["focus"]) == focused and set(result["cited"]) == wrong & existing, label + " evidence")
        require(set(result["witnesses"]) == (matches if gold["status"] != "answer" else set()),
                label + " partial matches")
        if hosted:
            root = "https://github.com/tomasek98765-sys/veritas-table-bench/blob/" + model["commit"] + "/"
            require(result["hrefs"] == [
                root + "experiments/signal48/frozen/suite/questions.jsonl#L" + str(sample["line"]),
                root + model["path"] + "#L" + str(raw["line"]),
                root + "experiments/" + model["study"] + "/README" +
                (".cs.md" if result["lang"] == "cs" else ".md")], label + " sources")
        else:
            require(not result["hrefs"], label + " offline")
    return len(observed)


def replay_navigation(tab, data):
    """Walk every single-filter change and check retained focus, request and location."""
    def coordinates(case):
        return case["topic"], case["style"], case["item"]["lang"], case["item"]["gold"]["status"]

    cases = data["cases"]
    steps = []
    for current, sample in cases.items():
        for other, target in cases.items():
            change = [i for i, (a, b) in enumerate(zip(coordinates(sample), coordinates(target))) if a != b]
            if len(change) != 1:
                continue
            topic, _, _, status = coordinates(target)
            action = ("topic", "skip", "case-" + other, "kind-" + status)[change[0]]
            steps.append([current, action, topic, other])
    require(len(steps) == 48 * (3 + 1 + 1 + 2), "complete set of adjacent public questions")
    # Keep one chosen reader, one draft per request and a harmless query marker.
    # This also exercises re-rendering with a filled-in field under a different question.
    observed = tab.evaluate("""([steps, questions]) => {
      const byId=id=>document.getElementById("replay-"+id);
      function set(id, value) {
        const node=byId(id);
        node.value=value;
        node.dispatchEvent(new Event("change"));
      }
      byId("model-own").click();
      for (const id of Object.keys(questions)) {
        set("index",id);
        const box=byId("input");
        if (box.value) return "shared draft for "+id;
        box.value="LOCAL_ONLY_"+id;
        box.dispatchEvent(new Event("input"));
      }
      for (const [current, action, topic, next] of steps) {
        set("index",current);
        if (action==="topic") set("topic",topic);
        else byId(action).click();
        const share=byId("url");
        const link=share?new URL(share.value):null;
        if (byId("index").value!==next || byId("topic").value!==topic ||
            document.activeElement!==byId(action) || byId("input").value!=="LOCAL_ONLY_"+next ||
            byId("prompt").value!==questions[next] ||
            byId("question").lang!==byId("prompt").lang ||
            byId("case-"+next).getAttribute("aria-pressed")!=="true" ||
            (link && (link.searchParams.get("replay")!==next || link.searchParams.get("model")!=="own" ||
                      link.href.includes("LOCAL_ONLY_") || link.href.includes("PRIVATE_MARKER"))) ||
            location.href.includes("LOCAL_ONLY_") || document.querySelector("a[href*='LOCAL_ONLY_']") ||
            !document.getElementById("notice").hidden) return [current, action, next, document.activeElement.id];
      }
      return steps.length;
    }""", [steps, {key: value["request"]["prompt"] for key, value in cases.items()}])
    require(observed == len(steps), f"changing one filter loses selection, focus or privacy at {observed}")
    # WebKit limits history writes. Check the final address after the burst settles.
    tab.wait_for_function("""next => {
      const url=new URL(location.href);
      return url.searchParams.get("replay")===next && url.searchParams.get("model")==="own";
    }""", arg=steps[-1][-1])
    require("LOCAL_ONLY_" not in tab.url, "a draft reached the address bar")
    return observed


def check_feedback(tab, code, case, model):
    """Build the public draft without opening GitHub or submitting an issue."""
    base = "https://tomasek98765-sys.github.io/veritas-table-bench/"
    href = f"{base}?replay={case}" + ("" if model == "qwen" else f"&model={model}") + "#" + code
    expected = f"Veritas {CLASSIC_VERSION} · Signal-48 · {href}"
    tab.evaluate("probe.copy=false")
    tab.locator("#replay-link").click()
    manual = tab.locator("#replay-url")
    require(manual.input_value() == href and manual.evaluate(
        "e=>e===document.activeElement&&e.readOnly&&e.selectionStart===0&&e.selectionEnd===e.value.length"),
        "manual link copy")
    tab.evaluate("probe.copy=true")
    tab.locator("#replay-link").click()
    require(manual.is_hidden() and tab.evaluate("probe.text") == href, "canonical public link")
    tab.locator("#replay-feedback summary").click()
    require(tab.locator(".replay-context").text_content() == expected, "visible context")
    draft = tab.locator("#replay-draft")
    for topic in ("scoring", "translation", "navigation"):
        tab.locator("#replay-subject").select_option(topic)
        url = urlsplit(draft.get_attribute("href"))
        require((url.scheme, url.netloc, url.path, url.fragment) ==
                ("https", "github.com", "/tomasek98765-sys/veritas-table-bench/issues/new", "") and
                draft.get_attribute("rel") == "noopener noreferrer", "draft destination")
        require(parse_qs(url.query) == {"template": ["demo_feedback.yml"], "context": [expected],
                                       "title": [f"[Signal-48 / {case} / {code} / {topic}] "]}, "public fields only")
    layout(tab, code + " review draft")
    tab.locator("#replay-feedback summary").click()
    require(tab.evaluate("probe.sent") == [], "no automatic sharing")


def explore(browser, data, out, *, hosted):
    samples = recordings()
    with isolated(browser, data, shortcut="?replay=s09#en") as tab:
        views = replay_grid(tab, samples, hosted)
        print("all first replies", views, flush=True)
    with isolated(browser, data, mobile=True, shortcut="?replay=s01&model=own&extra=PRIVATE_MARKER#ar") as tab:
        steps = replay_navigation(tab, samples)
        print("filter transitions", steps, flush=True)
    with isolated(browser, data, mobile=True, shortcut="?replay=s09&other=PRIVATE_MARKER#cs") as tab:
        tab.evaluate(LOCAL_CONTROLS)
        def selected(case):
            require(tab.locator("#replay-index").input_value() == case, "selected " + case)
            require(tab.locator("#replay-prompt").input_value() == samples["cases"][case]["request"]["prompt"],
                    "matched task " + case)
        selected("s09")
        tab.locator("#replay-kind-conflict").tap()
        selected("s08")
        require(tab.locator("#replay-kind-conflict").evaluate("e=>e===document.activeElement"), "choice focus")
        tab.locator("#replay-kind-unknown").tap()
        selected("s36")
        tab.locator("#replay-skip").uncheck()
        selected("s47")
        tab.locator("#replay-topic").select_option("level")
        selected("s02")
        tab.locator("#replay-kind-conflict").tap()
        selected("s01")
        shot(tab, out, "touch-cs-conflict")
        tab.locator("#replay-to-score").tap()
        require(tab.locator("#replay-stage").evaluate("e=>e===document.activeElement"), "jump to replies")
        tab.locator("#replay-to-source").tap()
        require(tab.locator("#replay-source").evaluate("e=>e===document.activeElement"), "jump to evidence")
        tab.locator("#replay-model-own").tap()
        for case in ("s01", "s02", "s18"):
            tab.locator("#replay-index").select_option(case)
            selected(case)
            field = tab.locator("#replay-input")
            require(not field.input_value(), "a fresh draft")
            sample = samples["cases"][case]
            valid = {k: v for k, v in sample["item"]["gold"].items() if k != "pair"}
            field.fill(encoded(valid).decode())
            tab.locator("#replay-evaluate").tap()
            require(tab.locator(".replay-summary.is-good").is_visible() and
                    tab.locator(".replay-detail.is-good").count() == 2, case + " own correct answer")
            if case == "s01":
                # Both witnesses exist but neither can support a numeric answer to a conflict.
                bad = dict(valid, status="answer", value="-11.32", unit="cm")
                field.fill(encoded(bad).decode())
                tab.locator("#replay-evaluate").tap()
                require(tab.locator("tr.is-cited").count() == tab.locator(".replay-detail.is-bad").count() == 2,
                        "both witnesses cannot support a number")
            field.fill("PRIVATE_DRAFT_" + case)
        for case in ("s02", "s01", "s18"):
            tab.locator("#replay-index").select_option(case)
            require(tab.locator("#replay-input").input_value() == "PRIVATE_DRAFT_" + case, "restore " + case)
        if hosted:
            check_feedback(tab, "cs", "s18", "own")
            tab.locator("#replay-model-qwen").tap()
            check_feedback(tab, "cs", "s18", "qwen")
            for code in LANGUAGES:
                switch(tab, code)
                tab.locator("#replay-index").select_option("s02")
                check_feedback(tab, code, "s02", "qwen")
                require(not tab.locator('a[href*="PRIVATE"]').count(), "no private links")
        else:
            require(not tab.locator("#replay-feedback, #replay-link, a[href^='http']").count(), "offline only")
    return dict(cases=list(samples["cases"]), models=list(samples["models"]), checked_views=views,
                filter_transitions=steps, local_attempts=True, private_link_checks=hosted,
                language_tour_views=len(LANGUAGES) * 2 * 4)


def check_reply_limits(browser, data, *, hosted):
    """Measure pasted UTF-8 bytes before adding generated JSON, then recover on edit."""
    for form in (("replay", "one") if hosted else ("replay",)):
        shortcut = "?try=1#en" if form == "one" else "?replay=s01&model=own#en"
        with isolated(browser, data, shortcut=shortcut) as tab:
            field = tab.locator("#one-reply" if form == "one" else "#replay-input")
            grade = tab.locator("#" + form + "-evaluate")
            alert = tab.locator("#notice")
            field.fill("saved draft")
            blocked = field.evaluate("""(e,n)=>{
              e.select();
              const paste=text=>e.dispatchEvent(new InputEvent("beforeinput",
                {cancelable:true,inputType:"insertFromPaste",data:text}));
              return [paste("a".repeat(n)),paste("č".repeat(n/2)+"!")];
            }""", MAX_OUTPUT)
            require(blocked == [True, False] and field.input_value() == "saved draft",
                    form + " accept exact replacement and block oversized paste")
            require(alert.is_visible() and "2 MiB" in alert.text_content(), form + " paste warning")
            field.fill("second draft")
            require(alert.is_hidden(), form + " clear error on edit")
            field.evaluate("""(e,n)=>{
              e.value="č".repeat(n/2)+"!";
              e.dispatchEvent(new Event("input"));
            }""", MAX_OUTPUT)
            require(field.input_value() == "second draft" and alert.is_visible() and "2 MiB" in alert.text_content() and
                    LOCALE["en"]["size"] in alert.text_content(), form + " UTF-8 paste limit")
            require(alert.evaluate("e=>e===document.activeElement"), form + " error focus")
            field.fill("{}")
            require(alert.is_hidden(), form + " clear error on edit")
            if form == "replay":
                gold = recordings()["cases"]["s01"]["item"]["gold"]
                reply = encoded({k: v for k, v in gold.items() if k != "pair"})
                field.evaluate("""(e,[text,n])=>{
                  e.value=text+" ".repeat(n);
                  e.dispatchEvent(new Event("input"));
                }""", [reply.decode(), MAX_OUTPUT - len(reply)])
                grade.click()
                require(alert.is_hidden() and tab.locator(".replay-summary.is-good").is_visible(),
                        "grade original bytes at the exact limit")
                tab.locator("#replay-clear").click()
                require(not field.input_value() and field.evaluate("e=>e.wrap") == "soft", "large draft cleared")


def check(browser, data: bytes, out: Path, *, hosted=False):
    results = {}
    for secure in (True, False):
        name = "webcrypto" if secure else "local"
        print("roundtrip", name, flush=True)
        with isolated(browser, data, secure=secure) as tab:
            require(tab.evaluate("Boolean(globalThis.crypto?.subtle)") == secure, "checksum environment")
            results[name] = roundtrip(tab, out, secure=secure)
    require(results["local"] == results["webcrypto"], "checksum providers disagree")
    for mobile in (False, True):
        with isolated(browser, data, mobile=mobile) as tab:
            tour(tab, out, mobile=mobile, hosted=hosted)
        with isolated(browser, data, mobile=mobile) as tab:
            replay_tour(tab, out, mobile=mobile, hosted=hosted)
    replay_edges(browser, data, hosted=hosted)
    check_reply_limits(browser, data, hosted=hosted)
    proof = explore(browser, data, out, hosted=hosted)
    from .check_evidence import check as check_evidence
    evidence = check_evidence(browser, data)
    if hosted:
        with isolated(browser, data) as tab:
            check_support(tab)
        check_feedback_destination(browser, data)
        check_study_return(browser, data)
        check_shortcuts(browser, data)
    print("static exercises", flush=True)
    with isolated(browser, data, scripts=False, mobile=True) as tab:
        require(tab.locator(".paper").count() == len(LANGUAGES), "static interface count")
        for code in LANGUAGES:
            item = tab.locator("#lang-" + code)
            if code != "en":
                item.locator("summary").first.tap()
            require(item.locator("h2").is_visible(), code + " fallback")
            if hosted:
                require(item.get_by_role("link", name=SUPPORT[code], exact=True).is_visible(), code + " link")
            item.locator("details summary").first.tap()
            require(item.locator("details p").first.is_visible(), "fallback answer")
            require(item.locator("details p").nth(1).text_content() == CATALOG[code]["explain"][0],
                    code + " fallback explanation")
    print("browser preferences", flush=True)
    selected = preferences(browser, data)
    return dict(html_sha256=digest(data), browser=browser.version, languages=list(LANGUAGES),
                preferences=selected, recording=proof, evidence=evidence,
                layouts=["1320x880", "320x760 touch simulation"], roundtrip=results,
                external_network_requests=0, scripts_disabled=True, single_reply_bytes=MAX_OUTPUT)


def main():
    from playwright.sync_api import sync_playwright

    args = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    args.add_argument("--out", type=Path, required=True, help="new directory for receipt and screenshots")
    args.add_argument("--page", type=Path, help="optional file, must match a fresh local build")
    args.add_argument("--hosted", action="store_true", help="check the GitHub Pages build in isolation")
    cli = args.parse_args()
    data = page(hosted=cli.hosted)
    if cli.page is not None:
        require(read_file(cli.page) == data, "rebuild mismatch")
    with _new_output(cli.out) as out, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=shutil.which("google-chrome")
                                     or shutil.which("chromium"),
                                     chromium_sandbox=True)
        try:
            proof = check(browser, data, out, hosted=cli.hosted)
            (out / "checks.json").write_bytes(encoded(proof) + b"\n")
            print(json.dumps(proof, indent=2))
        finally:
            browser.close()


if __name__ == "__main__":
    main()
