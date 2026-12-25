"""Optional Chromium end-to-end checks for the exact self-contained Names artifact."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil

from . import page
from .audit_inputs import ROOT, check

WIDTHS = (320, 355, 360, 390, 520, 540, 640, 768, 776, 900, 1024, 1280)


def exercise(tab, data, out, lang):
    get = tab.locator
    other = "cs" if lang == "en" else "en"
    get("#" + lang).click()
    start = data["examples"]["conflict"]
    check(get("#app").is_visible() and get("h1:visible").count() == 1, "application failed to start")
    check(tab.evaluate("getComputedStyle(document.body).marginTop") == "0px", "missing stylesheet")
    check(get("html").get_attribute("lang") == lang, "wrong interface language")
    check(get("#question").get_attribute("lang") == "cs", "translated the original question")
    check(get("#question").inner_text() == json.loads(data["records"][start]["prompt"].splitlines()[-1])[
        "questions"][0]["question"], "wrong original prompt")
    check(get("#rows tr").count() == 10 and get("#rows .needed").count() == 0, "table or premature solution")
    check(get("#outcomes article").count() == 0 and not get("#reveal").is_visible(), "premature outcome")

    def fit(mode):
        for width in WIDTHS:
            tab.set_viewport_size(dict(width=width, height=920 if width > 640 else 844))
            bad = tab.evaluate("""() => {
                const doc = document.documentElement;
                return [...document.querySelectorAll('html,main,header,section,button,table,select,.step,.scope,pre,h1,h2,h3,article')]
                  .filter(n => n.getClientRects().length && (n.getBoundingClientRect().right > doc.clientWidth + 1
                      || n.getBoundingClientRect().left < -1 || n.scrollWidth > n.clientWidth + 2))
                  .map(n => [n.id || n.tagName, n.scrollWidth,n.clientWidth]);
            }""")
            check(not bad, f"overflow {lang} {mode} at {width} {bad[:8]}")
            if out and width in (320, 390, 1280):
                tab.evaluate("window.scrollTo(0,0)")
                if mode == "open":
                    tab.screenshot(path=out / f"{mode}-{lang}-{width}.png")
                else:
                    get(".sheet").screenshot(path=out / f"{mode}-{lang}-{width}.png")

    def evidence(uid):
        record = data["records"][uid]
        check(get("#reference").text_content() == uid, "wrong selection")
        check(get("#input").text_content() == record["prompt"], "prompt changed")
        check(get("#transcripts pre").all_text_contents() ==
              [record["answers"][k]["text"] for k in data["readers"]], "changed raw reply")
        check(get("#outcomes .good").count() == sum(a["passed"] for a in record["answers"].values()), "bad score")
        check(set(get("#rows .needed td.code").all_text_contents()) == set(record["expected"]["citations"]),
              "wrong evidence row")

    fit("open")
    get("#unknown").click()
    check(get("#message").get_attribute("class") == "bad", "failed quiz answer passed")
    get("#conflict").click()
    check(get("#message").get_attribute("class") == "good", "correct conflict rejected")
    evidence(start)
    check(get("#outcomes .good").count() == 2, "wrong first decisions")
    get("#" + other).click()
    evidence(start)
    get("#" + lang).click()
    get("#en").click()
    get("#parallel summary").click()
    twin = next(r for r in data["records"].values() if r["target"] == "531626" and r["lang"] == "en"
                and r["context"] == "across" and not r["same"])
    check(get("#translation").text_content() == json.loads(twin["prompt"].splitlines()[-1])[
        "questions"][0]["question"], "translation is not the matching English wording")
    evidence(start)
    get("#parallel summary").click()
    get("#" + lang).click()
    fit("answered")
    get("#raw summary").click()
    get("#original summary").click()
    get("#jump summary").click()
    get("#method summary").click()
    get("#reproduce summary").click()
    get("#credit summary").click()
    get("#town").select_option("549681")
    get("#variant").select_option("complete")
    get("#identity").select_option("same")
    get("#language").select_option("en")
    check("Orlík nad Vltavou" in get("#question").inner_text() and
          get("#question").get_attribute("lang") == "en", "direct selection")
    check(get("#rows tr").count() == 2, "wrong local assignment")
    tab.evaluate("() => {for (const el of document.querySelectorAll('details')) el.open = true}")
    fit("expanded")
    tab.evaluate("() => {for (const el of document.querySelectorAll('details')) el.open = false}")
    get("#before").click()
    evidence(data["examples"]["primary"]["local"])
    get("#pair").click()
    evidence(data["examples"]["primary"]["extended"])
    check(get("#rows .needed").count() == 0, "unknown should cite no rows")
    get("#unknown").click()
    check(get("#message").get_attribute("class") == "good", "correct unknown rejected")
    get("#pair").click()
    get("#answer").click()
    check(get("#message").get_attribute("class") == "good", "correct count rejected")
    get("#hide").click()
    check(not get("#reveal").is_visible() and get("#input").text_content() == "", "did not hide results")
    get("#skip").click()
    evidence(data["examples"]["primary"]["local"])
    get("#diff").click()
    check(get("#counter").inner_text() == "1 / 17", "wrong difference count")
    get("#prev").click()
    check(get("#counter").inner_text() == "17 / 17", "broken wraparound")
    get("#next").click()
    get("#language").select_option("cs")
    check(get("#counter").inner_text().endswith("/ 5"), "Czech differences")
    get("#language").select_option("en")
    check(get("#counter").inner_text().endswith("/ 12"), "English differences")
    get("#compare").click()
    check(get("#counter").inner_text() == "1 / 16", "wrong matched losses")
    ten = get("#reference").text_content()
    question = get("#question").inner_text()
    check(get("#rows tr").count() == 10, "wrong pooled table")
    get("#pair").click()
    check(get("#rows tr").count() == 2 and get("#question").inner_text() == question, "unmatched prompt")
    get("#pair").click()
    evidence(ten)
    get("#view").select_option("invalid")
    check(get("#counter").inner_text().endswith("/ 7"), "invalid reply count")
    check(get("#outcomes .bad").count() > 0, "invalid answer lost")
    # Traverse every prompt, all verdicts and highlight sets in the rendered page.
    get("#before").click()
    ids = tab.evaluate("""() => {
        const d=JSON.parse(document.getElementById("data").textContent);
        const get=k=>document.getElementById(k);
        const all=q=>[...document.querySelectorAll(q)];
        const visited=[];
        for (let i=0;i<240;i++) {
          const key=get("reference").textContent, r=d.records[key];
          const prompt=JSON.parse(r.prompt.split("\\n").at(-2));
          const serial=a=>JSON.stringify(a);
          const expected=prompt.rows.map(x=>[x.label,x.id,x.value]);
          const seen=all("#rows tr").map(tr=>[tr.querySelector("th").firstChild.nodeValue,
                                               ...[...tr.querySelectorAll("td")].map(x=>x.textContent)]);
          const cited=all("#rows .needed td.code").map(c=>c.textContent).sort();
          if (get("input").textContent!==r.prompt || serial(seen)!==serial(expected)
             || get("question").textContent!==prompt.questions[0].question
             || serial(cited)!==serial([...r.expected.citations].sort())
             || all("#transcripts pre").some((n,j)=>n.textContent!==r.answers[d.readers[j]].text)
             || all("#outcomes .badge").some((n,j)=>n.classList.contains("good")!==r.answers[d.readers[j]].passed))
             throw new Error("changed prompt or verdict "+key);
          visited.push(key);
          get("next").click();
        }
        return visited;
    }""")
    check(ids == data["order"], "incorrect traversal")
    for selector, name, original in [("a[download]", "Names-240.zip", page.PACKET), ("#saveCredit", "CREDIT-NAMES.txt", ROOT / "CREDIT.txt")]:
        with tab.expect_download() as waiting:
            get(selector).click()
        file = waiting.value
        check(file.suggested_filename == name and file.path().read_bytes() == original.read_bytes(), "altered download")
        file.delete()
    print(lang, "OK", len(WIDTHS) * 3, "layouts, 240 prompts, 960 replies, 2 original downloads")


def run(file, out, chromium):
    from playwright.sync_api import sync_playwright

    data = page.dataset()
    content = file.read_bytes()
    check(content in (page.render("cs", data=data), page.render("en", data=data)), "test only a current build")
    if out:
        out.mkdir(parents=True, exist_ok=False)
    problems = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=chromium)
        print("Chromium", browser.version, "offline")
        context = browser.new_context(offline=True, viewport=dict(width=1280, height=920))
        for lang in ("cs", "en"):
            tab = context.new_page()
            tab.set_default_timeout(4000)
            tab.on("pageerror", lambda e: problems.append(str(e)[:160]))
            tab.on("request", lambda r: problems.append("network request " + r.url[:64]))
            tab.on("console", lambda m: problems.append(m.text[:160]) if m.type == "error" else None)
            tab.set_content(content.decode())
            check(not problems, str(problems[:4]))
            exercise(tab, data, out, lang)
            check(not problems, str(problems[:4]))
            tab.close()
        browser.close()
    print("0 network requests or script errors", sha256(content).hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--file", type=Path, required=True)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--chromium", default=shutil.which("chromium"))
    args = cli.parse_args()
    run(args.file, args.out, args.chromium)
