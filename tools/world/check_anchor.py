"""Verify the read-only interactive archive against every individual research record."""
from __future__ import annotations

import json
from urllib.parse import parse_qs, urlsplit

from veritas.protocol import digest
from veritas.world import LANGUAGES, trial
from .anchor import ROUTES, TABLES
from .guide import labels
from .check_ui import download, isolated, require, layout, switch


def url(model, table, code, case="", *, guide="anchor", routes=ROUTES):
    case_arg = "&case=" + case if case else ""
    return f"?guide={guide}&table={table}&reader={routes[model]}&set={code}{case_arg}#cs"


def reference(raw, table):
    plan, runs = trial.restore(raw)
    _, report = trial.evaluate(raw)
    groups = sorted({c["group"] for c in plan.base.cases})
    require(len(groups) == 12, "one public label per selector")
    short = {group: f"{table[0]}{n:02}" for n, group in enumerate(groups, 1)}
    expected = []
    for i, c in enumerate(plan.base.cases):
        expected.append(dict(case=short[c["group"]], question=c["question"],
                             rows=[r["id"] for r in plan.base.rows],
                             prompts=[arm.packet.records[i]["prompt"] for arm in plan.arms],
                             replies=[r["replies"][i]["output"] for r in runs],
                             passed=[r["items"][c["id"]]["passed"] for r in report["runs"]]))
    return sorted(expected, key=lambda x: x["case"])


ALL = """() => {
  const values=[], get=k=>document.querySelector(k), all=k=>[...document.querySelectorAll(k)];
  for(let n=0;n<12;n++) {
    const next=get('#guide-pagerNext');
    values.push({case:new URLSearchParams(location.search).get("case"),
      question:get('.guide-question').textContent,
      rows:all('#guide-evidence tbody th').map(e=>e.textContent),
      prompts:[get('#trial-detail-0').value,get('#trial-detail-1').value],
      replies:all('.guide-side pre').map(e=>e.textContent),
      passed:all('.guide-side').map(e=>e.classList.contains('positive'))});
    if(next.disabled) break;
    next.click();
  }
  return values;
}"""


def all_pairs(browser, data, result, mobile, *, guide="anchor", routes=ROUTES, tables=TABLES):
    # The six views of any single model fit under the browser's URL update budget.
    for model in routes:
        shortcut = url(model, tables[0], "cs", guide=guide, routes=routes)
        with isolated(browser, data, mobile=mobile, shortcut=shortcut) as tab:
            for n, table in enumerate(tables):
                for code in (("en", "cs") if n % 2 else ("cs", "en")):
                    tab.wait_for_selector("#anchor-save")
                    for key, value in (("table", table), ("code", code)):
                        if tab.input_value("#anchor-" + key) != value:
                            tab.select_option("#anchor-" + key, value)
                            tab.wait_for_selector("#anchor-save")
                    saved = result["sessions"][f"{model}/{table}/{code}"]
                    query = parse_qs(urlsplit(tab.url).query)
                    require(query["guide"] == [guide] and query["reader"] == [routes[model]]
                            and query["table"] == [table]
                            and query["set"] == [code], "shareable research selector")
                    if query["case"] != [table[0] + "01"]:
                        # A language switch keeps the selected question. Return to the first one.
                        tab.select_option("#guide-filter", "allResults")
                    actual = tab.evaluate(ALL)
                    expected = reference(saved, table)
                    require(actual == expected, f"recorded evidence for {model}/{table}/{code}")
                    require(download(tab, "anchor-save") == saved, "view export matches exact archive")
                    require(not tab.locator("#guide-add,#guide-history,#guide-join,#guide-file,#guide-save").count(),
                            "recorded answers stay read-only")
            require(tab.evaluate("localStorage.length") == 0, "archive browsing must not save scores")


def verify(browser, data: bytes, *, hosted, result):
    original = "D/probes/en"
    raw = result["sessions"][original]
    total = result["summary"]["total"]
    all_pairs(browser, data, result, mobile=not hosted)
    with isolated(browser, data, mobile=True, shortcut=url("D", "probes", "en", "p07")) as tab:
        tab.wait_for_selector("#anchor-save")
        require(tab.evaluate("document.activeElement.id") == "guide-detail-question", "direct case focus")
        require("p07" in tab.inner_text("#guide-detail-question"), "deep link to chosen pair")
        require(download(tab, "anchor-save") == raw, "linked model")
        for key in ("fixed", "lost", "new_unsafe", "resolved_unsafe"):
            require(tab.inner_text("#anchor-total-" + key) == str(total["changes"][key]), "all pairs " + key)
        prior = sum(r["new_unsafe"] and bool(r["A"]["failure"]) for r in result["verdicts"])
        if prior:
            warning = tab.locator(".anchor-overview dt:has(+ #anchor-total-new_unsafe) div")
            require(warning.inner_text() == f'{labels()["cs"]["invalidBefore"]} {prior}', "invalid A in study")
        numbers = tab.locator(".anchor-exact .stat").all_inner_texts()
        require(numbers == [f'{total[k]["exact"][0]} / 360' for k in "AB"], "study-wide matched counts")
        for code in (LANGUAGES if not hosted else ("de", "ar", "ja")):
            switch(tab, code)
            layout(tab, "recorded trial " + code)
            require(tab.input_value("#anchor-code") == "en" and "p07" in tab.inner_text("#guide-detail-question"),
                    "interface language cannot change the measured question")
        switch(tab, "cs")
        for compact in (True, False):
            tab.set_checked("#guide-summary-only", compact)
            html = download(tab, "guide-report").decode()
            require("Anchor-72 II" in html and f"{original}/test.json · SHA-256 · {digest(raw)}" in html,
                    "identify the exact public packet")
            require(("<pre" not in html) and ('class="gr-item"' in html) != compact,
                    "no raw replies in the default report")
            require("undefined" not in html and "<script" not in html, "plain report labels")
            if not compact:
                with isolated(browser, html.encode(), scripts=False) as report:
                    codes = report.locator(".gr-item h3 > bdi:first-of-type").all_text_contents()
                    require(codes == [f"p{i:02}" for i in range(1, 13)], "use the guide's public question order")
                require(download(tab, "anchor-save") == raw, "report must preserve the collection order")
        tab.select_option("#anchor-model", "E")
        tab.wait_for_selector("#anchor-save")
        require("p07" in tab.inner_text("#guide-detail-question"), "model change keeps the selected question")
        tab.select_option("#anchor-code", "cs")
        tab.wait_for_selector("#anchor-save")
        require("p07" in tab.inner_text("#guide-detail-question"), "question translation keeps the selector")
        new_raw = result["sessions"]["E/probes/cs"]
        require(download(tab, "anchor-save") == new_raw, "changed model and question language")
        tab.click("#anchor-begin")
        tab.wait_for_selector("#trial-copy-1")
        plan, _ = trial.restore(new_raw)
        require(download(tab, "guide-save") == trial.save(plan, plan.blank()), "retest opens without any past replies")
        require(parse_qs(urlsplit(tab.url).query) == {"guide": ["trial"]}, "leave archived identifiers behind")
        layout(tab, "blank copy of the archived inputs")
    with isolated(browser, data, shortcut="?guide=anchor&case=constructor&reader=__proto__&table=x&set=y#fr") as tab:
        tab.wait_for_selector("#anchor-save")
        require(download(tab, "anchor-save") == result["sessions"]["A/ferries/en"], "unknown selector fallback")
        tab.click("#guide-return")
        tab.wait_for_selector("#guide-start")
        require(parse_qs(urlsplit(tab.url).query) == {"guide": ["1"]}, "clear replay selectors")
        tab.click("#guide-anchor")
        tab.wait_for_selector("#anchor-save")
    print("All 360 matched pairs, 720 displayed replies and 30 recorded trial exports verified", hosted, flush=True)
