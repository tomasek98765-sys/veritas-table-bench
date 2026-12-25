"""Embed two traceable examples and both preselected comparisons in the offline report."""

from __future__ import annotations

from html import escape
import json

from .audit import ORIGINALS
from .audit_inputs import (READERS, ROOT, SCREENS, check, checked, load_base)
from .verify import RESULTS


def _raw(item, tr):
    rows = []
    for label, replies in item:
        data = "".join(f"<p><b>{reader}</b></p><pre>{escape(reply)}</pre>"
                       for reader, reply in zip(("Window", "GRU"), replies, strict=True))
        rows.append(f"<details><summary>{label}</summary>{data}</details>")
    return "".join(rows)


def highlights(tr):
    report = json.loads(checked(ROOT / "results/omission.json", RESULTS))
    cases = {r["request"]: r for r in map(json.loads,
             checked(ROOT / "results/cases.jsonl", report["cases_sha256"]).splitlines())}
    screens = json.loads(checked(ROOT.parent / "agreement/screens.json", SCREENS))
    source = screens["Districts-576"]
    main = report["by_source"][source["requests_sha256"]]
    signal = report["by_source"][screens["Signal-48"]["requests_sha256"]]
    primary, secondary = (r["rules"]["either"] for r in (main, signal))
    check((primary["caught"], primary["wrong"], primary["false_alarms"], primary["correct"]) == (17, 18, 42, 139)
          and (secondary["caught"], secondary["wrong"], secondary["false_alarms"], secondary["correct"])
          == (2, 4, 1, 10) and main["vs_one_id"]["additional_caught"] == signal["vs_one_id"]["additional_caught"] == 0
          and main["rules"]["next"]["review"] == signal["rules"]["next"]["review"] == 0
          and main["vs_one_id"]["additional_generations"] + signal["vs_one_id"]["additional_generations"] == 684,
          "unsupported omission headline")
    requests, first = load_base("Districts-576", source)
    probes = []
    for reader in READERS:
        data = checked(ROOT / "original" / reader / "responses.jsonl", ORIGINALS[reader][0])
        probes.append({r["id"]: r["output"] for r in map(json.loads, data.splitlines())})

    def card(code, positive, title, explanation):
        uid = primary["first_false_alarm" if positive else "first_residual_error"]
        trial = cases[uid]
        q = json.loads(requests[uid]["prompt"].splitlines()[-1])
        direct = [r[uid]["output"] for r in first]
        cited, = json.loads(direct[0])["citations"]
        check(cited == code and trial["alerts"]["either"] == trial["original_correct"] == positive,
              "wrong example identity")
        variants = [direct] + [[r[trial["probes"][key]["request"]] for r in probes] for key in ("cited", "next")]
        after = [json.loads(x) for x in variants[1]]
        check(after[0]["status"] == "unknown" and (after[1]["citations"] == ["CZ0511"] if positive
              else after[1]["status"] == "unknown") and all(json.loads(x)["citations"] == [code]
              for x in variants[2]), "wrong response after omission")
        selected = next(i for i, row in enumerate(q["rows"]) if row["id"] == code)
        next_code = q["rows"][(selected + 1) % len(q["rows"])]["id"]
        labels = (tr("Original replies", "Původní odpovědi"),
                  tr(f"Without {code}", f"Bez řádku {code}"),
                  tr(f"Without {next_code}", f"Bez řádku {next_code}"))
        return f"""<article class="panel"><h3>{title}</h3>
        <blockquote lang="cs">{escape(q['questions'][0]['question'])}</blockquote>
        <p>{explanation}</p><p class="note"><code>{uid}</code></p>
        {_raw(zip(labels, variants, strict=True), tr)}</article>"""

    negative = card("CZ0632", False, tr("An error that survived", "Chyba, která prošla"),
        tr("Both readers cited the excluded district of Jihlava. Without Jihlava both said unknown. Without its neighbor both repeated the original mistake. Neither check flagged it.",
           "Oba modely citovaly vyloučenou Jihlavu. Bez Jihlavy oba vrátily unknown. Bez sousedního řádku zopakovaly původní chybu. Ani jedna zkouška nevyvolala varování."))
    positive = card("CZ0426", True, tr("A false alarm", "Falešný poplach"),
        tr("Both correctly cited Teplice at 43.1 years. When Teplice disappeared, Window said unknown. GRU repeated 43.1 and cited the excluded Česká Lípa. The check flagged an originally correct answer.",
           "Oba modely správně citovaly Teplice s věkem 43,1 roku. Po odebrání Teplic odpověděl Window stavem unknown. GRU zopakoval 43,1 a citoval vyloučenou Českou Lípu. Kontrola tak označila původně správnou odpověď."))
    return f"""<section id="omission"><div class="kicker">{tr("Follow-up experiment", "Navazující pokus")} · 04</div>
      <h2>{tr("What if we remove a row?", "Co se stane po odebrání řádku?")}</h2>
      <p>{tr("We collected 684 new replies on modified public tables. If the original answer is correct, removing its row should produce unknown. Removing the next row should leave the answer intact. We flagged the original whenever either reader violated either condition.",
             "Na upravených veřejných tabulkách jsme získali 684 nových odpovědí. U správné odpovědi čekáme po odebrání citovaného řádku stav unknown. Když odebereme sousední řádek, odpověď má zůstat stejná. Jakoukoli odchylku u kteréhokoli modelu jsme označili k prověření.")}</p>
      <div class="pair">
        <div class="panel"><h3>Districts-576</h3><span class="stat">17 / 18</span>
        {tr("errors flagged, with 42 false alarms in 139 correct answers. One ID caught the same errors with four more false alarms.",
        "zachycených chyb a 42 falešných poplachů ze 139 správných odpovědí. Jediný kód odhalil stejné chyby a vyvolal o čtyři poplachy navíc.")}</div>
        <div class="panel"><h3>Signal-48</h3><span class="stat">2 / 4</span>
        {tr("errors flagged, with one false alarm in 10 correct answers. One ID caught all four errors with four false alarms.",
        "zachycené chyby a jeden falešný poplach z 10 správných odpovědí. Jediný kód odhalil všechny čtyři chyby se čtyřmi falešnými poplachy.")}</div>
      </div>
      <p class="shift"><b>{tr("The extra calls uncovered no additional original errors.", "Další dotazy neodhalily žádnou další původní chybu.")}</b>
      {tr("Removing the next row alone raised no alerts. The two examples below are the first missed error and the first false alarm in Districts by request ID.",
          "Odebrání sousedního řádku samo nevyvolalo žádné varování. Níže je první přehlédnutá chyba a první falešný poplach podle ID otázky v Districts.")}</p>
      <div class="pair">{negative}{positive}</div></section>"""
