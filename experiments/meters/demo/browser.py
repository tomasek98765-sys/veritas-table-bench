"""Exercise the actual exported pages and the four public replay files."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

from playwright.sync_api import sync_playwright

from tools.world.check_guide import verify_report, view
from tools.world.check_ui import download, isolated, layout, require, shot, upload
from veritas.world import guided


def inspect(browser, folder, shots, code):
    name = "index.html" if code == "en" else "cs.html"
    raw = (folder / name).read_bytes()
    for width in (320, 412, 768, 1320):
        with isolated(browser, raw, mobile=width < 600, scripts=False) as tab:
            tab.set_viewport_size(dict(width=width, height=850))
            require(tab.locator("html").get_attribute("lang") == code, "example locale")
            require(tab.locator("script,img,iframe,object,form,link").count() == 0, "inactive example")
            require(tab.locator(".slots i").count() == 96, "complete comparison")
            require(tab.locator(".trial").count() == 2, "two separate studies")
            require(tab.locator(".slots .ok").count() + tab.locator(".slots .invalid").count()
                    + tab.locator(".slots .miss").count() == 96, "all verdicts marked")
            require(tab.locator("a[download]").count() == 4, "four saved tests")
            require(tab.eval_on_selector(".slots", "el=>getComputedStyle(el).display") == "grid", "CSP style")
            require(tab.eval_on_selector_all(".slots i", "a=>a.every(x=>x.scrollWidth<=x.clientWidth+1)"),
                    "unclipped symbols")
            layout(tab, "Meter page")
            if code == "cs" and width in (320, 1320):
                shot(tab, shots, "meters-" + str(width))
            hrefs = tab.eval_on_selector_all("a[href]", "a=>a.map(x=>x.getAttribute('href'))")
            for path in hrefs:
                if path.startswith(("https://github.com/tomasek98765-sys/veritas-table-bench/",
                                    "https://tomasek98765-sys.github.io/veritas-table-bench/")):
                    continue
                require(path == "#scores" or (folder / path).resolve().is_relative_to(folder.resolve())
                        and (folder / path).is_file(), "link " + path)
            tab.locator(".card summary").focus()
            tab.keyboard.press("Enter")
            require(tab.locator(".card pre").is_visible(), "first response")
            reply = json.loads(tab.inner_text(".card pre"))
            require(reply["value"] == "8.25" and reply["citations"] == [], "first response unchanged")
            tab.locator(".witness summary").click()
            replies = [json.loads(v) for v in tab.locator(".witness pre").all_inner_texts()]
            require(len(replies) == 2 and replies[0]["id"] != replies[1]["id"], "two different questions")
            for item in replies:
                del item["id"]
            require(replies[0] == replies[1] and replies[1]["citations"] == ["VX-14"], "same decision")
            layout(tab, "Meter page with original response")
            require(tab.pdf(format="A4").startswith(b"%PDF-"), "print")
    print("Bilingual overview", code, sha256(raw).hexdigest(), flush=True)


def check_session(browser, folder, slug, code):
    raw = (folder / slug / (code + ".json")).read_bytes()
    session, result = guided.evaluate(raw)
    inputs = (folder / slug / (code + ".html")).read_bytes()
    verify_report(browser, inputs, 12, full=True)
    with isolated(browser, Path("Veritas-Languages.html").read_bytes(),
                  mobile=True, shortcut="?guide=1#" + code) as tab:
        view(tab, "guide-start")
        upload(tab, "guide-file", "saved.json", raw)
        view(tab, "guide-report")
        require(download(tab, "guide-save") == raw, "lossless saved input")
        tab.locator("#guide-full").set_checked(True)
        require(download(tab, "guide-report") == inputs, "same report as first collection")
        print(slug, code, session.packet.sha256, [r["summary"]["passed"] for r in result["runs"]])


def main(folder, shots):
    folder, shots = Path(folder), Path(shots)
    shots.mkdir()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=shutil.which("google-chrome")
                                     or shutil.which("chromium"), chromium_sandbox=True)
        try:
            for code in ("cs", "en"):
                inspect(browser, folder, shots, code)
                for slug in ("smol", "qwen"):
                    check_session(browser, folder, slug, code)
            print("Checked 8 layouts, 4 printed reports and 4 private-file round trips.", browser.version)
        finally:
            browser.close()


if __name__ == "__main__":
    main(*sys.argv[1:])
