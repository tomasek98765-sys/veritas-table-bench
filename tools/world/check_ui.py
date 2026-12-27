"""Optional offline UI checks for a trusted local build. Never navigates to a live site."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from veritas.cli import _new_output
from veritas.protocol import digest, encoded, read_file
from veritas.world import LANGUAGES
from veritas.world.catalog import CATALOG, question
from veritas.world.engine import SAMPLE, build, parse_csv
from .page import SUPPORT, interface, page
from veritas.world.results import practice, report, restore, rules, save

LOCALE = interface()
ORIGIN = "https://veritas.invalid/"
LAYOUT = """() => {
  const width = document.documentElement.clientWidth;
  const cut = [...document.querySelectorAll('button,summary,h1,h2,h3,main,td,th,legend,.metric,.pill,.brand,.panel,footer')]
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
def isolated(browser, data: bytes, *, secure=True, mobile=False, scripts=True):
    size = {"width": 320, "height": 760} if mobile else {"width": 1320, "height": 880}
    ctx = browser.new_context(offline=True, java_script_enabled=scripts, viewport=size, locale="cs-CZ",
                              is_mobile=mobile, has_touch=mobile, accept_downloads=True,
                              service_workers="block", reduced_motion="reduce")
    traffic, errors = [], []

    def serve(route):
        if route.request.url == ORIGIN and route.request.resource_type == "document" and not traffic:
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
            tab.goto(ORIGIN)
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
        visit(tab, code, "build")
        require(tab.locator(".chips input:checked").count() == 14, code + " languages")
        layout(tab, code + " setup")
        if mobile and code == "ja":
            shot(tab, out, "mobile-ja-setup")
        visit(tab, code, "results")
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
    other = popup.value
    require(other.title() == "Repository" and other.evaluate("window.opener === null"), "isolated tab")
    require(requests == [("GET", target, None, None)], "plain repository link without referrer")
    require(tab.locator("#csv").input_value() == "local draft", "preserved local CSV")
    other.close()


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
    if hosted:
        with isolated(browser, data) as tab:
            check_support(tab)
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
                preferences=selected,
                layouts=["1320x880", "320x760 touch simulation"], roundtrip=results,
                external_network_requests=0, scripts_disabled=True)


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
        browser = pw.chromium.launch(headless=True, executable_path=shutil.which("chromium"))
        try:
            proof = check(browser, data, out, hosted=cli.hosted)
            (out / "checks.json").write_bytes(encoded(proof) + b"\n")
            print(json.dumps(proof, indent=2))
        finally:
            browser.close()


if __name__ == "__main__":
    main()
