"""Exercise the browser importer, cross-runtime saves, variant proofs and privacy boundaries."""

from __future__ import annotations

from hashlib import sha256
import json

from playwright.sync_api import expect, sync_playwright

from .fixture import build, launch

from veritas.studio import __version__
from veritas.studio.contracts import canonical, loads, seal, unseal
from veritas.studio.projects import MAPPED_PROJECT, restore
from veritas.studio.reference import verified
from veritas.studio.reports import share
from veritas.studio.table_variants import RECIPES, validate_variant
from veritas.studio.tables import reader, row, task as new_task
from veritas.studio.webpage import labels

from .browser import download, layout, require, visit

DATA = ('id;label;value;unit;group;ignore\nA;Praha;8,20;kg;x;SECRET_CELL\n'
        'B;Praha;5,10;kg;x;SECRET_CELL\nC;<script>test</script>;0;kg;y;SECRET_CELL')
LINKS = "id,key,label\nT,x,North\nU,y,South"


def upload(page, data):
    page.locator("#table-open-file").set_input_files(dict(name="table.json", mimeType="application/json", buffer=data))


def staged_input(page, index, text):
    page.locator(f"#csv-{index}-file").set_input_files(
        dict(name="user.csv", mimeType="text/csv", buffer=text.encode()))


def actual(page, key):
    return unseal(loads(download(page, key)))


def examples(page, mobile):
    def activate(name):
        control = page.locator("#" + name)
        if mobile:
            control.tap()
        else:
            control.press("Enter")
    require(page.locator("#key-value").inner_text() == "490 CZK", "expected price")
    activate("answer-trap")
    page.locator("#table-verdict.fail").wait_for()
    layout(page, "wrong citation")
    activate("answer-reference")
    page.locator("#table-verdict.pass").wait_for()
    activate("use-form")
    for field, value in [("value", "490.0"), ("unit", "EUR"), ("ids", "P2")]:
        page.locator("#answer-" + field).fill(value)
    activate("answer-grade")
    page.locator("#table-verdict.fail").wait_for()
    activate("use-json")
    page.locator("#answer-json").fill('{"status":"answer","value":"490","unit":"CZK","citations":["P2"]}')
    activate("answer-grade")
    page.locator("#table-verdict.pass").wait_for()
    page.locator("#answer-json").fill('{"status":"answer","status":"answer","citations":["P2"]}')
    activate("answer-grade")
    page.locator("#table-verdict.fail").wait_for()
    work = download(page, "save-project")
    project = unseal(loads(work))
    task, reports = restore(project)
    require([r["first"]["code"] if r["first"] else None for r in reports] ==
            ["excluded_citation", None, "wrong_unit", None, "invalid_reply"], "five responses")
    require(json.loads(download(page, "share")) == share(reports), "private fields in shared report")
    require(actual(page, "save-case") == task, "case")
    require(actual(page, "save-reader") == reader(task), "reader")
    require(actual(page, "save-answer") == project["records"][-1]["response"], "private answer")
    require(actual(page, "save-key") == verified(task), "answer key")
    page.locator("#cite-row-P2").uncheck()
    page.locator("#task-block").wait_for()
    require(page.locator("#save-reader").count() == 0 and not page.locator("#answer-grade").count(), "blocked")
    layout(page, "blocked problem")
    activate("undo")
    page.locator("#table-verdict.fail").wait_for()
    page.locator("#cite-row-P1").check()
    page.locator("#proof-next").wait_for()
    activate("proof-next")
    expect(page.locator("#key-ids")).to_contain_text("P2", use_inner_text=True, timeout=7500)
    page.locator("#cite-mode").select_option("allow")
    require(actual(page, "save-case")["allow"] == ["P1", "P2", "K8", "H7"], "include mode")
    upload(page, work)
    page.locator("#table-verdict.fail").wait_for()
    require(actual(page, "save-project") == project, "save + restore")
    bad = loads(work)
    bad["content"]["task"]["rows"][1]["value"] = "0"
    upload(page, canonical(bad))
    page.locator("#notice.error").wait_for()
    require(actual(page, "save-project") == project, "checksum failure corrupted project")
    bad = loads(work)["content"]
    bad["records"][-1]["raw"] = '{"other":"tamper"}'
    upload(page, canonical(seal(bad)))
    page.locator("#notice.error").wait_for()
    require(actual(page, "save-project") == project, "raw disagreement accepted")
    for recipe in RECIPES if not mobile else ["conflict", "blank"]:
        page.locator("#variant").select_option(recipe)
        activate("variant-go")
        page.locator("#variant-revert").wait_for()
        record = actual(page, "save-variant")
        child = validate_variant(task, record)
        require(record["recipe"] == recipe, "recipe")
        require(actual(page, "save-key") == verified(child), "child key")
        layout(page, recipe)
        activate("variant-revert")
        page.locator("#variant").wait_for()
    require(actual(page, "save-project") == project, "lost original run")
    return len(reports)


def author(page):
    page.locator("#table-import").click()
    page.locator("#csv-0").fill("id,A,A\n1,2,3")
    page.locator("#csv-0-parse").click()
    page.locator("#csv-0-problem .validation").wait_for()
    require(page.locator("#csv-apply").is_disabled(), "broken CSV was enabled")
    staged_input(page, 0, DATA)
    page.locator("#csv-comma").check()
    page.locator("#csv-preview table").wait_for()
    page.locator("#csv-bridge").check()
    staged_input(page, 1, LINKS)
    expect(page.locator("#csv-preview table")).to_have_count(2, timeout=7500)
    layout(page, "mapped preview")
    require("SECRET_CELL" not in page.locator("#csv-preview").inner_text(), "unmapped cells")
    require(page.locator("#csv-preview script").count() == 0, "active content")
    page.locator("#csv-apply").click()
    page.locator("#task-block").wait_for()
    page.locator("#table-op").select_option("sum")
    expect(page.locator("#key-value")).to_have_text("13.3 kg", use_inner_text=True, timeout=7500)
    layout(page, "aggregate")
    require(page.locator("#key-ids bdi").all_text_contents() == ["A", "B", "T"], "mapping provenance")
    work = download(page, "save-project")
    require(b"SECRET_CELL" not in work and b"ignore" not in work, "unmapped cells exported")
    task, _ = restore(unseal(loads(work)))
    require(verified(task)["value"] == "13.3", "exact arithmetic")
    require(actual(page, "save-reader") == reader(task), "blind input")
    page.locator("#answer-reference").click()
    page.locator("#table-verdict.pass").wait_for()
    safe = download(page, "share")
    require(not any(k in safe for k in (b"SECRET_CELL", b"Praha", b"kg", b"<script>", b"13.3")),
            "unsafe summary")
    page.locator("#table-selector").select_option("all")
    page.locator("#mappings").wait_for(state="detached")
    require(not actual(page, "save-reader")["links"], "unused join was sent")
    page.locator("#table-selector").select_option("join")
    page.locator("#mappings").wait_for()
    page.locator("#table-match").fill("South")
    page.locator("#table-match").press("Enter")
    expect(page.locator("#key-value")).to_have_text("0 kg", use_inner_text=True, timeout=7500)
    page.locator("#table-import").click()
    page.locator("#csv-0").fill("město;množství\nPraha;3")
    page.locator("#csv-0-parse").click()
    page.locator("#csv-0-constant").fill("ks")
    page.locator("#csv-apply").click()
    expect(page.locator("#key-value")).to_have_text("3 ks", use_inner_text=True, timeout=7500)
    require(page.locator("#key-ids").inner_text() == "r2", "generated ID")
    page.locator("#table-import").click()
    page.locator("#csv-0-sample").click()
    page.locator("#csv-preview table").wait_for()
    page.locator("#csv-0").fill("other")
    require(page.locator("#csv-apply").is_disabled(), "stale preview")
    page.locator("#csv-cancel").click()
    expect(page.locator("#key-value")).to_have_text("3 ks", use_inner_text=True, timeout=7500)
    page.locator("#nav-agent").click()
    page.locator("#invoices").wait_for()
    page.locator("#nav-studio").click()
    expect(page.locator("#key-value")).to_have_text("3 ks", use_inner_text=True, timeout=7500)
    return {"joinder": "13.3 kg", "zero": "0 kg", "constant": "3 ks", "generated_id": "r2"}


def live_filter(page, mobile):
    """Editing a filter must neither swallow the next input nor lose the last result."""
    def click(key):
        element = page.locator("#" + key)
        if mobile:
            element.tap()
        else:
            element.click()

    click("answer-trap")
    page.locator("#table-verdict.fail").wait_for()
    old = actual(page, "save-project")
    field = page.locator("#table-match")
    field.fill("A")
    field.press_sequentially("loe XL")
    expect(page.locator("#key-value")).to_have_text("690 CZK", use_inner_text=True, timeout=7500)
    require(field.evaluate("el => el===document.activeElement && el.selectionStart===7"), "lost caret")
    require(page.locator("#table-verdict").count() == 0, "stale verdict")
    click("answer-reference")
    page.locator("#table-verdict.pass").wait_for()
    new = actual(page, "save-project")
    task, reports = restore(new)
    require(task["query"]["match"] == "Aloe XL" and len(reports) == 1, "wrong case")
    require(new["records"][0]["response"]["answer"]["citations"] == ["K8"], "old proof reused")
    click("undo")
    page.locator("#table-verdict.fail").wait_for()
    require(actual(page, "save-project") == old, "typing a single word lost the prior answers")

    field.fill("Aloe XL")
    field.press("Tab")
    expect(page.locator("#table-proof")).to_be_focused(timeout=7500)
    field.fill("Aloe")
    click("answer-value")
    require(page.evaluate("document.activeElement?.id") == "answer-value", "first click lost")
    page.locator("#answer-value").fill("490")
    field.fill("Aloe XL")
    field.fill("Aloe")
    expect(page.locator("#answer-value")).to_have_value("490", timeout=7500)
    for invalid in ("", " Aloe", "A"*257):
        field.fill(invalid)
        page.locator("#match-problem").wait_for()
        require(page.locator("#exports").evaluate("node => node.inert"), "stale export")
        require(page.locator("#answer-grade").evaluate("node => !!node.closest('[inert]')"), "stale grade")
        field.press("Tab")
        require(field.input_value() == "Aloe", "invalid value not restored on blur")
    require(actual(page, "save-case")["query"]["match"] == "Aloe", "invalid input changed saved task")
    field.focus()
    field.evaluate("""el => {
        el.dispatchEvent(new CompositionEvent('compositionstart'));
        el.value='仮';
        el.dispatchEvent(new InputEvent('input',{isComposing:true}));
    }""")
    require(page.locator("#key-value").inner_text()=="490 CZK","intermediate IME text used")
    field.evaluate("""el => {
        el.value='東京';
        el.dispatchEvent(new CompositionEvent('compositionend',{data:el.value}));
    }""")
    page.locator("#key-ids").wait_for(state="attached")
    expect(page.locator("#key-ids bdi")).to_have_count(0, timeout=7500)
    require(actual(page, "save-case")["query"]["match"] == "東京", "composed text lost")


def mapping_policy(page, mode):
    """Prove that a hidden mapping cannot grant a previously forbidden citation."""
    rows = [row("A", "X", "5", "kg", "Y"), row("B", "X", "6", "kg", "Z")]
    c = new_task(rows, selector="join", match="Cold", op="sum",
                 links=[dict(id=k, label="Cold", key="Y") for k in ("U", "V")])
    upload(page, canonical(seal(c)))
    page.locator("#mappings").wait_for()
    if mode == "allow":
        page.locator("#cite-mode").select_option("allow")
    page.locator("#cite-row-U").uncheck()
    expect(page.locator("#key-ids")).to_contain_text("V", use_inner_text=True, timeout=7500)
    page.locator("#table-selector").select_option("all")
    page.locator("#mappings").wait_for(state="detached")
    active = actual(page, "save-reader")
    require(active["links"] == [] and b"Cold" not in canonical(active)
            and "U" not in active["exclude"] and "V" not in (active["allow"] or []), "inactive mapping leaked")
    other = "allow" if mode == "exclude" else "exclude"
    page.locator("#cite-mode").select_option(other)
    page.locator("#answer-reference").click()
    page.locator("#table-verdict.pass").wait_for()
    raw = download(page, "save-project")
    private = unseal(loads(raw))
    detached, scores = restore(private)
    require(private["schema"] == MAPPED_PROJECT and private["mapping_exclude"] == ["U"] and
            scores[0]["status"] == "pass" and detached["links"] == [], "missing private mapping policy")

    def reconnect():
        page.locator("#table-selector").select_option("join")
        page.locator("#mappings").wait_for()
        require(not page.locator("#cite-row-U").is_checked() and page.locator("#cite-row-V").is_checked(),
                "citation ban silently removed")
        require(page.locator("#key-ids bdi").all_text_contents() == ["A", "V"], "wrong join proof")
        require(page.locator("#cite-mode").input_value() == other, "wrong list mode on return")
    reconnect()
    upload(page, raw)
    page.locator("#table-verdict.pass").wait_for()
    reconnect()
    damaged = dict(private, mapping_exclude=["A"])
    upload(page, canonical(seal(damaged)))
    page.locator("#notice.error").wait_for(state="attached")
    require(not page.locator("#cite-row-U").is_checked(), "invalid mapping overwrote the project")
    empty = new_task([row("X", "No group", "54", "kg")], selector="group", match="G", on_missing="report")
    upload(page, canonical(seal(empty)))
    expect(page.locator("#table-match")).to_have_value("G", timeout=7500)
    require(page.locator("#table-selector").input_value() == "group", "wrong filter on empty groups")
    layout(page, "empty group filter")


def feedback_draft(page, language):
    """Keep clipboard tests inside this disposable tab, including permission refusal."""
    words = labels()[language]
    context = f'Veritas Studio {__version__} · {language} · {words["nav_studio"]}'
    page.evaluate("""() => {
        window.copies = [];
        Object.defineProperty(navigator, "clipboard", {value: {
            writeText: async text => { window.copies.push(text); }
        }});
    }""")
    page.locator("#answer-trap").click()
    page.locator("#table-verdict.fail").wait_for()
    page.locator("#use-json").click()
    page.locator("#answer-json").fill("PRIVATE_MODEL_OUTPUT")
    trigger = page.locator("#feedback-open")
    trigger.press("Enter")
    draft = page.locator("#feedback-preview")
    copy = page.locator("#feedback-copy")
    note = page.locator("#feedback-note")
    status = page.locator("#feedback-status")
    require(draft.input_value() == context and not draft.is_editable() and copy.is_disabled(), "initial draft")
    page.locator("#feedback-idea").click()
    page.locator("#feedback-bug").click()
    require(page.locator("#feedback [aria-pressed=true]").count() == 1, "two topics selected")
    text = "Příliš malé <b>písmo</b>\n東京"
    note.fill("  " + text + "  ")
    expected = context + "\n" + words["feedback_bug"] + "\n" + text
    require(draft.input_value() == expected and not page.evaluate("window.copies"), "unexpected content or copy")
    forum = page.locator("#feedback a")
    url = "https://discuss.huggingface.co/t/right-number-wrong-row-would-your-table-qa-metric-catch-it/194910"
    require(forum.get_attribute("href") == url and forum.get_attribute("target") == "_blank"
            and forum.get_attribute("rel") == "noopener noreferrer", "disclosure in forum link")
    copy.click()
    expect(status).to_have_text(words["feedback_copied"])
    require(page.evaluate("window.copies") == [expected], "clipboard differs from preview")
    page.locator("#feedback-bug").click()
    require(draft.input_value() == context + "\n" + text and not status.inner_text(), "stale copy")
    page.evaluate("() => { navigator.clipboard.writeText = async () => { throw new DOMException('Denied') } }")
    copy.click()
    expect(status).to_have_text(words["feedback_manual"])
    require(draft.evaluate("""el => el === document.activeElement && el.selectionStart === 0 &&
            el.selectionEnd === el.value.length"""), "manual copy selection")
    page.keyboard.press("Escape")
    page.locator("#feedback").wait_for(state="detached")
    expect(trigger).to_be_focused()
    trigger.click()
    require(not note.input_value() and draft.input_value() == context, "draft survived close")
    page.locator("#feedback-close").click()
    require(page.locator("#answer-json").input_value() == "PRIVATE_MODEL_OUTPUT" and
            page.locator("#table-verdict.fail").is_visible(), "work changed")
    require(page.evaluate("()=>!localStorage.length && !sessionStorage.length"), "unexpected storage")


def test(browser, html):
    proofs = []
    for width, language in ((1280, "cs"), (360, "en")):
        with visit(browser, html, language + "/studio", width=width, height=610) as page:
            feedback_draft(page, language)
        with visit(browser, html, language + "/studio", width=width) as page:
            mapping_policy(page, "allow" if width < 600 else "exclude")
        with visit(browser, html, language + "/studio", width=width) as page:
            live_filter(page, width < 600)
        with visit(browser, html, language + "/studio", width=width) as page:
            count = examples(page, width < 600)
            result = author(page)
            proofs.append(dict(width=width, language=language, answers=count, **result))
    widths = (320, 375, 390, 580, 600, 780, 801, 920, 1024, 1440)
    for width in widths:
        with visit(browser, html, "cs/studio", width=width) as page:
            require(page.evaluate("()=>document.querySelector('#facts').scrollWidth<=document.querySelector('#facts').clientWidth+1"),
                    (width, "overflowing sample"))
            page.locator("#exports summary").click()
            layout(page, "menu")
            page.keyboard.press("Escape")
            page.locator("#table-import").click()
            page.locator("#csv-0-sample").click()
            page.locator("#csv-preview table").wait_for()
            layout(page, "CSV")
    return dict(viewports=list(widths), author=proofs, filter_edits=[1280,360],
                restored_bans=["allow", "exclude"], external_requests=0)


def main():
    html = build()
    with sync_playwright() as pw:
        browser = launch(pw)
        try:
            print(json.dumps(dict(browser=browser.version, sha256=sha256(html).hexdigest(),
                                  **test(browser, html)), indent=2))
        finally:
            browser.close()


if __name__ == "__main__":
    main()
