"""Offline accessibility smoke checks on the assembled page. The audit library is never shipped."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from .fixture import build, launch

from .browser import require, visit

AXE = "e9e5863c33a874f09bc01acd9234b7e3c871479f5eef8802fa582544465e6d01"


def audit(page, tag):
    result = page.evaluate("""async () => {
      const result = await axe.run(document, { runOnly: {type:"tag",
        values:["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa","best-practice"]} });
      const issues = rows => rows.map(({id,impact,nodes}) => ({id,impact,total:nodes.length,
        nodes:nodes.slice(0,4).map(n=>({target:n.target,why:n.failureSummary}))}));
      return {version:axe.version,passes:result.passes.length,
        violations:issues(result.violations),manual:result.incomplete.map(x=>x.id),review:issues(result.incomplete)};
    }""")
    return dict(view=tag, **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("axe", type=Path, help="Local copy of axe-core 4.11.0 axe.min.js")
    parser.add_argument("--html", type=Path)
    parser.add_argument("--quick",action="store_true")
    args = parser.parse_args()
    axe = args.axe.read_bytes()
    require(sha256(axe).hexdigest()==AXE,"unexpected audit asset")
    html = build(args.html)
    results=[]
    with sync_playwright() as pw:
        browser = launch(pw)
        profiles=[("cs",1280),("en",360),("ar",390),("bn",960)]
        for code, width in profiles[:1 if args.quick else None]:
            with visit(browser,html,code+"/agent",width=width) as page:
                page.set_default_timeout(12000)
                page.evaluate("() => {\n"+axe.decode("utf8")+"\n}")
                def check(view):
                    results.append(audit(page,f"{code}/{width}/{view}"))
                def open_view(trigger,selector):
                    page.locator(trigger).click()
                    page.locator(selector).first.wait_for()
                check("agent")
                open_view("#legacy-open","#old-select")
                check("recover")
                page.keyboard.press("Escape")
                open_view("#feedback-open","#feedback-idea")
                page.locator("#feedback-idea").click()
                check("feedback draft")
                page.keyboard.press("Escape")
                open_view("#nav-studio","#facts")
                check("studio")
                open_view("#answer-trap","#table-verdict")
                check("feedback")
                open_view("#exports summary", "#share")
                check("export")
                page.keyboard.press("Escape")
                open_view("#table-import","#csv-0")
                open_view("#csv-0-sample","#csv-preview table")
                check("csv")
                open_view("#nav-compare","#compare-outcomes")
                check("comparison")
                open_view("#nav-benchmark","#pilot-small")
                check("pilot")
                open_view("#catalog-citations","#ev-row-R2")
                check("sum citations")
                open_view("#ev-fare","#ev-day-1")
                check("date exception")
                open_view("#ev-day-2","#ev-status.pass")
                check("date control")
                open_view("#ev-large summary","#ev-large pre")
                check("recorded reply")
                open_view("#ev-review-model","#review-case")
                check("citation comparison")
                open_view("#nav-benchmark","#ev-row-R2")
                open_view("#catalog-pilot","#pilot-small")
                open_view("#pilot-example","#review-case")
                check("model record")
                open_view("#nav-benchmark","#pilot-small")
                open_view("#catalog-open","#catalog-domain")
                check("exercise")
        browser.close()
        bad=sum(len(r["violations"]) for r in results)
        print(json.dumps(dict(browser=browser.version,sha256=sha256(html).hexdigest(),requests=0,
                              results=results,issues=bad),indent=2))
        require(not bad, f"{bad} rule violations over {len(results)} views")


if __name__=="__main__":
    main()
