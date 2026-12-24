"""Reproduce the frozen synthetic stress suite with Python 3.10+ and no dependencies."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

# Each group supplies six similar labels, six possible codes and five readings.
# One label and one code are deliberately left out of the published table.
# The readings are literal strings. Retain all significant signs and trailing zeros.
SUFFIXES = (
    "01 10 11 100 101 110",
    "07 70 77 700 707 770",
    "12 21 112 121 211 212",
    "03 30 33 303 330 333",
)

TABLES = {
    "harbor": [
        ("F", "Ferry|Ferry A|Ferry B|Ferry A1|Ferry A2|Ferry, west",
         "-12.5 cm|-12.50 cm|0.125 m|-0.12 m|0 cm"),
        ("M", "Molo|Molo 1|Molo 10|Molo 11|Molo, jih|Molo, sever",
         "0.41 m|-4.1 cm|-0.041 m|14.0 cm|0.014 m"),
        ("W", "Weir|Weir Mill|Weir Hill|Weir Hill 1|Weir Hill 2|Weir, lower",
         "-0.705 m|7.05 cm|70.5 cm|-7.05 cm|0.075 m"),
        ("V", "Vrata|Vrata I|Vrata II|Vrata III|Vrata, levá|Vrata, pravá",
         "1.02 m|-10.2 cm|0.00 m|0.102 m|10.20 cm"),
    ],
    "kilns": [
        ("A", "Ash|Ash Bay|Ash Bay 1|Ash Bay 11|Ash Day|Ash Grey",
         "9.50 h|9.05 h|590 min|509 min|11 h"),
        ("P", "Pec|Pec 2|Pec 20|Pec 02|Pec, malá|Pec, velká",
         "480 min|8 h|8.0 h|408 min|4.80 h"),
        ("G", "Glaze|Glaze R|Glaze R1|Glaze R2|Glaze B|Glaze B1",
         "6.25 h|625 min|6.20 h|265 min|5.62 h"),
        ("S", "Sova|Sova A|Sova B|Sova B2|Sova B3|Sova, nová",
         "315 min|351 min|3.15 h|5.15 h|3.51 h"),
    ],
    "trams": [
        ("L", "Lake|Lake End|Lake Bend|Lake End A|Lake End B|Lake End, loop",
         "-1.5 min|1.50 min|-15 s|15 s|0 s"),
        ("U", "Úvoz|Úvoz I|Úvoz II|Úvoz, most|Úvoz, škola|Úvoz, pošta",
         "0.25 min|25 s|-0.25 min|-25 s|2.5 min"),
        ("E", "Elm|Elm St|Elm Sq|Elm St N|Elm St S|Elm St, depot",
         "-42 s|-42 s|0.42 min|4.2 min|42 s"),
        ("D", "Dvůr|Dvůr A|Dvůr B|Dvůr B1|Dvůr B2|Dvůr, park",
         "0.0 min|0 s|3.05 min|-3.5 min|35 s"),
    ],
    "apiary": [
        ("H", "Heather|Heather 1|Heather 11|Heather 12|Heather, east|Heather, west",
         "1.250 kg|1250 g|1.025 kg|1025 g|0 kg"),
        ("J", "Jetel|Jetel C|Jetel C1|Jetel C2|Jetel D|Jetel D1",
         "805 g|850 g|0.85 kg|8.05 kg|5.8 kg"),
        ("S", "Sage|Sage Green|Sage Green A|Sage Green B|Sage Grey|Sage Blue",
         "4.20 kg|4.20 kg|4020 g|4200 g|2.40 kg"),
        ("L", "Lípa|Lípa I|Lípa II|Lípa III|Lípa, horní|Lípa, dolní",
         "0 g|3.18 kg|318 g|3.81 kg|3180 g"),
    ],
    "optics": [
        ("R", "Rim|Rim Red|Rim Red 1|Rim Red 10|Rim Red 11|Rim Blue",
         "0.020 mm|-0.020 mm|20 µm|-2.0 µm|0.2 mm"),
        ("C", "Čočka|Čočka A|Čočka A1|Čočka A2|Čočka B|Čočka B2",
         "-105 µm|10.5 µm|0.105 mm|-1.05 mm|0 µm"),
        ("B", "Beam|Beam I|Beam II|Beam III|Beam, narrow|Beam, wide",
         "-0.008 mm|0.080 mm|-80 µm|8 µm|0.8 µm"),
        ("Z", "Zrcadlo|Zrcadlo 3|Zrcadlo 30|Zrcadlo 31|Zrcadlo 03|Zrcadlo 33",
         "-6.25 µm|-6.250 µm|0.0625 mm|-0.625 mm|0.00 mm"),
    ],
    "turbines": [
        ("N", "North|North Ridge|North Bridge|North Ridge A|North Ridge B|North Shore",
         "1.42 MW|1420 kW|1.042 MW|1240 kW|0 kW"),
        ("H", "Háj|Háj I|Háj II|Háj III|Háj, západ|Háj, východ",
         "750 kW|705 kW|0.750 MW|0.075 MW|75 kW"),
        ("P", "Point|Point 4|Point 04|Point 44|Point 40|Point 41",
         "2.065 MW|2.65 MW|2650 kW|2065 kW|265 kW"),
        ("S", "Stráň|Stráň A|Stráň B|Stráň A1|Stráň A2|Stráň, les",
         "0.00 MW|1.90 MW|1.09 MW|1090 kW|1900 kW"),
    ],
    "looms": [
        ("T", "Twill|Twill 1|Twill 10|Twill 11|Twill, fine|Twill, heavy",
         "1.48 m|148 cm|1480 mm|1.84 m|184 cm"),
        ("P", "Plátno|Plátno A|Plátno A1|Plátno A2|Plátno AA|Plátno AB",
         "95.5 cm|955 mm|0.955 m|0.995 m|99.5 cm"),
        ("L", "Linen|Linen Sky|Linen Sea|Linen Sea I|Linen Sea II|Linen Sand",
         "110 cm|1.10 m|1.01 m|1010 mm|1100 mm"),
        ("K", "Kepr|Kepr 5|Kepr 50|Kepr 55|Kepr, šedý|Kepr, šitý",
         "1525 mm|152.5 cm|152.50 cm|1.525 m|125.5 cm"),
    ],
    "cold-store": [
        ("B", "Bay|Bay 1|Bay 10|Bay 11|Bay 01|Bay 101",
         "-18.4 °C|-18.04 °C|-14.8 °C|-18.40 °C|-8.14 °C"),
        ("K", "Komora|Komora A|Komora B|Komora B1|Komora B2|Komora, zadní",
         "0.0 °C|0.05 °C|-0.05 °C|-0.5 °C|0.5 °C"),
        ("C", "Cellar|Cellar East|Cellar West|Cellar West 1|Cellar West 2|Cellar Main",
         "4.07 °C|4.70 °C|7.04 °C|7.40 °C|4 °C"),
        ("S", "Sklad|Sklad I|Sklad II|Sklad III|Sklad, levý|Sklad, pravý",
         "-2.25 °C|-2.25 °C|2.25 °C|2.52 °C|-2.52 °C"),
    ],
}

# Each prompt has one active {id} and one {label}. The optional {old} code,
# {other} label and {reading} always refer to a third, explicitly excluded row.
PROMPTS = {
    "harbor": {
        "en": [
            "I copied {old} by mistake. What water level does {id} record for {label}?",
            "At {label}, use gauge ID {id} for the water level. Disregard my earlier ID {old}.",
            "The name {other} was a transcription error. Read the level for {label} with code {id}.",
            "Check gauge {id} under {label} for the level relative to zero. Ignore the old name {other}.",
            "Leave {old} / {other} out of the tide report. What level is listed for {id} / {label}?",
            "What is the water level at {label} (ID {id})? Exclude the comparison gauge {other} ({old}).",
            "Discard the comparison reading of {reading} at {old}. What level goes with {label} and ID {id}?",
            "Report the signed level for station {id}, named {label}. Ignore the test reading at {other} ({reading}).",
            "Which water level is logged for code {id} and the exact name {label}?",
            "For {label} with station ID {id}, give the level in the original unit.",
            "The gauge listed as {old} ({other}, {reading}) was withdrawn from the comparison. Read the level at {label} ({id}).",
            "Give the level at {id} named {label}. We no longer need the figure for {old}, so leave it out.",
        ],
        "cs": [
            "V poznámkách škrtni kód {old}. Jakou výšku hladiny uvádí stanice {label} s kódem {id}?",
            "U stanice {id} s názvem {label} potřebuji stav hladiny. Původní kód {old} neplatí.",
            "Název {other} jsem opsal špatně. Jaký je stav vody pro kód {id} a název {label}?",
            "Jak vysoko je hladina podle záznamu {label} pod ID {id}? Dřívější název {other} ignoruj.",
            "Srovnávací stanici {other} ({old}) vynech. Jaký stav vody patří k názvu {label} a kódu {id}?",
            "Zjisti výšku hladiny pro ID {id} a název {label}. Vyřaď z porovnání stanici {old} / {other}.",
            "Kontrolní údaj {reading} ze stanice {other} neber v úvahu. Jaký stav je u ID {id} s názvem {label}?",
            "Pro stanici {label} s kódem {id} opiš hladinu včetně znaménka. Údaj {reading} u {old} vynech.",
            "Co uvádí tabulka o výšce hladiny u názvu {label} a ID {id}?",
            "Pro záznam {id} označený {label} potřebuji hladinu v původní jednotce.",
            "Ze srovnání vypadla stanice {old} ({other}) s údajem {reading}. Jaká je hladina u {id} s názvem {label}?",
            "K měření u názvu {label} a kódu {id} dohledáš stav vody? Záznam {old} vynech, ten už mám.",
        ],
    },
    "kilns": {
        "en": [
            "Scratch the old kiln number {old}. How long was the firing at {label}, kiln {id}?",
            "Give the firing time for kiln {id} with the name {label}. My first code, {old}, was wrong.",
            "Ignore the draft name {other}. How long did kiln {id} run under the name {label}?",
            "Look up the firing duration for {label} and code {id}. Cross out the earlier label {other}.",
            "Set aside the trial run at {other} ({old}). How long was the cycle at {label} ({id})?",
            "What duration is shown for {id} / {label}? Leave out the comparison kiln {old} / {other}.",
            "Omit the control cycle at {old} lasting {reading}. Read the duration for kiln {id}, marked {label}.",
            "How long was the firing at {label}, ID {id}? Discard the trial figure of {reading} for {other}.",
            "For {label} with kiln code {id}, copy the firing time without converting units.",
            "Which cycle length is recorded against kiln {id} and name {label}?",
            "How long was the firing at {id} ({label})? The comparison at {old} ({other}, {reading}) was withdrawn.",
            "Leave kiln {other} off the worksheet. Enter the firing duration for {label} under code {id}.",
        ],
        "cs": [
            "Kód {old} je překlep. Jak dlouho trval výpal v peci {id} označené {label}?",
            "Pro pec {label} pod číslem {id} zjisti délku výpalu. Původní číslo {old} škrtni.",
            "Označení {other} z návrhu neplatí. Jaká je délka výpalu pro pec {label} s ID {id}?",
            "Kolik času zabral výpal u kódu {id} a názvu {label}? Dřívější název {other} přeskoč.",
            "Vynech kontrolní pec {old} ({other}). Dohledej dobu výpalu u pece {id} s označením {label}.",
            "Jak dlouho běžela pec {label} s kódem {id}? Údaje z pece {other} ({old}) ignoruj.",
            "Zkušební dobu {reading} pro {other} vyřaď. Jaká doba je v řádku pro {label} a kód {id}?",
            "Potřebuji délku cyklu pece {id} jménem {label}. Měření {reading} z pece {old} vynech.",
            "U ID {id} s přesným názvem {label} opiš délku výpalu i s jednotkou.",
            "Jakou dobu výpalu uvádí záznam {label} s identifikátorem {id}?",
            "Jak dlouhý byl cyklus pece {label} s kódem {id}? Porovnání s pecí {old} ({other}, {reading}) jsme zrušili.",
            "Vynech pec {other}, tu už mám zpracovanou. Jak dlouho trval výpal v peci {id} s názvem {label}?",
        ],
    },
    "trams": {
        "en": [
            "Delete {old} from my notes. What departure offset is logged for stop {id} named {label}?",
            "For {label} with stop ID {id}, report the departure offset. I gave you {old} in error.",
            "Drop the draft stop name {other}. What departure deviation is recorded at {label}, code {id}?",
            "Read the schedule offset for stop {id} / {label}. Disregard its earlier name {other}.",
            "Exclude the comparison stop {other} ({old}). What offset does the log give for {id} ({label})?",
            "How far off schedule was the departure at {label} ({id})? Ignore the comparison with {old} / {other}.",
            "Discard the trial departure at {old} with offset {reading}. Check the offset for {label} under {id}.",
            "Give the signed departure deviation at {id}, stop name {label}. Skip the comparison at {other} ({reading}).",
            "What is the recorded departure offset for stop code {id} and exact name {label}?",
            "At {label}, stop ID {id}, how far off schedule was the tram? Keep the sign and unit.",
            "The comparison at {old} ({other}, {reading}) has been withdrawn. Give the departure offset for {label} ({id}).",
            "Check the departure deviation at stop {id} called {label}. Skip stop {old}, which is already in the report.",
        ],
        "cs": [
            "V rozpisu je chybně {old}. Jaká je odchylka odjezdu na zastávce {label} s kódem {id}?",
            "Opiš odchylku od jízdního řádu u ID {id} s názvem {label}. Původní ID {old} ignoruj.",
            "Starý název {other} škrtni. Jaká je odchylka odjezdu u kódu {id} a názvu {label}?",
            "U zastávky {label} s číslem {id} zjisti odchylku odjezdu. Název {other} už neplatí.",
            "Srovnávací zastávku {old} / {other} přeskoč. Jakou odchylku má odjezd z místa {label} pod ID {id}?",
            "Jak moc se odjezd u {id} ({label}) lišil od plánu? Vynech údaje ze zastávky {other} ({old}).",
            "Odchylku {reading} z místa {other} nepočítej. Jakou odchylku uvádí záznam {id} s názvem {label}?",
            "Pro zastávku {label} s ID {id} potřebuji odchylku odjezdu. Kontrolní údaj {reading} u {old} vynech.",
            "Jaká odchylka odjezdu patří k názvu {label} a identifikátoru {id}?",
            "Najdi odchylku odjezdu u kódu {id} a názvu {label} včetně znaménka a jednotky.",
            "Srovnání se zastávkou {old} ({other}, {reading}) jsme zrušili. Zjisti odchylku odjezdu u {id} s názvem {label}.",
            "U zastávky {label} pod ID {id} doplň odchylku odjezdu. Zastávku {old} už mám, tu přeskoč.",
        ],
    },
    "apiary": {
        "en": [
            "I mistyped the hive ID as {old}. How much honey came from {label}, hive {id}?",
            "Read the harvest weight for hive {id} named {label}. Strike the earlier number {old}.",
            "The label {other} was an error. What honey yield is recorded under {id} with label {label}?",
            "How much honey did {label} with hive ID {id} yield? Ignore the old name {other}.",
            "Leave the comparison hive {old} / {other} out. What was the yield at {label} ({id})?",
            "Find the harvest weight at {id} ({label}). Disregard the comparison with {other} ({old}).",
            "Skip the sample of {reading} from {other}. What did hive {id}, labelled {label}, produce?",
            "Give the yield for {label} under code {id}. Exclude the control harvest of {reading} at {old}.",
            "For the hive named {label} with code {id}, copy the honey yield in the listed unit.",
            "How much honey is credited to ID {id} with the exact hive name {label}?",
            "What yield is on record for hive {id} ({label})? The comparison with {old} ({other}, {reading}) was cancelled.",
            "Leave {other} out of the harvest log. How much honey should I enter for {label} with hive number {id}?",
        ],
        "cs": [
            "Číslo {old} jsem spletl. Jaký výnos medu je u úlu {id} s názvem {label}?",
            "Kolik medu se získalo z úlu {label} s kódem {id}? Dřívější kód {old} škrtni.",
            "Označení {other} je v poznámce omylem. Jaký výnos má úl {label} s ID {id}?",
            "Pro úl {id} pojmenovaný {label} dohledáš hmotnost medu? Starý název {other} vynech.",
            "Kontrolní úl {other} ({old}) ignoruj. Jaká sklizeň je u čísla {id} a názvu {label}?",
            "U úlu {label} s kódem {id} zjisti výnos medu. Záznam {old} / {other} do toho nezahrnuj.",
            "Měření {reading} z úlu {old} vyřaď. Kolik medu dal úl {label} s číslem {id}?",
            "Najdi hmotnost medu pro kód {id} a jméno {label}. Srovnávací výnos {reading} u {other} vynech.",
            "Jaký výnos medu uvádí řádek s ID {id} a označením {label}?",
            "U názvu {label} s číslem úlu {id} opiš výnos v původní jednotce.",
            "Jaká je sklizeň medu u úlu {label} s číslem {id}? Porovnání s úlem {old} ({other}, {reading}) jsme odvolali.",
            "Úl {other} už mám v přehledu, vynech ho. Jaký výnos patří úlu {id} pojmenovanému {label}?",
        ],
    },
    "optics": {
        "en": [
            "The sample code {old} is a typo. What focus shift is listed for {id} under {label}?",
            "Read the focus shift at {label} with sample ID {id}. Ignore my first ID {old}.",
            "Cross out the provisional name {other}. What focus shift belongs to {label} with ID {id}?",
            "Check the focus shift for sample {id}, named {label}. The earlier name {other} is incorrect.",
            "Set aside reference sample {old} ({other}). Give the focus shift for {id} / {label}.",
            "What shift in focus was measured for {label} ({id})? Exclude the reference {other} ({old}).",
            "Discard the control reading of {reading} at {old}. How far did focus move for {label} under {id}?",
            "For sample {id} labelled {label}, report the focus shift. Skip the trial reading {reading} for {other}.",
            "What focus shift did the lab record for ID {id} and the exact label {label}?",
            "Look up {label} with sample code {id} and copy the signed focus shift with its unit.",
            "The reference data for {old} ({other}, {reading}) were withdrawn. Find the focus shift at {label} ({id}).",
            "What shift in focus corresponds to code {id} with mark {label}? Skip sample {old}, which is already in the log.",
        ],
        "cs": [
            "Vyškrtni původní číslo {old}. Jaký je posun ohniska u vzorku {label} s číslem {id}?",
            "Zjisti posun ohniska pro vzorek {id} s označením {label}. Dřívější kód {old} neplatí.",
            "Jméno {other} bylo v protokolu omylem. Jaký posun ohniska má vzorek {id} s názvem {label}?",
            "U vzorku {label} pod ID {id} potřebuji posun ohniska. Chybné označení {other} ignoruj.",
            "Referenční vzorek {other} ({old}) vynech. O kolik se posunulo ohnisko u vzorku {label} ({id})?",
            "Jaký posun ohniska uvádí protokol pro {id} / {label}? Vyřaď z porovnání vzorek {old} / {other}.",
            "Kontrolní posun {reading} u vzorku {other} přeskoč. Jaký posun je u ID {id} s názvem {label}?",
            "Opiš posun ohniska pro {label} s kódem {id}. Výsledek {reading} ze zkoušky {old} vynech.",
            "Pro označení {label} a číslo vzorku {id} najdi posun ohniska i se znaménkem.",
            "Jaký posun ohniska patří k záznamu {id} jménem {label}?",
            "Srovnávací měření vzorku {old} ({other}, {reading}) jsme stáhli. Jaký je posun ohniska u {id} s názvem {label}?",
            "Ke vzorku {label} pod ID {id} doplň posun ohniska. Údaj pro {old} už je v protokolu, ten vynech.",
        ],
    },
    "turbines": {
        "en": [
            "I entered turbine ID {old} in error. What power was measured at {label} under ID {id}?",
            "What is the output for turbine {id} named {label}? Discard the draft code {old}.",
            "Drop the mistaken name {other}. Read the power output for {id} with turbine name {label}.",
            "For turbine {label} with number {id}, check the output. The old name {other} no longer applies.",
            "Ignore reference turbine {other} ({old}). What output is shown for {label} ({id})?",
            "Get the power reading for {id} / {label}. Exclude the comparison with {old} / {other}.",
            "Omit the trial reading of {reading} from {old}. What power is logged at {id} under {label}?",
            "How much power did {label} produce under code {id}? Disregard the control reading at {other} ({reading}).",
            "Which output does the log give for {label} with turbine code {id}?",
            "For turbine ID {id} and exact name {label}, report the power in the unit shown.",
            "Report the output at {id} ({label}). The comparison figure of {reading} at {old} ({other}) was withdrawn.",
            "Skip turbine {other} as it has a separate report. What is the power output for {label} under code {id}?",
        ],
        "cs": [
            "Identifikátor {old} byl v hlášení chybně. Jaký výkon má turbína {id} s názvem {label}?",
            "Kolik činí výkon turbíny {label} pod kódem {id}? Číslo {old} z návrhu škrtni.",
            "Dřívější název {other} neplatí. Opiš výkon turbíny {label} s ID {id}.",
            "Jaký výkon je u kódu {id} a názvu {label}? Původní označení {other} vynech.",
            "Vynech srovnávací turbínu {old} ({other}). Jaký výkon uvádí měření u turbíny {id} ({label})?",
            "Pro turbínu {label} s číslem {id} dohledáš výkon? Ignoruj záznam {other} / {old} určený k porovnání.",
            "Údaj {reading} z turbíny {other} vyřaď. Jaký výkon je zaznamenaný pro {label} a kód {id}?",
            "Najdi výkon u ID {id} se jménem {label}. Kontrolní hodnotu {reading} z turbíny {old} nepoužívej.",
            "Jaký výkon v původní jednotce uvádí řádek {id} s názvem {label}?",
            "Jaký výkon se naměřil u turbíny {label} označené kódem {id}?",
            "Jaký výkon má turbína {label} s ID {id}? Srovnávací měření {reading} z turbíny {old} ({other}) jsme stáhli.",
            "Turbínu {other} přeskoč, má vlastní výkaz. Jaký výkon mám zapsat k ID {id} a názvu {label}?",
        ],
    },
    "looms": {
        "en": [
            "I misread the roll number as {old}. What fabric width is on file for roll {id} marked {label}?",
            "Find the width of {label} with roll code {id}. Cross out my earlier code {old}.",
            "The pattern name {other} was a mistake. What width is recorded for {label}, roll {id}?",
            "How wide is roll {id} under the name {label}? Ignore the previous name {other}.",
            "Leave sample roll {other} ({old}) out. What is the width for {id} / {label}?",
            "Check the width of {label} with code {id}. Disregard the comparison roll {old} ({other}).",
            "Exclude the sample width of {reading} on roll {old}. How wide is {label} under ID {id}?",
            "Look up the width for {id} marked {label}. Omit the trial measurement for {other} ({reading}).",
            "What width does the mill list for roll ID {id} and pattern name {label}?",
            "For {label} with roll number {id}, copy the fabric width and its original unit.",
            "The comparison with {old} ({other}, {reading}) was cancelled. What is the width for {label} with code {id}?",
            "Copy the fabric width for roll {id} with pattern {label}. Leave out roll {old}, which is on a different order.",
        ],
        "cs": [
            "Číslo {old} v objednávce je omyl. Jakou šířku má látka {label} s číslem role {id}?",
            "Zjisti šířku látky u role {id} se vzorem {label}. Původní kód {old} škrtni.",
            "Název vzoru {other} vynech, je chybný. Jaká šířka je u role {id} s názvem {label}?",
            "Jak široká je látka {label} na roli {id}? Předchozí označení {other} už neplatí.",
            "Zkušební roli {old} / {other} vyřaď. Jakou šířku uvádí tabulka pro vzor {label} na roli {id}?",
            "U role {id} označené {label} potřebuji šířku látky. Nezahrnuj do toho srovnávací roli {other} ({old}).",
            "Šířku {reading} ze vzorku {other} ignoruj. Jaká je šířka u čísla {id} a vzoru {label}?",
            "Najdi šířku pro vzor {label} s ID role {id}. Kontrolní údaj {reading} u role {old} přeskoč.",
            "Pro látku {label} s kódem role {id} opiš šířku včetně jednotky.",
            "Jakou šířku má role {id} s přesným názvem vzoru {label}?",
            "Srovnání s rolí {old} ({other}, {reading}) jsme zrušili. Jak široká je látka na roli {id} se vzorem {label}?",
            "U vzoru {label} s číslem role {id} doplň šířku látky. Roli {old} vynech, patří do jiné objednávky.",
        ],
    },
    "cold-store": {
        "en": [
            "I wrote down {old} incorrectly. What air temperature was logged in {label}, room {id}?",
            "Check the temperature in room {id} with the name {label}. Strike the old room number {old}.",
            "Delete the mistaken label {other}. How warm was room {id} under the label {label}?",
            "What temperature was recorded for {label} with code {id}? Ignore the draft name {other}.",
            "Set aside the reference room {old} / {other}. Give the temperature in {label} ({id}).",
            "What temperature does the log show for {id} ({label})? Exclude the comparison room {other} ({old}).",
            "Discard the control reading of {reading} from {other}. What temperature is shown for {id} and name {label}?",
            "Read the temperature at {label} under ID {id}. Skip the test reading of {reading} in room {old}.",
            "For the room named {label} with ID {id}, report the signed temperature and unit.",
            "Which air temperature is on record for code {id} and exact room name {label}?",
            "What was the air temperature in {id} ({label})? The comparison reading for {old} ({other}, {reading}) was withdrawn.",
            "Skip room {other} as it has a separate log. Which temperature goes with {label} and room code {id}?",
        ],
        "cs": [
            "Kód {old} byl v zápisu omylem. Jaká je teplota vzduchu v místnosti {id} s názvem {label}?",
            "Opiš teplotu pro místnost {label} s číslem {id}. Chybné číslo {old} ignoruj.",
            "Původní označení {other} škrtni. Jakou teplotu naměřili v místnosti {label} pod kódem {id}?",
            "Jaká teplota je u ID {id} a názvu {label}? Dřívější název {other} už neplatí.",
            "Vynech srovnávací místnost {other} ({old}). Najdi teplotu u záznamu {id} označeného {label}.",
            "Kolik stupňů bylo v místnosti {label} s ID {id}? Údaje z kontrolní místnosti {old} / {other} vyřaď.",
            "Zkušební měření {reading} z místnosti {old} přeskoč. Jaká teplota je u názvu {label} a kódu {id}?",
            "Pro místnost {id} se jménem {label} dohledáš teplotu? Kontrolní hodnotu {reading} u {other} vynech.",
            "Jaká teplota vzduchu je zapsaná pod kódem {id} a názvem {label}?",
            "U místnosti {label} s číslem {id} opiš teplotu včetně znaménka a jednotky.",
            "Jaká je teplota v místnosti {label} pod číslem {id}? Srovnávací údaj pro {old} ({other}, {reading}) jsme stáhli.",
            "Místnost {other} vynech, má vlastní záznam. Kolik stupňů je v místnosti {id} označené {label}?",
        ],
    },
}


def token(*parts: str) -> str:
    """Stable identifiers and ordering across Python versions and hash seeds."""
    return hashlib.sha256("\0".join(parts).encode("utf-8")).hexdigest()[:16]


def render(doc, lang, prompt, code, label, excluded, pair, evidence):
    old, other, value, unit = excluded
    quotes = "„{}“" if lang == "cs" else "“{}”"
    text = prompt.format(id=code, label=quotes.format(label), old=old,
                         other=quotes.format(other), reading=f"{value} {unit}")
    uid = "s-" + token(doc, lang, text)
    question = {"id": uid, "doc": doc, "lang": lang, "question": text,
                "query": {"id": code, "label": label}}
    gold = {"id": uid, "pair": pair, "status": ("unknown", "answer", "conflict")[len(evidence)],
            "value": evidence[0][2] if len(evidence) == 1 else None,
            "unit": evidence[0][3] if len(evidence) == 1 else None,
            "citations": [row[0] for row in evidence]}
    return question, gold


def document(doc):
    # Reserve six prompts of each selector order per language. Shuffle them
    # independently of the table, so missing selectors occur in varied contexts.
    prompts = {}
    for lang, texts in PROMPTS[doc].items():
        for label_first in (True, False):
            candidates = [p for p in texts if (p.index("{label}") < p.index("{id}")) == label_first]
            if len(candidates) != 6:
                raise ValueError(f"{doc}/{lang}: unbalanced prompt order")
            prompts[lang, label_first] = sorted(candidates, key=lambda p: token(doc, p))

    table, cases = [], []
    groups = sorted(TABLES[doc], key=lambda group: token(doc, group[0]))
    for n, (stem, names, readings) in enumerate(groups):
        # Shuffle near-neighbor codes and names separately. Each fifth row
        # anchors two unknowns. The sixth code and name are absent from this CSV.
        codes = sorted(SUFFIXES[n].split(), key=lambda s: token(doc, stem, s))
        ids = [f"{stem}-{s}" for s in codes]
        labels = sorted(names.split("|"), key=lambda s: token(doc, stem, s))
        rows = [(code, label, *reading.split()) for code, label, reading in
                zip(ids[:-1], labels[:-1], readings.split("|"), strict=True)]
        rows.sort(key=lambda r: token(doc, r[0]))
        table.extend(rows)

        # A cycle gives four different conflicts per group. The edited selector
        # alternates between groups. Neither language reuses an answer row.
        for i, lang in enumerate(("en", "cs", "en", "cs")):
            anchor, neighbor = rows[i], rows[(i + 1) % 4]
            code, label = anchor[:2]
            excluded = min((r for r in rows if r not in (anchor, neighbor)),
                           key=lambda r: token(doc, code, r[0]))
            prompt = prompts[lang, i >= 2].pop()
            pair = "p-" + token(doc, code)
            cases.append(render(doc, lang, prompt, code, label, excluded, pair, [anchor]))
            if n % 2:
                code = neighbor[0]
            else:
                label = neighbor[1]
            cases.append(render(doc, lang, prompt, code, label, excluded, pair, [anchor, neighbor]))

        for i, lang in enumerate(("en", "cs")):
            code, label = rows[4][:2]
            if (n + i) % 2:
                code = ids[5]
            else:
                label = labels[5]
            prompt = prompts[lang, bool(n // 2)].pop()
            cases.append(render(doc, lang, prompt, code, label, rows[n], None, []))

    table.sort(key=lambda r: token("display", doc, r[0]))
    return table, cases


def build(output: Path) -> None:
    documents = output / "documents"
    documents.mkdir(exist_ok=True, parents=True)
    records = []
    for doc in TABLES:
        table, cases = document(doc)
        records.extend(cases)
        with (documents / f"{doc}.csv").open("w", encoding="utf-8", newline="") as out:
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow(("id", "label", "value", "unit"))
            writer.writerows(table)
    records.sort(key=lambda case: case[0]["id"])
    for column, filename in enumerate(("questions.jsonl", "gold.jsonl")):
        with (output / filename).open("w", encoding="utf-8", newline="\n") as out:
            for case in records:
                out.write(json.dumps(case[column], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="directory for the CSV and JSONL files")
    build(parser.parse_args().out)
