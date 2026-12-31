"""Exercise both A/B routes with explicit controls, entirely offline in Chromium."""
from __future__ import annotations

from veritas import CLASSIC_VERSION
from veritas.protocol import encoded
from veritas.world import LANGUAGES, trial
from veritas.world.engine import SAMPLE, parse_csv
from veritas.world.reminders import REMINDERS

from .check_analysis import open_panel
from .check_ui import LOCAL_CONTROLS, download, isolated, layout, require, switch, upload
from .guide import labels

NAME = "PRIVATE_READER"
NOTE = "PRIVATE_NOTE {qid}\n</textarea><img src=x onerror=alert(1)>"
RAW = "PRIVATE_RAW</pre><script>alert(1)</script>"


def controls():
    p = trial.design(parse_csv(SAMPLE), "cs", "quick", ["", NOTE])
    runs = p.blank(NAME)
    for i, c in enumerate(p.base.cases):
        for j, arm in enumerate(p.arms):
            r = arm.packet.records[i]
            response = {k: c["gold"][k] for k in ("status", "value", "unit", "citations")}
            response["id"] = c["id"]
            # One ID swap fixed, one loss, and one new unsupported number within two failures.
            status = response["status"]
            if status == "answer" and not j:
                response.update(id="K-17", citations=[c["id"]])
            if status in ("unknown", "conflict") and j:
                response.update(status="answer", value="1", unit="kg", citations=["K-22"])
            output = RAW if status == "conflict" and not j else encoded(response).decode()
            runs[j]["replies"].append(dict(id=r["id"], prompt_sha256=r["prompt_sha256"],
                                           outcome="response", output=output))
    return p, runs


def local(tab, p):
    tab.evaluate(LOCAL_CONTROLS)
    for j in (0, 1):
        tab.click(f"#trial-copy-{j}")
        require(tab.evaluate("probe.text") == p.arms[j].packet.records[0]["prompt"],
                "copy the selected prompt, without the other instruction")
    open_panel(tab, "trial-local")
    require("Python 3.10+" in tab.inner_text("#trial-local") and
            f"Veritas-{CLASSIC_VERSION}.zip → languages/" in tab.inner_text("#trial-local-format"),
            "portable app comes from the full download")
    require("python -IBS Veritas-Languages.pyz run-local" in tab.inner_text("#trial-local"), "ZIP command")
    tab.click("#trial-command-check")
    require(tab.evaluate("probe.text") ==
            "python -IBS Veritas-Languages.pyz run-local test.json --engine ollama --model MODEL "
            f"--requests-sha256 {p.pin} --check-only", "copy the ZIP check with a local test digest")
    tab.select_option("#trial-local-engine", "lm-studio")
    tab.select_option("#trial-local-format", "1")
    require("python -m veritas.world run-local test.json --engine lm-studio" in tab.inner_text("#trial-local"),
            "wheel command")
    require("--json-schema" not in tab.inner_text("#trial-local"), "ordinary model generation by default")
    tab.check("#trial-local-schema")
    commands = tab.locator("#trial-local pre code").all_text_contents()
    require(all(line.count("--requests-sha256 " + p.pin) == 1 for line in commands),
            "all local commands bind the current trial, including both prompt digests")
    require(len(commands) == 3 and commands[0].endswith(" --json-schema --check-only") and
            commands[1] == commands[0].removesuffix("--check-only") + "--out run-lm-studio",
            "check metadata without sending the prompt")
    require("--json-schema" in tab.inner_text("#trial-local") and
            "python -m veritas.world verify-local test.json run-lm-studio" in tab.inner_text("#trial-local"),
            "explicit schema and offline verification")
    for language in ("ar", "cs"):
        switch(tab, language)
        open_panel(tab, "trial-local")
        require(tab.is_checked("#trial-local-schema") and
                tab.locator("#trial-local pre code").all_text_contents() == commands,
                "interface redraw keeps server, format, schema and the original question language")
    for j, action in enumerate(("check", "run", "verify")):
        tab.click("#trial-command-" + action)
        require(tab.evaluate("probe.text") == commands[j] and "PRIVATE" not in commands[j],
                "only the visible command is copied")
    tab.evaluate("probe.copy=false")
    tab.click("#trial-command-run")
    require(tab.evaluate("window.getSelection().toString()") == commands[1], "select a single command manually")
    require(tab.evaluate("probe.text") == commands[-1], "failed copy does not alter the clipboard")
    layout(tab, "local directions")
    require(download(tab, "trial-local-save") == trial.save(p, p.blank(NAME)), "local inputs")
    tab.fill("#guide-reply-1", RAW)
    tab.click("#trial-local-save")
    require(tab.locator("#notice").is_visible() and tab.input_value("#guide-reply-1") == RAW,
            "a draft is never silently discarded")


def comparison(tab, p, runs):
    for i, c in enumerate(p.base.cases):
        for j in (0, 1):
            require(tab.input_value(f"#trial-prompt-{j}") == p.arms[j].packet.records[i]["prompt"],
                    "the same question with the correct additional instruction")
            tab.fill(f"#guide-reply-{j}", runs[j]["replies"][i]["output"])
        if not i:
            layout(tab, "paired collection")
        tab.click("#guide-next")
    tab.wait_for_selector("#trial-retest")
    layout(tab, "paired results")
    tab.locator("#guide-to-retest").press("Enter")
    require(tab.evaluate("document.activeElement.id") == "trial-reader" and
            tab.input_value("#trial-reader") == "1", "jump to the candidate without triggering a download")
    tab.keyboard.press("Tab")
    require(tab.evaluate("document.activeElement.id") == "trial-retest", "download follows reader selection")
    raw = download(tab, "guide-save")
    require(raw == trial.save(p, runs), "strict trial parity")
    require(not tab.locator("#guide-add,#guide-join,img,script[src]").count(), "no mixing or active markup")
    for key, n in (("rightOnly", 1), ("leftOnly", 1), ("newUnsafe", 2), ("resolvedUnsafe", 0)):
        button = tab.locator("#trial-" + key)
        require(button.locator("strong").inner_text() == str(n), "transition tally " + key)
        if n:
            button.click()
            require(tab.input_value("#guide-filter") == key, "transition drilldown " + key)
            require(tab.locator("#guide-focus").is_disabled(), "paired count for both arms")
    require(tab.locator("#trial-newUnsafe .trial-incomplete small").inner_text() ==
            labels()["cs"]["invalidBefore"] + " 1", "one newly counted number follows a rejected reply")
    tab.select_option("#guide-filter", "filterIDs")
    require(tab.locator(".trial-pattern").count() == 2, "ID swap hints")
    open_panel(tab, "guide-ask")
    i = next(i for i, c in enumerate(p.base.cases) if c["gold"]["status"] == "answer")
    for j in (0, 1):
        require(tab.input_value(f"#trial-detail-{j}") == p.arms[j].packet.records[i]["prompt"],
                "detail shows the matched prompt")
    tab.select_option("#guide-focus", "1")
    require(not tab.locator("#guide-detail-question").count(), "filter by condition without ID swaps")
    tab.select_option("#guide-filter", "allResults")
    return raw


def exports(tab, browser, p):
    require(all(x not in tab.url for x in ("PRIVATE", p.pin, p.base.cases[0]["id"])), "private URL")
    for full, aggregate in ((False, False), (True, False), (False, True)):
        tab.set_checked("#guide-summary-only", aggregate)
        if not aggregate:
            tab.set_checked("#guide-full", full)
        else:
            require(tab.is_disabled("#guide-full") and not tab.is_checked("#guide-full"), "aggregate override")
        doc = download(tab, "guide-report")
        for marker in (NAME, "PRIVATE_NOTE", "PRIVATE_RAW", p.pin, p.base.cases[0]["id"]):
            require((marker.encode() in doc) == full, "report privacy")
        require(b"<script" not in doc and b"<img" not in doc, "untrusted note in static report")
        with isolated(browser, doc, mobile=True, scripts=False) as report:
            layout(report, "private trial report")
            require(report.locator("article .gr-item").count() == (0 if aggregate else 3), "aggregate export")
            require(report.locator(".trial-delta").count() == 4, "paired report")
            require(report.locator(".trial-incomplete small").inner_text() == labels()["cs"]["invalidBefore"] + " 1",
                    "display rejected A replies in all report modes")
            require("undefined" not in report.inner_text("body"), "all report text")
    open_panel(tab, "guide-history")
    for j in (0, 1):
        tab.fill("#history-series", "same")
        tab.select_option("#history-model", str(j))
        tab.click("#history-save")
    backup = download(tab, "history-export")
    require(b"PRIVATE" not in backup and p.pin.encode() not in backup, "history privacy")
    require(all(a.packet.sha256.encode() in backup for a in p.arms), "independent prompt histories")


def retest(tab, raw):
    b = trial.regressions(raw, 1)
    require(len(b.targets) == 2 and len(b.base.cases) == 3, "a paired control is included")
    require(download(tab, "trial-retest") == trial.save(b, b.blank()), "keep the chosen instruction")
    open_panel(tab, "trial-edit")
    tab.fill("#trial-new-1", "PRIVATE_NEXT_INSTRUCTION")
    tab.select_option("#trial-reader", "0")
    open_panel(tab, "trial-edit")
    require(tab.input_value("#trial-new-1") == REMINDERS["cs"], "separate drafts by reference reader")
    tab.select_option("#trial-reader", "1")
    switch(tab, "en")
    open_panel(tab, "trial-edit")
    require(tab.input_value("#trial-new-1") == "PRIVATE_NEXT_INSTRUCTION", "preserve a new instruction")
    require(download(tab, "trial-retest") == trial.save(b, b.blank()), "no new draft in regression file")
    require(download(tab, "guide-save") == raw, "no new draft in original file")
    require("PRIVATE_NEXT_INSTRUCTION" not in tab.url + tab.evaluate("JSON.stringify(localStorage)"),
            "an unconfirmed edit stays in the active page only")
    tab.select_option("#trial-reader", "0")
    switch(tab, "cs")
    require(tab.input_value("#trial-reader") == "0", "preserve an explicit first reader")
    selected = trial.regressions(raw, 0)
    data = download(tab, "trial-retest")
    require(data == trial.save(selected, selected.blank()) and b"PRIVATE" not in data, "fresh retest")
    open_panel(tab, "trial-edit")
    tab.click("#trial-again")
    tab.click("#cancel")
    require(download(tab, "guide-save") == raw, "cancel leaves full original intact")
    tab.click("#trial-again")
    tab.click("#confirm")
    tab.wait_for_selector("#trial-copy-1")
    plan, runs = trial.restore(download(tab, "guide-save"))
    require(plan.notes == ["", REMINDERS["cs"]] and runs == plan.blank(NAME), "retry has no replies")
    open_panel(tab, "trial-local")
    require(tab.input_value("#trial-local-engine") == "ollama" and
            not tab.is_checked("#trial-local-schema") and
            all(plan.pin in s for s in tab.locator("#trial-local code").all_text_contents()),
            "a new trial starts with independent settings and a new digest")
    upload(tab, "guide-file", "regression.json", data)
    tab.click("#confirm")
    tab.wait_for_selector("#guide-copy")
    open_panel(tab, "trial-local")
    require(all(selected.pin in s for s in tab.locator("#trial-local code").all_text_contents()),
            "the single-side retry digest also binds the failed IDs and all controls")
    for i, r in enumerate(selected.arms[0].packet.records):
        require(tab.input_value("#guide-prompt") == r["prompt"], "retained original request")
        tab.select_option("#guide-outcome-0", "timeout")
        tab.click("#guide-next")
    tab.wait_for_selector("#guide-report")
    require(not tab.locator("#guide-history").count(), "avoid biased history for a failure subset")
    tab.locator("#guide-to-retest").press("Enter")
    require(tab.evaluate("document.activeElement.id") == "trial-retest", "jump directly to the single reader")
    tab.select_option("#guide-filter", "targetCases")
    require(tab.locator("#guide-detail-question").is_visible(), "target drilldown")


def masking(browser, data, mobile):
    p, runs = controls()
    for i, c in enumerate(p.base.cases):
        a, b = [r["replies"][i] for r in runs]
        if c["gold"]["status"] == "answer":
            a["output"] = "~~~json\n{}\n~~~"
            b["output"] = "{\n  \"id\": \"x\"\n}"
        else:
            a["output"] = b["output"]
            if c["gold"]["status"] == "conflict":
                b.update(outcome="timeout", output=None)
            else:
                b["output"] = encoded(dict(id="QUESTION-ID", status="answer", value="1",
                                           unit="kg", citations=["K-22"])).decode()
    raw = trial.save(p, runs)
    with isolated(browser, data, mobile=mobile, shortcut="?guide=trial#cs") as tab:
        tab.wait_for_selector("#trial-note-0")
        upload(tab, "guide-file", "local-test.json", raw)
        tab.wait_for_selector("#trial-resolvedUnsafe")
        warning = "#trial-resolvedUnsafe.trial-incomplete small, #trial-resolvedUnsafe .trial-incomplete small"
        w = labels()["cs"]
        require(tab.locator(warning).inner_text() == w["invalidAfter"] + " 2", "lost safety evidence")
        require(tab.locator("#trial-rightOnly strong").inner_text() == "0", "no false improvement")
        tab.select_option("#guide-filter", "allResults")
        index = next(i for i, c in enumerate(p.base.cases) if c["gold"]["status"] == "answer")
        require(index == 0, "practice question first")
        require(tab.locator(".trial-format").all_inner_texts() == [w["markdownFence"], w["lineBreaks"]],
                "two distinct formatting hints")
        require(download(tab, "guide-save") == raw, "format suggestions preserve the original outputs")
        doc = download(tab, "guide-report")
        with isolated(browser, doc, mobile=mobile, scripts=False) as report:
            require(report.locator(".trial-incomplete small").inner_text() == w["invalidAfter"] + " 2",
                    "safety evidence in static report")
            layout(report, "invalid response transition")


def clean_reader(browser, data, mobile):
    p, runs = controls()
    for i, case in enumerate(p.base.cases):
        answer = {k: case["gold"][k] for k in ("status", "value", "unit", "citations")}
        answer["id"] = case["id"]
        runs[1]["replies"][i]["output"] = encoded(answer).decode()
    for both in (False, True):
        if both:
            for a, b in zip(runs[0]["replies"], runs[1]["replies"], strict=True):
                a["output"] = b["output"]
        with isolated(browser, data, mobile=mobile, shortcut="?guide=trial#en") as tab:
            tab.wait_for_selector("#trial-note-0")
            upload(tab, "guide-file", "controls.json", trial.save(p, runs))
            tab.wait_for_selector("#trial-reader")
            require(bool(tab.locator("#guide-to-retest").count()) == (not both), "only link to existing failures")
            if not both:
                tab.locator("#guide-to-retest").press("Enter")
                require(tab.input_value("#trial-reader") == "0", "prefer A if B has no failures")
            tab.select_option("#trial-reader", "1")
            require(not tab.locator("#trial-retest").count() and
                    labels()["en"]["targetCases"] + " 0" in tab.inner_text("#trial-actions"),
                    "explain why the selected arm has no failure file")


def verify(browser, data, *, hosted):
    print("Prompt comparison", "hosted" if hosted else "offline", flush=True)
    masking(browser, data, hosted)
    clean_reader(browser, data, hosted)
    with isolated(browser, data, mobile=hosted, shortcut="?guide=trial#cs") as tab:
        tab.wait_for_selector("#trial-note-0")
        for code in LANGUAGES:
            switch(tab, code)
            require(tab.input_value("#trial-note-1") == REMINDERS[code], "localized example " + code)
            layout(tab, "trial " + code)
        switch(tab, "cs")
        p, runs = controls()
        tab.fill("#trial-note-0", "Private draft")
        upload(tab, "guide-file", "replacement.json", trial.save(p, runs))
        tab.click("#cancel")
        require(tab.input_value("#trial-note-0") == "Private draft", "cancel import protects draft instructions")
        tab.fill("#trial-note-0", "")
        tab.fill("#guide-name-0", NAME)
        tab.fill("#trial-note-1", "")
        tab.click("#guide-start")
        require(tab.locator("#notice").is_visible(), "cannot start with two identical instructions")
        tab.fill("#trial-note-1", NOTE)
        tab.click("#guide-start")
        tab.wait_for_selector("#trial-copy-1")
        local(tab, p)
        raw = comparison(tab, p, runs)
        exports(tab, browser, p)
        retest(tab, raw)
