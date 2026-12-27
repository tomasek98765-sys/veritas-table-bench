"""Verify read-only public shortcuts with the same prompts in both language blocks."""
from __future__ import annotations

import json
from urllib.parse import parse_qs, urlsplit

from veritas.protocol import digest
from veritas.world import LANGUAGES
from .check_ui import download, isolated, layout, require, switch


def all_questions(browser, data: bytes, registered: dict):
    """Check all public case links through the rendered user controls, including row order."""
    for code, block in registered.items():
        with isolated(browser, data, mobile=True, shortcut=f"?guide=relay&set={code}#cs") as tab:
            tab.locator("#guide-bar-4").wait_for()
            require(tab.input_value("#guide-metric") == "rightNumber", "open citation diagnostic")
            totals = tab.locator(".relay-totals dd").all_inner_texts()
            require(totals == block["totals"], "primary scores must remain visible for all five readers")
            seen = tab.evaluate("""() => {
              const get = k => document.querySelector(k);
              const all = k => [...document.querySelectorAll(k)];
              const observations = [];
              for (let n=0; n<48; n++) {
                const next=get('#guide-pagerNext');
                observations.push({
                  key: new URLSearchParams(location.search).get("case"),
                  question: get('.guide-question').textContent,
                  prompt: get('#guide-detail-prompt').value,
                  rows: all('#guide-evidence tbody th').map(x=>x.textContent),
                  outputs: all('.guide-side pre').map(x=>x.textContent),
                  links: all('.guide-side a,.guide-side pre *').length,
                  passed: all('.guide-side').map(x=>x.classList.contains("positive")),
                  last: next.disabled
                });
                if (next.disabled) break;
                next.click();
              }
              return observations;
            }""")
            require(len(seen) == 48, "all 48 case links reachable")
            for n, item in enumerate(seen):
                key = f"r{n + 1:02d}"
                prompt, outcomes = block["links"][key]
                body = json.loads(prompt.splitlines()[-1])
                index = block["requests"].index(prompt)
                expected = dict(key=key, question=body["questions"][0]["question"], prompt=prompt,
                                rows=[r["id"] for r in body["rows"]], links=0, last=(n == 47), passed=outcomes,
                                outputs=[reader[index] for reader in block["outputs"]])
                require(item == expected, f"display mismatch for {code} {key}")
            require(tab.evaluate("localStorage.length") == 0, "archive browsing must not save scores")
            tab.select_option("#guide-filter", "rightNumber")
            tab.select_option("#guide-focus", "3")
            layout(tab, "long citation label with full count " + code)


def verify(browser, data: bytes, *, hosted, registered: dict):
    all_questions(browser, data, registered)
    for mobile in (False, True):
        start = "?guide=relay&set=en&case=r17#cs"
        with isolated(browser, data, mobile=mobile, shortcut=start) as tab:
            def active(case, code):
                tab.locator("#guide-bar-4").wait_for()
                heading = tab.inner_text("#guide-detail-question")
                require(case in heading, f"relay case {case}, found {heading}")
                require(tab.locator(".guide-side").count() == 5, "five public readers")
                require(not tab.locator("#guide-save,#guide-file,#guide-join,#guide-history").count(),
                        "read only")
                require(not tab.locator("main img").count(), "escaped raw strings")
                require(tab.locator("#guide-relay-language").input_value() == code, "prompt language")
                params = parse_qs(urlsplit(tab.url).query)
                require(params == {"guide": ["relay"], "set": [code], "case": [case]}, "public-only link")
                question = tab.locator("#guide-detail-prompt").input_value()
                body = json.loads(question.splitlines()[-1])
                require(body["questions"][0]["lang"] == code, "original prompt")
                n = registered[code]["requests"].index(question)
                for i, reader in enumerate(registered[code]["outputs"]):
                    raw = tab.locator(f"#guide-raw-{i} pre").text_content()
                    require(raw == reader[n], "unchanged reply from the correct row")
                layout(tab, "relay " + case + code)
                return body

            original = active("r17", "en")
            def on_screen(key):
                return tab.locator("#" + key).evaluate(
                    "n=>document.activeElement===n&&n.getBoundingClientRect().top>=-1"
                    "&&n.getBoundingClientRect().bottom<=innerHeight+1")

            require(on_screen("guide-detail-question"), "case link shows the actual question")
            tab.click("#guide-to-metrics")
            require(on_screen("guide-metric"), "return to chart by keyboard")
            require("r17" in tab.inner_text("#guide-to-question"), "named destination")
            tab.focus("#guide-to-question")
            tab.keyboard.press("Enter")
            require(on_screen("guide-detail-question"), "return to named case by keyboard")
            tab.click("#guide-variant-3")
            changed = active("r20", "en")
            require("r20" in tab.inner_text("#guide-to-question"), "update named destination")
            require(original["questions"][0]["id"] == changed["questions"][0]["id"] and
                    original["rows"] == changed["rows"][::-1], "reversal and stable echo")
            tab.select_option("#guide-relay-language", "cs")
            translated = active("r20", "cs")
            require(changed["rows"] == translated["rows"], "same rows in other language")
            require(tab.evaluate("localStorage.length") == 0, "no automatic record of a replay")
            for ui in (LANGUAGES if mobile and not hosted else ["ar", "ja"]):
                switch(tab, ui)
                require(translated == active("r20", "cs"), "interface language cannot change prompt")
            if mobile and not hosted:
                compact = download(tab, "guide-report").decode()
                require("Relay-48" in compact and "<script" not in compact.lower(), "standalone report")
                require(compact.count('class="gr-item"') == 48 and "<pre" not in compact, "48 public outcomes")
                tab.check("#guide-summary-only")
                summary = download(tab, "guide-report").decode()
                require('class="gr-item"' not in summary, "public summary excludes question details")
                for report in (compact, summary):
                    marker = "Relay-48-cs.json · SHA-256 · " + registered["cs"]["digest"]
                    require(report.count(marker) == 1 and registered["en"]["digest"] not in report,
                            "public report matches the packet language, regardless of UI language")
            tab.click("#guide-return")
            require(parse_qs(urlsplit(tab.url).query) == {"guide": ["1"]}, "leave recorded view")
            tab.click("#guide-relay")
            tab.locator("#guide-bar-4").wait_for()
            require("r01" in tab.inner_text("#guide-detail-question"), "recover original public view")
            for key, total in (("unsafe", 32), ("grounded", 32), ("rightNumber", 16),
                               ("order", 24), ("wording", 24), ("allResults", 48)):
                tab.select_option("#guide-filter", key)
                observed = tab.inner_text("#guide-matches .stat")
                require(observed.endswith(f" / {total}"), f"denominator for {key} in {observed}")
    with isolated(browser, data, mobile=True, shortcut="?guide=relay&case=x&set=unknown#de") as tab:
        tab.locator("#guide-bar-4").wait_for()
        require("r01" in tab.inner_text("#guide-detail-question"), "reject unknown selectors")
        require(tab.locator("#guide-relay-language").input_value() == "en", "safe language default")
    print("Both sets of five recorded readers, four views and read-only links OK", hosted, flush=True)


def reference(result):
    from veritas.world import guided
    out = {}
    for code, raw in result["sessions"].items():
        project, mode, runs = guided.restore(raw)
        _, report = guided.evaluate(raw)
        ordered = sorted(project.cases, key=lambda case: (case["selector"], case["variant"]))
        requests = {r["id"]: r["prompt"] for r in project.packet.records}
        links = {f"r{i + 1:02d}": (requests[c["id"]], [r["items"][c["id"]]["passed"] for r in report["runs"]])
                 for i, c in enumerate(ordered)}
        totals = [f'{r["summary"]["passed"]} / {r["summary"]["total"]}' for r in report["runs"]]
        out[code] = {"digest": digest(raw), "links": links, "totals": totals,
                     "requests": [r["prompt"] for r in project.packet.records],
                     "outputs": [[r["output"] for r in reader["replies"]] for reader in runs]}
    return out
