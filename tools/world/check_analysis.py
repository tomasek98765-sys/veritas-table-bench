"""End-to-end tests for five explicit rule controls. No model or live web access."""
from __future__ import annotations

import json
from pathlib import Path
import shutil

from veritas.protocol import encoded
from veritas.world import LANGUAGES, guided
from veritas.world.engine import SAMPLE, parse_csv
from veritas.world.results import rules
from .check_ui import download, isolated, layout, require, switch, upload
from .page import page

MARK = "PRIVATE_SENSOR"
NAME = "PRIVATE_READER"
RAW = "PRIVATE_RAW</pre><img src=x onerror=alert(1)>"
CSV = f"id,label,value,unit\n01,{MARK},-0.5,L\n1,Valley,-0.5,L\n3,Slope,-0.5,L\n"


def controls(data=CSV, code="cs"):
    """Build deterministic inputs that exercise all axes and include an untrusted string."""
    project = guided.select(parse_csv(data), code, "stress")
    runs = []
    for side in range(5):
        run = dict(name=f"{NAME} {side}", replies=[])
        answers = rules(project, "id" if side == 1 else "both")
        for case, request, prediction in zip(project.cases, project.packet.records, answers, strict=True):
            prediction["id"] = case["echo"]
            if side == 2 and case["variant"] & 1:
                prediction.update(status="abstain", value=None, unit=None, citations=[])
            if side == 3 and prediction["status"] == "answer":
                prediction["citations"] = [next(r["id"] for r in project.rows if r["id"] != prediction["citations"][0])]
            raw = encoded(prediction).decode()
            if side == 4:
                raw = [RAW, encoded(dict(prediction, id="q-wrong")).decode(), raw, None][case["variant"]]
            run["replies"].append(dict(id=request["id"], prompt_sha256=request["prompt_sha256"],
                                       outcome="timeout" if raw is None else "response", output=raw))
        runs.append(run)
    return project, runs


def open_panel(tab, key):
    node = tab.locator("#" + key)
    if not node.evaluate("node=>node.open"):
        node.locator(":scope>summary").click()


def check_bars(tab, key, totals):
    tab.select_option("#guide-metric", key)
    bars = tab.locator("#guide-metric").locator("xpath=ancestor::section[1]").locator("progress")
    values = bars.evaluate_all("a=>a.map(x=>[x.value,x.max])")
    require(values == [list(pair) for pair in totals], (key, values, totals))


def check_privacy(tab, browser):
    from .check_guide import verify_report
    require(not tab.locator("#guide-full").is_checked(), "report privacy default")
    for full in (False, True):
        tab.locator("#guide-full").set_checked(full)
        data = download(tab, "guide-report")
        verify_report(browser, data, 12, full=full, personal=True)
        require(b"gr-method" in data and b' class="gr-fill"' in data, "report method and charts")
        require((b'<div class="gr-why">' in data) == full, "private row explanation")
        require((b"SHA-256" in data) == full and b"Relay-48-" not in data, "private packet digest opt-in")
        with isolated(browser, data, scripts=False) as report:
            require(report.locator("article .gr-chart-row").count() >= 20, "five chart series")
            require(report.locator("article .gr-stable-card").count() == 5, "five stability cards")
            require(report.locator("article .gr-item .gr-answer").count() == 60, "all verdicts")
            require(report.locator("article .gr-evidence").count() == (12 if full else 0), "private tables")
            report.emulate_media(media="print")
            require(report.locator(".gr-page").is_visible(), "report print view")
            require(report.evaluate("Array.from(document.querySelectorAll('.gr-scroll')).every("
                                    "n=>n.clientWidth>=n.scrollWidth-1)"), "scores fit on paper")
    tab.check("#guide-summary-only")
    require(tab.is_disabled("#guide-full") and not tab.is_checked("#guide-full"), "short export is always redacted")
    summary = download(tab, "guide-report")
    verify_report(browser, summary, 0, full=False, personal=True)
    require(b"SHA-256" not in summary and b"Relay-48-" not in summary, "no packet digest in private summary")
    with isolated(browser, summary, scripts=False) as report:
        require(report.locator("article .gr-chart-row").count() >= 20, "summary retains all charts")
        require(report.locator("article .gr-stable-card").count() == 5, "summary retains stability")
        require(report.locator(".gr-why,.gr-question,.gr-expected,.gr-evidence,.gr-answer,pre").count() == 0,
                "no fields from individual questions")
    # Exercise the live print path separately from PDF printing of the downloaded HTML.
    tab.emulate_media(media="print")
    tab.evaluate("""() => {window.print=()=>{
      const sheet=document.getElementById("guide-print");
      window.summaryCheck=[sheet.querySelectorAll(".gr-item,pre").length,
        sheet.querySelectorAll(".gr-stable-card").length, sheet.innerText.includes("PRIVATE_")];
    }}""")
    tab.eval_on_selector("#guide-print-open", "node=>node.click()")
    require(tab.evaluate("window.summaryCheck") == [0, 5, False], "direct summary print")
    tab.emulate_media(media="screen")
    require(not tab.locator("#guide-print").count(), "summary print cleanup")
    tab.uncheck("#guide-summary-only")
    require(tab.is_enabled("#guide-full") and not tab.is_checked("#guide-full"), "require a fresh opt-in")


def history(tab):
    require(tab.evaluate("localStorage.length") == 0, "test must never persist automatically")
    open_panel(tab, "guide-history")
    tab.locator("#history-save").click()
    require(tab.evaluate("localStorage.length") == 0, "unnamed series")
    require(tab.locator("#history-series").evaluate("n=>document.activeElement===n && n.required"), "name focus")
    tab.fill("#history-series", "Ž" * 49)
    require(tab.inner_text("#history-len") == "49 / 48", "series name limit")
    tab.click("#history-save")
    require(tab.evaluate("localStorage.length") == 0, "overlong label must not persist")
    tab.fill("#history-series", "Z\u030c" * 48)
    require(tab.inner_text("#history-len") == "48 / 48", "count normalized characters")
    tab.fill("#history-series", "Bench")
    tab.click("#history-save")
    tab.select_option("#history-model", "3")
    tab.click("#history-save")
    require(tab.locator(".history-entry").count() == 2, "two scores")
    text = tab.evaluate("JSON.stringify(Object.entries(localStorage))")
    backup = download(tab, "history-export")
    entries = json.loads(backup)["entries"]
    for token in (MARK, NAME, "PRIVATE_RAW", "r-", "q-wrong", "Slope", "Valley", "citations\""):
        require(token not in text and token not in backup.decode(), token)
    require([e["scores"]["exact"] for e in entries] == [[12, 12], [8, 12]], "history scores")
    require(all(set(e) == {"at", "series", "prompt", "scores"} for e in entries), "record shape")
    require(tab.locator(".history-entry").first.locator(".gr-no").count() == 2, "deteriorations")
    tab.select_option("#history-metric", "rightNumber")
    require(tab.locator(".history-scroll progress").evaluate_all("a=>a.map(x=>x.value)") == [0, 4], "trend")
    tab.click("#history-remove-1")
    tab.click("#history-cancel")
    require(tab.locator(".history-entry").count() == 2, "cancel")
    tab.click("#history-remove-0")
    tab.click("#history-confirm")
    require(tab.locator(".history-entry").count() == 1, "single delete")
    for _ in range(2):
        upload(tab, "history-import", "backup.json", backup)
        tab.locator(".history-entry").nth(1).wait_for()
        require(download(tab, "history-export") == backup, "idempotent import")
    malicious = json.loads(backup)
    malicious["entries"][0]["raw"] = RAW
    upload(tab, "history-import", "bad.json", encoded(malicious) + b"\n")
    tab.locator("#history-status.guide-sensitive").wait_for()
    require(download(tab, "history-export") == backup, "atomic rejection")
    layout(tab, "history")
    tab.click("#history-clear")
    tab.click("#history-confirm")
    require(tab.evaluate("localStorage.length") == 0, "remove only history")
    upload(tab, "history-import", "backup.json", backup)
    tab.locator(".history-entry").nth(1).wait_for()
    tab.click("#guide-new")
    tab.click("#confirm")
    project, runs = controls(code="en")
    upload(tab, "guide-file", "english.json", guided.save(project, "stress", runs[:1]))
    open_panel(tab, "guide-history")
    tab.fill("#history-series", "Bench")
    tab.click("#history-save")
    require(tab.locator("#history-group option").count() == 2, "never group different prompts")
    require(tab.locator(".history-entry").count() == 1, "new series starts at zero comparisons")


def exercise(tab, browser, *, mobile, thorough):
    project, runs = controls()
    upload(tab, "guide-file", "two.json", guided.save(project, "stress", runs[:2]))
    tab.locator("#guide-join-open").wait_for()
    upload(tab, "guide-join", "three.json", guided.save(project, "stress", runs[2:]))
    tab.locator("#guide-bar-4").wait_for()
    require(not tab.locator("#guide-add").count(), "five-reader cap")
    require(download(tab, "guide-save") == guided.save(project, "stress", runs), "join roundtrip")
    require(tab.locator(".guide-side").count() == 5, "five-reader evidence")
    check_bars(tab, "exact", [(12, 12), (8, 12), (6, 12), (8, 12), (3, 12)])
    require(tab.locator("#guide-bar-4").get_attribute("aria-label").startswith("E · " + NAME),
            "separate model letter and name for screen readers")
    check_bars(tab, "unsafe", [(0, 8), (4, 8), (0, 8), (0, 8), (0, 8)])
    tab.click("#guide-bar-1")
    require(tab.inner_text("#guide-matches .stat") == "4 / 8", "unsupported denominator")
    require(tab.locator("#guide-evidence .gr-needed").count() == 2, "both conflict witnesses required")
    require(tab.locator("#guide-evidence .gr-needed .gr-no").all_text_contents() == ["B ×"],
            "a genuine row cannot support a numeric answer to a conflict")
    check_bars(tab, "formatErrors", [(0, 12)] * 4 + [(6, 12)])
    check_bars(tab, "invalid", [(0, 12)] * 4 + [(9, 12)])
    check_bars(tab, "rightNumber", [(0, 4)] * 3 + [(4, 4), (0, 4)])
    tab.click("#guide-bar-3")
    require(tab.input_value("#guide-focus") == "3" and tab.input_value("#guide-filter") == "rightNumber",
            "chart focuses matching model and predicate")
    require(tab.inner_text("#guide-matches .stat") == "4 / 4", "use all four numeric targets")
    require(tab.locator("#guide-evidence .gr-stray").count() >= 1, "wrong witness")
    require(tab.locator("#guide-evidence .gr-needed").count() == 1, "target row")
    require(tab.locator("#guide-evidence .gr-stray .gr-no").all_text_contents() == ["D ×"],
            "non-colour marker for an extra row")
    require(tab.locator(".gr-evidence").evaluate("n=>n.scrollWidth<=n.clientWidth+1"), "all evidence visible")
    require(tab.locator(".guide-side").nth(3).locator(".gr-diagnosis strong").count() == 1, "numeric-only trap")
    tab.click("#guide-order-2")
    require(tab.input_value("#guide-filter") == "order", "paired flip filter")
    require(tab.locator("#guide-matches .stat").inner_text() == "6 / 6", "use the six matched pairs")
    prompts = []
    for v in range(4):
        tab.click(f"#guide-variant-{v}")
        ask = json.loads(tab.input_value("#guide-detail-prompt").splitlines()[-1])
        prompts.append(ask["questions"][0])
        require(tab.locator(".guide-question").inner_text() == prompts[-1]["question"], "actual wording")
        require(tab.locator("#guide-evidence tbody th").all_inner_texts() == [r["id"] for r in ask["rows"]],
                "actual row order")
    require(len({q["id"] for q in prompts}) == 1 and len({q["question"] for q in prompts}) == 2,
            "stable echoes with two wordings")
    open_panel(tab, "guide-all-metrics")
    open_panel(tab, "guide-analysis")
    layout(tab, "five readers")
    require("undefined" not in tab.inner_text("body"), "all labels")
    if thorough:
        check_privacy(tab, browser)
        history(tab)
        for code in LANGUAGES if mobile else ("cs", "en", "ar"):
            switch(tab, code)
            open_panel(tab, "guide-history")
            tab.locator("#history-group").wait_for()
            open_panel(tab, "guide-all-metrics")
            open_panel(tab, "guide-analysis")
            layout(tab, code + " aggregate")
            require(not tab.is_checked("#guide-full"), "redaction reset")


def enter(tab):
    tab.click("#guide-count-5")
    require(not tab.is_checked("#guide-stress"), "standard test is the default")
    tab.check("#guide-stress")
    require(tab.inner_text(".guide-number bdi") == "12", "four prompts per question")
    tab.click("#guide-start")
    tab.locator("#guide-reply-4").wait_for()
    project, runs = controls(SAMPLE)
    require(tab.input_value("#guide-prompt") == project.packet.records[0]["prompt"], "first stress prompt")
    for i, run in enumerate(runs):
        tab.fill(f"#guide-reply-{i}", run["replies"][0]["output"] or " ")
    tab.click("#guide-next")
    require(tab.input_value("#guide-prompt") == project.packet.records[1]["prompt"], "next stress prompt")
    restored, mode, readers = guided.restore(download(tab, "guide-save"))
    require(mode == "stress" and len(readers) == 5 and restored.requests() == project.requests(), "partial restore")
    layout(tab, "five reply editors")


def resume_five(tab):
    """Resume different reader offsets without repeating or shifting any earlier replies."""
    project, runs = controls(SAMPLE)
    lengths = [12, 8, 11, 9, 8]
    paused = [dict(reader, replies=reader["replies"][:n]) for n, reader in zip(lengths, runs, strict=True)]
    original = guided.save(project, "stress", paused)
    upload(tab, "guide-file", "paused.json", original)
    tab.locator("#guide-reply-1").wait_for()
    require(download(tab, "guide-save") == original, "preserve all five offsets")
    for pos in range(min(lengths), 12):
        require(tab.input_value("#guide-prompt") == project.packet.records[pos]["prompt"], "pending prompt")
        active = [i for i, size in enumerate(lengths) if size <= pos]
        missing = [i for i in range(5) if not tab.locator(f"#guide-reply-{i}").count()]
        require(missing == [i for i in range(5) if i not in active], "only outstanding readers are editable")
        for i in active:
            reply = runs[i]["replies"][pos]
            if reply["output"] is None:
                tab.select_option(f"#guide-outcome-{i}", reply["outcome"])
            else:
                tab.fill(f"#guide-reply-{i}", reply["output"])
            if pos == 8 and i == active[0]:
                tab.click("#guide-next")
                require(tab.locator("#notice").is_visible(), "reject an incomplete set of replies")
                require(tab.input_value(f"#guide-reply-{i}") == reply["output"], "retain draft on error")
                switch(tab, "de")
                require(tab.input_value(f"#guide-reply-{i}") == reply["output"], "retain draft on UI change")
        tab.click("#guide-next")
    tab.locator("#guide-bar-4").wait_for()
    require(download(tab, "guide-save") == guided.save(project, "stress", runs), "all first replies intact")
    require("case=" not in tab.url and "set=" not in tab.url, "no private case in the link")


def storage_limits(browser, data):
    """Simulate quota pressure in disposable, offline browser contexts."""
    project, runs = controls()
    model = guided.save(project, "stress", runs)
    full = """() => {
        for(const name of ["setItem","removeItem"])
          Storage.prototype[name] = function() {throw new DOMException("Full", "QuotaExceededError");};
    }"""
    with isolated(browser, data, mobile=True, shortcut="?guide=1#cs") as tab:
        upload(tab, "guide-file", "five.json", model)
        open_panel(tab, "guide-history")
        tab.fill("#history-series", "Lab")
        tab.click("#history-save")
        backup = download(tab, "history-export")
        previous = tab.evaluate("Object.entries(localStorage)")
        require(len(previous) == 1, "one saved series")
        tab.evaluate(full)
        tab.fill("#history-series", "Other")
        tab.click("#history-save")
        tab.locator("#history-status.guide-sensitive").wait_for()
        require(download(tab, "history-export") == backup, "existing series survives quota error")
        tab.click("#history-clear")
        tab.click("#history-confirm")
        require(tab.locator(".history-entry").count() == 1, "no false deletion confirmation")
        require(tab.evaluate("Object.entries(localStorage)") == previous, "read-only profile untouched")
    with isolated(browser, data, mobile=True, shortcut="?guide=1#en") as tab:
        tab.evaluate(full)
        open_panel(tab, "guide-history")
        upload(tab, "history-import", "backup.json", backup)
        tab.locator(".history-entry").wait_for()
        require(tab.locator(".history-body .guide-sensitive").count(), "temporary import warning")
        require(tab.evaluate("localStorage.length") == 0, "no persistent entry on full profile")
        require(download(tab, "history-export") == backup, "temporary entries remain exportable")
        layout(tab, "temporary history")


def verify(browser, data, *, hosted):
    for mobile in (False, True):
        with isolated(browser, data, mobile=mobile, shortcut="?guide=1#cs") as tab:
            exercise(tab, browser, mobile=mobile, thorough=not hosted)
    with isolated(browser, data, mobile=True, shortcut="?guide=1#cs") as tab:
        enter(tab)
    with isolated(browser, data, mobile=True, shortcut="?guide=1#cs") as tab:
        resume_five(tab)
    with isolated(browser, data, mobile=True, shortcut="?guide=1#en") as tab:
        tab.evaluate("""Object.defineProperty(window,'localStorage',{get(){throw new Error('disabled')}})""")
        project, runs = controls()
        upload(tab, "guide-file", "five.json", guided.save(project, "stress", runs))
        open_panel(tab, "guide-history")
        tab.fill("#history-series", "Private")
        tab.click("#history-save")
        require(len(json.loads(download(tab, "history-export"))["entries"]) == 1, "no storage fallback")
        require(tab.locator(".history-body .guide-sensitive").count() > 0, "temporary warning")
    if not hosted:
        storage_limits(browser, data)
    print("Five rule controls, stability, graphs, history and report privacy OK", hosted, flush=True)


def main():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"),
                                     chromium_sandbox=True)
        try:
            for hosted in (False, True):
                verify(browser, page(hosted=hosted), hosted=hosted)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
