"""Check both Meter sessions against the shipped browser scorer and PDF preview."""
from pathlib import Path
import shutil
import sys

from playwright.sync_api import sync_playwright

from tools.world.check_guide import verify_report, view
from tools.world.check_ui import download, isolated, require, upload
from tools.world.page import page
from veritas.world import guided


def main(source):
    source = Path(source)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=shutil.which("google-chrome")
                                     or shutil.which("chromium"), chromium_sandbox=True)
        try:
            for code in ("cs", "en"):
                raw = (source / "results" / (code + ".json")).read_bytes()
                project, report = guided.evaluate(raw)
                counts = [run["summary"]["passed"] for run in report["runs"]]
                for hosted in (False, True):
                    with isolated(browser, page(hosted=hosted), mobile=hosted, shortcut="?guide=1#" + code) as tab:
                        view(tab, "guide-start")
                        upload(tab, "guide-file", "meter.json", raw)
                        view(tab, "guide-report")
                        require(download(tab, "guide-save") == raw, "first replies or order changed")
                        tab.select_option("#guide-filter", "allResults")
                        checked = set()
                        for q in range(12):
                            if q:
                                tab.locator("#guide-pagerNext").click()
                            prompt = tab.input_value("#guide-detail-prompt")
                            row, = [r for r in project.packet.records if r["prompt"] == prompt]
                            require(row["id"] not in checked, "question repeated")
                            checked.add(row["id"])
                            for i, run in enumerate(report["runs"]):
                                passed = tab.locator(".guide-side").nth(i).evaluate(
                                    "e=>e.classList.contains('positive')")
                                require(run["items"][row["id"]]["passed"] == passed, "browser verdict differs")
                        tab.locator("#guide-full").set_checked(True)
                        data = download(tab, "guide-report")
                        verify_report(browser, data, 12, full=True)
                        require(b"private-" not in data, "excluded field reached report")
                        if not hosted:
                            target = source / "reports" / (code + ".html")
                            target.parent.mkdir(exist_ok=True)
                            with target.open("xb") as f:
                                f.write(data)
                        print("Verified", code, "hosted" if hosted else "offline", counts, browser.version)
        finally:
            browser.close()


if __name__ == "__main__":
    main(sys.argv[1])
