"""Audit all 18 public recordings and the equal-estimate examples in both browser builds."""
from __future__ import annotations

from urllib.parse import parse_qs, urlsplit

from experiments.places import collect
from veritas.protocol import digest
from veritas.world import LANGUAGES, trial

from .check_anchor import all_pairs, url
from .check_ui import download, isolated, layout, require, switch
from .guide import labels
from .places import ROUTES, TABLES

CONFLICTS = {"aurora": ("a12", "2702872", "4804672"), "clayton": ("c12", "1913845", "2013675"),
             "ward": ("w05", "4574590", "0882735")}


def groups(tab, summary):
    matrix = tab.locator("#anchor-groups .review-long tbody tr")
    displayed = matrix.evaluate_all("rows=>rows.map(r=>Array.from(r.cells,x=>x.textContent))")
    labels_seen = [row[0] for row in displayed]
    for field in ("model", "table"):
        for name, result in summary["groups"][field].items():
            title = name.title() if field == "table" else name
            require(labels_seen.count(title) == 1, "one group per " + title)
            row = displayed[labels_seen.index(title)]
            actual = [int(x) for x in row[1:]]
            expected = [result["pairs"], result["A"]["exact"][0], result["B"]["exact"][0],
                        *(result["changes"][k] for k in ("fixed", "lost", "net_exact"))]
            require(actual == expected, "group label or counts changed for " + title)


def selected(tab, table):
    case, left, right = CONFLICTS[table]
    require(parse_qs(urlsplit(tab.url).query)["case"] == [case] and
            case in tab.inner_text("#guide-detail-question"), "equal-value selector")
    require(tab.evaluate("document.activeElement.id") == "guide-detail-question", "question focus")
    gold = tab.inner_text(".guide-key")
    require(left in gold and right in gold, "both codes in the expected decision")


def verify(browser, data: bytes, *, hosted, result):
    total = result["summary"]["total"]
    all_pairs(browser, data, result, mobile=not hosted, guide="places", routes=ROUTES, tables=TABLES)
    start = url("S", "aurora", "en", "a12", guide="places", routes=ROUTES)
    words = labels()
    with isolated(browser, data, mobile=True, shortcut=start) as tab:
        tab.wait_for_selector("#anchor-save")
        selected(tab, "aurora")
        require("Places-72" in tab.inner_text("#heading"), "identify the selected study")
        matrix = tab.locator("#anchor-groups")
        matrix.locator("summary").first.click()
        groups(tab, result["summary"])
        options = tab.locator("#anchor-model option").all_text_contents()
        require(options == [collect.MODELS[k][0] for k in ("S", "M", "L")], "public model order")
        for key in ("fixed", "lost", "new_unsafe", "resolved_unsafe"):
            require(tab.inner_text("#anchor-total-" + key) == str(total["changes"][key]), "all pairs " + key)
        numbers = tab.locator(".anchor-exact .stat").all_inner_texts()
        require(numbers == [f'{total[k]["exact"][0]} / 216' for k in "AB"], "study-wide matched counts")
        for code in (LANGUAGES if not hosted else ("en", "ar", "ja", "ur")):
            switch(tab, code)
            layout(tab, "Places-72 " + code)
            require(tab.input_value("#anchor-code") == "en" and "a12" in tab.inner_text("#guide-detail-question"),
                    "page language leaves the question unchanged")
            require(words[code]["placesTie"] in tab.text_content("#places-tie"), "local conflict link")
        switch(tab, "en")
        for table in TABLES:
            tab.select_option("#anchor-table", table)
            tab.wait_for_selector("#anchor-save")
            tab.select_option("#guide-filter", "failed")
            tab.click("#places-tie")
            selected(tab, table)
            require(tab.input_value("#guide-filter") == "allResults", "jump clears a restrictive filter")
        tab.select_option("#anchor-model", "L")
        tab.wait_for_selector("#anchor-save")
        tab.select_option("#anchor-code", "cs")
        tab.wait_for_selector("#anchor-save")
        require("w05" in tab.inner_text("#guide-detail-question"), "same case across models and translations")
        saved = result["sessions"]["L/ward/cs"]
        require(download(tab, "anchor-save") == saved, "leading zero and Czech packet")
        for compact in (True, False):
            tab.set_checked("#guide-summary-only", compact)
            raw = download(tab, "guide-report")
            text = raw.decode()
            require("Places-72" in text and "Anchor-72 II" not in text and
                    f"L/ward/cs/test.json · SHA-256 · {digest(saved)}" in text, "study and receipt in report")
            require("<pre" not in text and "undefined" not in text and "<script" not in text, "safe report")
            with isolated(browser, raw, mobile=True, scripts=False) as report:
                layout(report, "Places-72 export")
                order = report.locator(".gr-item h3 > bdi:first-of-type").all_text_contents()
                require(order == ([] if compact else [f"w{i:02}" for i in range(1, 13)]), "export scope and order")
        tab.click("#anchor-begin")
        tab.wait_for_selector("#trial-copy-1")
        plan, _ = trial.restore(saved)
        require(download(tab, "guide-save") == trial.save(plan, plan.blank()), "retest starts without any replies")
        require(parse_qs(urlsplit(tab.url).query) == {"guide": ["trial"]}, "leave public selectors behind")
    story = url("L", "aurora", "cs", "a09", guide="places", routes=ROUTES)
    with isolated(browser, data, shortcut=story.removesuffix("#cs") + "#en") as tab:
        tab.wait_for_selector("#anchor-save")
        require(tab.input_value("#anchor-model") == "L" and tab.input_value("#anchor-code") == "cs"
                and "a09" in tab.inner_text("#guide-detail-question"), "Czech Aurora link in English guide")
        require(tab.locator(".guide-side").evaluate_all(
            "sides=>sides.map(x=>x.classList.contains('positive'))") == [False, True],
            "same number with a corrected citation")
        switch(tab, "cs")
        require(download(tab, "anchor-save") == result["sessions"]["L/aurora/cs"], "Czech guide export")
    with isolated(browser, data, shortcut="?guide=places&case=f08&reader=qwen25-05&table=ferries&set=it#en") as tab:
        tab.wait_for_selector("#anchor-save")
        require(download(tab, "anchor-save") == result["sessions"]["S/aurora/en"], "ignore another study's link")
        tab.click("#guide-return")
        tab.click("#guide-anchor")
        tab.wait_for_selector("#anchor-save")
        require("Anchor-72 II" in tab.inner_text("#heading") and not tab.locator("#places-tie").count(),
                "separate archives")
        tab.click("#guide-return")
        tab.click("#guide-places")
        tab.wait_for_selector("#anchor-save")
        require(download(tab, "anchor-save") == result["sessions"]["S/aurora/en"], "guide entry")
    print("Places-72 checked 216 pairs, 432 displayed replies, 18 exports and three tie examples", hosted, flush=True)
