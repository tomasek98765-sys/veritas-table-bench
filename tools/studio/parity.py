"""Verify the standalone JS checker in sandboxed Chromium without network access."""
from hashlib import sha256
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from .fixture import launch

from tests.test_studio_ledger import cases
from veritas.studio import digest, evaluate, reader, seal

ROOT = Path(__file__).resolve().parents[2]


def main():
    directory = ROOT / "veritas/studio/web"
    network, errors = [], []
    vectors = list(cases())
    results = []
    with sync_playwright() as pw:
        browser = launch(pw)
        try:
            context = browser.new_context(offline=True, service_workers="block")
            page = context.new_page()
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            scripts = [(directory / f"{n}.js").read_text(encoding="utf-8") for n in ("contracts","ledger")]
            context.route("https://veritas.invalid/", lambda route: route.fulfill(
                status=200, content_type="text/html; charset=utf-8", body="<!doctype html><title>Test</title>"))
            context.route("**/*", lambda route: route.fallback() if route.request.url=="https://veritas.invalid/"
                          else (network.append(route.request.url), route.abort()))
            page.goto("https://veritas.invalid/")
            for script in scripts:
                page.add_script_tag(content=script)
            for i in range(0,len(vectors),30):
                batch = vectors[i:i+30]
                expected=[dict(report=seal(evaluate(c,t)),reader=reader(c)) for c,t in batch]
                payload=[dict(task=seal(c),trace=seal(t)) for c,t in batch]
                js="""async batch => Promise.all(batch.map(async row => {
                    const c = await VeritasFile.unseal(row.task, VeritasFile.CASE);
                    const t = await VeritasFile.unseal(row.trace, VeritasFile.TRACE);
                    return {report:await VeritasFile.seal(await VeritasLedger.evaluate(c,t)),
                            reader:await VeritasLedger.reader(c)};
                }))"""
                got=page.evaluate(js, payload)
                if expected!=got:
                    raise RuntimeError(f"Different Chromium result in batch starting at {i}")
                results.extend(v["report"]["sha256"] for v in expected)
            if errors or network:
                raise RuntimeError("Unexpected error or request")
            print(json.dumps(dict(browser=browser.version,comparisons=len(results),reports=digest(results),
                network=len(network),assets=[sha256(s.encode()).hexdigest() for s in scripts]),indent=2))
        finally:
            browser.close()


if __name__=="__main__":
    main()
