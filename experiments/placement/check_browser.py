"""Optional browser test for the locally generated, offline Beroun walkthrough."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil

from . import page
from .audit_inputs import check

WIDTHS = (320, 360, 390, 510, 650, 735, 925, 1024, 1280)


def exercise(tab, data, out, lang):
    get = tab.locator
    other = "cs" if lang == "en" else "en"
    check(get("#app").is_visible() and get("h1:visible").count() == 1, "hidden application")
    check(tab.evaluate("getComputedStyle(document.body).marginTop") == "0px", "missing stylesheet")
    get("#" + lang).click()
    start = data["move"]["score"]["example"]
    before, after = [data["move"]["records"][start[k]] for k in ("before", "after")]

    def fit(mode):
        get("#about").evaluate("n => n.open = true")
        get("#credit").evaluate("n => n.open = true")
        for width in WIDTHS:
            tab.set_viewport_size(dict(width=width, height=920 if width > 640 else 844))
            bad = tab.evaluate("""() => {
                const doc = document.documentElement;
                return [...document.querySelectorAll('main,header,section,button,table,select,.card,.band,pre,h1,h2')]
                  .filter(n => n.getClientRects().length && (n.getBoundingClientRect().right > doc.clientWidth + 1
                      || n.getBoundingClientRect().left < -1 || n.scrollWidth > n.clientWidth + 2))
                  .map(n => [n.id || n.tagName, n.scrollWidth,n.clientWidth]);
            }""")
            check(not bad, f"overflow {lang} {mode} at {width} {bad[:5]}")
            if out and width in (320, 390, 1280):
                tab.evaluate("window.scrollTo(0,0)")
                if width == 1280 and lang == "cs":
                    get("#app").screenshot(path=out / f"{mode}-{lang}-{width}.png")
                else:
                    tab.screenshot(path=out / f"{mode}-{lang}-{width}.png")
        get("#about").evaluate("n => n.open = false")
        get("#credit").evaluate("n => n.open = false")

    def raw():
        for key in ("raw", "prompts"):
            if not get("#" + key).get_attribute("open") == "":
                get("#" + key + " summary").click()

    def close_raw():
        for key in ("raw", "prompts"):
            if get("#" + key).get_attribute("open") is not None:
                get("#" + key + " summary").click()

    def evidence(questions, readers):
        expected = [q["answers"][r][0] for q in questions for r in readers]
        check(get("#log pre").all_text_contents() == expected, "different raw replies")
        prompts = get("#messages pre").all_text_contents()
        check([sha256(m.encode()).hexdigest() for m in prompts] ==
              [q["digest"] for q in questions], "prompt bytes")
        check(get("#table td.required small").count() == len(questions[0]["expected"]) and
              set(get("#table td.required small").all_text_contents()) == set(questions[0]["expected"]), "highlight")

    check(get("#cell").input_value() == "B011" and get("#language").input_value() == "en", "Broumy selection")
    check(get("#cases .q").all_text_contents() == [before["text"], after["text"]], "wording")
    check(get("#cases mark").all_text_contents() == ["Use only the supplied table."] * 2, "wrong marker")
    check(get("#cases .fail").count() == 1 and "48 → 42" in get("#strip").inner_text(), "incorrect pair")
    check(get("#overlap b").all_text_contents() == ["703", "14", "14", "37"], "wrong overlap totals")
    raw()
    evidence([before, after], ["window"])
    fit("move")
    close_raw()
    get("#go").click()
    check(get("#cell").input_value() != "B011" and get("#cases .fail").count() == 1, "next change")
    get("#worked").click()
    get("#reader").select_option("gru")
    evidence([before, after], ["gru"])
    check("48 → 47" in get("#strip").inner_text(), "wrong GRU score")
    get("#go").click()
    check(get("#go").is_disabled(), "one change must disable further jumps")
    get("#language").select_option("cs")
    get("#treatment").select_option("selectors")
    check("29 → 48" in get("#strip").inner_text(), "wrong secondary contrast")
    get("#type").select_option("answer")
    check(get("#go").is_disabled() and get("#table td.required").count() == 1, "all passed")
    get("#worked").click()
    get("#compare").click()
    check(get("#group").input_value() == "split" and get("#filters").is_hidden(), "model comparison")
    raw()
    fit("compare")
    close_raw()
    seen = set()
    for _ in range(28):
        output = get("#log pre").all_text_contents()
        uid = json.loads(output[0])["id"]
        row = data["move"]["records"][uid]
        evidence([row], ["window", "gru"])
        check(get("#single").text_content() == row["text"] and get("#cases .fail").count() == 1, "wrong pair")
        seen.add(uid)
        get("#forth").click()
    check(len(seen) == 28 and get("#counter").inner_text().startswith("1 "), "lost disagreement")
    get("#back").click()
    check(get("#counter").inner_text().startswith("28 "), "reverse navigation")
    for key, n in (("both", 0), ("neither", 2), ("window_only", 1), ("gru_only", 1)):
        get("#group").select_option(key)
        check(get("#cases .fail").count() == n, "wrong verdict count")
    one = get("#single").text_content()
    get("#inspect").click()
    check(one in get("#cases .q").all_text_contents() and get("#reader").input_value() == "window", "lost case")
    get("#cells").click()
    pilot = data["cells"]["records"]["q-c6f7f466d53936f11c9f7d2d"]
    evidence([pilot], ["gru"])
    check(get("#cases .fail").count() == 1 and get("#go").is_disabled(), "Chrustenice")
    for code, correct in [("B007", False), ("B028", False), ("B008", False), ("B036", True)]:
        get(f'#choose button[data-cell="{code}"]').click()
        check(get("#feedback").inner_text().startswith(code) and
              bool(get("#feedback.wrong").count()) != correct, "wrong exercise feedback")
    get("#" + other).click()
    check(get("#choose [aria-pressed=true]").get_attribute("data-cell") == "B036", "lost practice selection")
    check(get("#language").input_value() == "cs" and get("#cases .q").text_content() == pilot["text"],
          "UI translated question")
    get("#" + lang).click()
    raw()
    fit("cells")
    close_raw()
    get("#reader").select_option("both")
    check("0 " in get("#strip").inner_text() and get("#go").is_enabled(), "abstention rule")
    for key in ("next", "prev"):
        get("#" + key).click()
    check(get("#cell").input_value() == "B032", "did not return to selected row")
    get("#cell").select_option("B036")
    get("#treatment").select_option("year")
    check(get("#cases .q").get_attribute("lang") == "cs", "language annotation")
    get("#move").click()
    check(one in get("#cases .q").all_text_contents(), "lost previous selection")
    get("#worked").click()
    print(lang, "OK", len(WIDTHS) * 3, "layouts,", len(seen), "disagreements,", 4, "exercise choices")


def run(file, out, chromium):
    from playwright.sync_api import sync_playwright

    data = page.dataset()
    content = file.read_bytes()
    check(content == page.render(data=data), "test only the exact current default build")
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
