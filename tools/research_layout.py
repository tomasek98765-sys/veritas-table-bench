"""Exercise the local menus, reports and paired explorer without a server or saved profile."""

from __future__ import annotations

import argparse
from pathlib import Path

from .audit_citations import require
from .collection_guides import GUIDES
from .collection_links import Navigation
from .research import GUIDES as NEW_GUIDES
from .research_page import TASKS

WIDTHS = (320, 360, 390, 600, 768, 864, 865, 914, 1024, 1280)
PAGES = ("index", "classifiers", "explore/Agreement", "explore/Filters", "explore/Review", "explore/Beroun",
         "explore/Names",
         *("guides/" + name for name in (*GUIDES, *NEW_GUIDES)))


def paired(tab, lang):
    """Keep question language independent of UI language. Test raw and parsed evidence."""
    numbers = tab.locator("#numbers strong")
    questions = tab.locator("#comparison .question")
    original = questions.all_text_contents()
    require(len(original) == 2 and "name “Benešov”, code 530743" in original[0]
            and "code 530743, name “Benešov”" in original[1], "wrong initial pair")
    require(numbers.all_text_contents() == ["45/54", "1/54"], "wrong matched English counts")
    for selected in ("cs" if lang == "en" else "en", lang):
        tab.locator(f'button[data-ui="{selected}"]').click()
        require(tab.locator("html").get_attribute("lang") == selected
                and tab.locator(f'[data-ui="{selected}"]').get_attribute("aria-pressed") == "true"
                and questions.all_text_contents() == original, "UI switch changed the reader inputs")
    tab.locator("#language").select_option("cs")
    require(numbers.all_text_contents() == ["54/54", "54/54"] and tab.locator("#changed").is_disabled(),
            "wrong Czech subset")
    tab.locator("#language").select_option("en")
    tab.locator("#reader").select_option("gru")
    require(numbers.all_text_contents() == ["54/54", "52/54"], "reader selector did not change results")
    tab.locator("#reader").select_option("both")
    require(tab.locator(".card.fail").count() == 0, "rule failed on a registered control")
    tab.locator("#condition").select_option("control")
    require(tab.locator("#place option").count() == 54, "incorrect order control count")
    tab.locator("#reset").click()
    tab.locator("#next").click()
    require(questions.all_text_contents() != original, "no next pair")
    tab.locator("#prev").click()
    require(questions.all_text_contents() == original, "previous pair mismatch")
    tab.locator("#changed").click()
    require(tab.locator(".card.fail").count() == 1 and questions.all_text_contents() != original,
            "expected one changed grade")
    tab.locator('[data-study="filters"]').click()
    left, right = questions.all_text_contents()
    require(left == right and "Hulice" in left and "343" in tab.locator(".reply").last.inner_text(),
            "different filtered example")
    tab.locator("#tables > summary").click()
    require(tab.locator("#full tbody tr:visible").count() == 108, "wrong visible rows across two views")
    tab.locator("#reader").select_option("id")
    tab.locator("#condition").select_option("control")
    require(numbers.all_text_contents() == ["27/27", "27/27"] and tab.locator("#place option").count() == 27,
            "repeated controls counted twice")
    tab.locator('[data-study="order"]').click()
    for button in tab.locator(".card details > summary").all():
        button.click()
    require(tab.locator(".card pre:visible").count() == 6 and
            '["530743","530743"]' in tab.locator(".card.fail .raw").inner_text(),
            "expected both original prompts and the duplicate citation")
    require(tab.locator("#full tbody tr:visible").count() == 54, "wrong number of rows in the shared table")


def agreement(tab, lang):
    """Exercise native disclosures and both CSS language controls without navigating."""
    title = tab.locator("main h1")
    require(tab.locator(".dots i").count() == 157 and tab.locator(".case").count() == 118,
            "wrong counts for the shared error report")
    other = "cs" if lang == "en" else "en"
    for selected in (other, lang):
        tab.locator(f'label[for="{selected}"]').click()
        other_title = "en" if selected == "cs" else "cs"
        require(title.locator("." + selected).is_visible() and not title.locator("." + other_title).is_visible(),
                "language switch did not change the report")
    for summary in tab.locator("details.task > summary").all():
        summary.click()
    tab.locator(".case > summary").first.click()
    tab.locator(".case details > summary").first.click()
    require(tab.locator(".case pre:visible").count() == 2, "both saved responses must be inspectable")


def review_sheet(tab, lang, html):
    """Test a local-only practice round trip. Fixtures do not constitute human review."""
    import json
    from .key_review import parse, questions
    from veritas.protocol import Requests, encoded

    root = Path(__file__).resolve().parents[1]
    packet = Requests.load(root / "experiments/signal48/frozen/Signal-48.zip")
    task = questions(packet)
    get = tab.locator
    require(get("#jump option").count() == 48 and get("#practice").is_visible()
            and get("#download").is_disabled(), "expected an empty practice sheet")
    require(get("#rows input:checked").count() == 0 and not get("#decision").input_value()
            and not get("#code").input_value() and not get("#label").input_value(), "preselected answer")
    get("#decision").select_option("conflict")
    get("#rows").get_by_role("button", name="SVP-146", exact=True).click()
    get("#rows").get_by_role("button", name="Felta 451 B", exact=True).click()
    get('#rows input[value="SVP-146"]').check()
    get("#save").click()
    require(get("#jump").is_disabled() and get("#feedback").inner_text() and
            get("#download").is_disabled(), "accepted a one-row conflict")
    other = "cs" if lang == "en" else "en"
    get("#" + other).click()
    require(get("html").get_attribute("lang") == other and get("#label").input_value() == "Felta 451 B"
            and get("#text").inner_text() == task["cases"][0]["question"], "lost draft after language change")
    get("#" + lang).click()
    get('#rows input[value="SVP-861"]').check()
    get("#save").click()
    require(get("#jump").input_value() == "1" and get("#text").get_attribute("lang") == "cs"
            and get("#resume").is_disabled(), "could not advance to the Czech prompt")
    get("#decision").select_option("translation")
    require(get("#terms").is_hidden() and get("#rows input").first.is_disabled(), "mixed answer and concern")
    get("#save").click()
    require(get("#jump").input_value() == "2" and "2 / 48" in get("#count").inner_text(),
            "cannot save a concern")
    get("#show").click()
    partial = get("#json").input_value().encode()
    records = list(parse(partial, task).values())
    require(len(records) == 2 and records[0]["status"] == "conflict" and records[1]["status"] == "translation"
            and set(records[0]["citations"]) == {"SVP-861", "SVP-146"}, "changed exported decisions")
    get("#show").click()
    with tab.expect_download() as downloading:
        get("#download").click()
    download = downloading.value
    require(download.suggested_filename == "review-" + packet.sha256[:12] + "-2.json" and
            download.path().read_bytes() == partial, "download differs from visible JSON")
    tab.set_content(html.decode())
    def resume(data):
        get("#file").set_input_files({"name": "review.json", "mimeType": "application/json", "buffer": data})
        tab.wait_for_function("() => !document.getElementById('decision').disabled")
    resume(partial.replace(packet.sha256.encode(), b"0" * 64))
    require(get("#notice").inner_text() and get("#download").is_disabled(), "accepted a different packet")
    resume(partial)
    require(get("#jump").input_value() == "2" and get("#resume").is_disabled(), "lost progress on reload")
    get("#jump").select_option("0")
    require(get("#decision").input_value() == "conflict" and get("#rows input:checked").count() == 2,
            "could not recover both citations")
    get("#code").fill("invalid")
    get("#save").click()
    require(get("#download").is_disabled(), "accepted an absent literal")
    get("#discard").click()
    require(get("#code").input_value() == "SVP-146", "undo failed")
    get("#pending").click()
    require(get("#jump").input_value() == "2", "wrong next open question")
    # Complete the file with explicit concerns. Coverage is not consent or agreement.
    tab.set_content(html.decode())
    data = json.loads(partial)
    data["entries"].extend(dict(id=c["id"], prompt_sha256=c["prompt_sha256"], status="source",
                                 code=None, label=None, citations=[]) for c in task["cases"][2:-1])
    resume(encoded(data))
    require(get("#jump").input_value() == "47", "wrong final open question")
    get("#decision").select_option("unclear")
    get("#save").click()
    require(get("#pending").is_disabled() and "48 / 48" in get("#count").inner_text()
            and "47" in get("#concerns").inner_text(), "incorrect coverage or flag count")
    get("#show").click()
    require(len(parse(get("#json").input_value().encode(), task)) == 48, "incomplete final file")
    tab.set_content(html.decode())
    get("#help > summary").click()
    require(get("#digest").inner_text() == packet.sha256, "incorrect packet identity")
    get("#help > summary").click()


def check(chromium, root, pictures):
    from playwright.sync_api import sync_playwright

    if pictures:
        pictures.mkdir(parents=True, exist_ok=False)
    problems = []
    count = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=chromium)
        print("Chromium", browser.version)
        context = browser.new_context(offline=True, viewport=dict(width=1280, height=920))
        for name in PAGES:
            for lang, suffix in (("en", ""), ("cs", ".cs")):
                file = name + suffix + ".html"
                raw = (root / file).read_bytes()
                nav = Navigation(raw)
                interactive = ("explore/Filters", "explore/Review", "explore/Beroun", "explore/Names")
                require(nav.scripts == (2 if name in interactive else 0) and nav.lang == lang,
                        "unexpected scripts or language")
                # set_content writes into an existing document. Never let a page's
                # CSP (e.g. the stylesheet hash in Agreement) affect the next test.
                tab = context.new_page()
                tab.set_default_timeout(3000)
                tab.on("pageerror", lambda exc: problems.append("page error " + str(exc)))
                tab.on("request", lambda r: problems.append("unexpected request " + r.url[:64]))
                tab.on("console", lambda m: problems.append(m.text[:120]) if m.type == "error" else None)
                tab.set_content(raw.decode())
                require(tab.evaluate("getComputedStyle(document.body).marginTop === '0px'"),
                        "stylesheet did not apply to " + file)
                require(tab.locator("main h1:visible").count() == 1, "incorrect heading structure " + file)
                if name == "index":
                    require(tab.locator(".measure").count() == 2, "missing chart")
                    tab.locator("#packets > summary").click()
                    displayed = tab.locator("#packets li a:first-child:visible")
                    require([link.get_attribute("href") for link in displayed.all()]
                            == ["explore/reader-tasks/" + label + ".zip" for label, _, _ in TASKS],
                            "missing or reordered reader downloads")
                if name == "explore/Names":
                    tab.locator("#conflict").click()
                    require(tab.locator("#rows tr.needed").count() == 2 and
                            tab.locator("#outcomes .good").count() == 2, "wrong Olešná example")
                if name == "explore/Agreement":
                    agreement(tab, lang)
                if name == "explore/Filters":
                    paired(tab, lang)
                if name == "explore/Review":
                    review_sheet(tab, lang, raw)
                for width in WIDTHS:
                    tab.set_viewport_size(dict(width=width, height=900 if width > 640 else 844))
                    dims = tab.evaluate("""() => {
                      const root = document.documentElement;
                      const bounds = node => node.getBoundingClientRect();
                      const crossings = [...document.querySelectorAll('a, button, select, h1, h2, h3, summary, p, pre, li, th, td, .legend > div > div')]
                        .filter(n => n.getClientRects().length && !n.closest('.scroll, .sr'))
                        .filter(n => bounds(n).left < -1 || bounds(n).right > innerWidth + 1
                            || n.clientWidth && n.scrollWidth > n.clientWidth + 2)
                        .map(n => [n.tagName, n.innerText.slice(0,30)]).slice(0,4);
                      const top = [...document.querySelectorAll('header a, header label')];
                      const collision = top.some((a,i) => top.slice(i+1).some(b => {
                        const x=bounds(a), y=bounds(b);
                        return Math.min(x.bottom, y.bottom)>Math.max(x.top,y.top)+1 &&
                               Math.min(x.right,y.right)>Math.max(x.left,y.left)+1;
                      }));
                      return [root.scrollWidth - root.clientWidth, crossings, collision];
                    }""")
                    if dims[0] > 1 or dims[1] or dims[2]:
                        problems.append(f"{file} at {width} · {dims}")
                    if name == "explore/Agreement":
                        require(tab.evaluate("""() => [...document.querySelectorAll('.legend > div > div')]
                            .every(d => d.clientHeight <= parseFloat(getComputedStyle(d).lineHeight)*2 + 1
                                      && getComputedStyle(d).display === 'block')"""),
                                f"legend wraps too far in {file} at {width}")
                    if pictures and name == "index" and width in (320, 390, 1280):
                        tab.evaluate("window.scrollTo(0, 0)")
                        tab.screenshot(path=pictures / f"home-{lang}-{width}.png")
                        tab.locator("#results").screenshot(path=pictures / f"chart-{lang}-{width}.png")
                    if pictures and name == "explore/Agreement" and width in (320, 390, 1280):
                        tab.evaluate("window.scrollTo(0, 0)")
                        tab.screenshot(path=pictures / f"shared-{lang}-{width}.png")
                        tab.locator("#sample").screenshot(path=pictures / f"sample-{lang}-{width}.png")
                    if pictures and name == "explore/Review" and width in (320, 390, 1280):
                        tab.evaluate("window.scrollTo(0, 0)")
                        tab.screenshot(path=pictures / f"review-{lang}-{width}.png")
                        tab.locator(".table").screenshot(path=pictures / f"grid-{lang}-{width}.png")
                    if pictures and name == "explore/Filters" and width in (320, 390, 1280):
                        tab.evaluate("window.scrollTo(0, 0)")
                        tab.screenshot(path=pictures / f"filters-{lang}-{width}.png")
                        tab.locator("#evidence").screenshot(path=pictures / f"rows-{lang}-{width}.png")
                        tab.locator("#reset").click()
                        tab.locator("#comparison").screenshot(path=pictures / f"pair-{lang}-{width}.png")
                        tab.locator('[data-study="filters"]').click()
                        tab.locator("#comparison").screenshot(path=pictures / f"swap-{lang}-{width}.png")
                        tab.locator('[data-study="order"]').click()
                        for item in tab.locator(".card details > summary").all():
                            item.click()
                    count += 1
                tab.close()
        context.close()
        browser.close()
    print(f"{count} layouts, {len(problems)} findings")
    for problem in problems[:10]:
        print(problem)
    require(not problems, "layout checks failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="trusted extracted research collection")
    parser.add_argument("--pictures", type=Path)
    parser.add_argument("--chromium")
    args = parser.parse_args()
    check(args.chromium, args.root, args.pictures)
