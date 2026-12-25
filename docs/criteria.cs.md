# Co se změní, když vynecháme citace?

[English](criteria.md) · [Původní návrh studie](../experiments/districts/DESIGN.md) · [Popis modelů](../experiments/signal48/MODELS.md) · [Data ČSÚ](../experiments/districts/CREDIT.txt)

Na stejných 576 otázkách o okresech zvládl **GRU o 31 případů víc než Window**. Kdyby kontrola zcela vynechala pole citací, prošly by o tři odpovědi víc modelu Window. Všech 1 152 původních odpovědí zůstalo beze změny. Pro skóre je závazná přesná shoda.

![GRU vede o 31 přesných odpovědí a po kontrole pouhého formátu citací o 13. Při úplném vynechání citací vede Window o 3.](demo/criteria.cs.svg)

## Rozpor, u kterého chybí druhý řádek

Otázka `q-0de8916c7e4342abf36542ef` zní *Jaký byl k 1. lednu 2025 průměrný věk obyvatel okresu „Děčín“ (kód CZ0413)?* Kód patří Sokolovu. Rozpor jsme do otázky vložili záměrně. Oba modely ho odhalily. [Window](../experiments/districts/original/window/responses.jsonl) citoval Děčín dvakrát. [GRU](../experiments/districts/original/gru/responses.jsonl) uvedl oba okresy.

| Údaj z otázky | Kód | Průměrný věk v letech k 1. lednu 2025 |
| --- | --- | ---: |
| Název okresu · Děčín | CZ0421 | 43,7 |
| Kód okresu · Sokolov | CZ0413 | 43,5 |

Takto odpověděl Window při prvním pokusu.

~~~json
{"id":"q-0de8916c7e4342abf36542ef","status":"conflict","citations":["CZ0421","CZ0421"],"value":null,"unit":null}
~~~

Samotné rozpoznání rozporu nedokládá, že model našel i druhý okres. Původní verdikt ověříš s Pythonem 3.10 nebo novějším v důvěryhodné kopii zdrojů či ve složce **developer** výzkumného ZIPu.

~~~sh
python -BS -m veritas study explain --suite experiments/districts/frozen/suite --packet experiments/districts/frozen/Districts-576.zip --run experiments/districts/original/window --run experiments/districts/original/gru --request q-0de8916c7e4342abf36542ef --language cs
~~~

## Jak se změnil náskok

Oba modely dostaly u každého případu totožnou tabulku i otázku. Všechny tři kontroly počítají všechny pokusy. Vyžadují správné rozhodnutí a u číselných odpovědí přesnou hodnotu s jednotkou. V ostatních případech musí být místo hodnoty i jednotky `null`.

| Pravidlo | Window | GRU | Oba | Jen Window | Jen GRU | Ani jeden |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Přesné řádky a platný formát | 401 | 432 | 369 | 32 | 63 | 112 |
| Platný formát bez porovnání citovaných řádků | 481 | 494 | 453 | 28 | 41 | 54 |
| Úplné vynechání pole citací | 507 | 504 | 483 | 24 | 21 | 48 |

- Bez porovnání řádků by prošlo dalších 80 odpovědí Window a 62 odpovědí GRU. U číselných dotazů mělo správnou hodnotu a jednotku s chybnou citací 40 odpovědí Window a 20 odpovědí GRU. Zbývajících 40 a 42 případů tvořily rozpory s chybnými citacemi.
- Úplné vynechání pole citací by uznalo dalších 26 odpovědí Window a 10 odpovědí GRU. Ve všech těchto případech model u rozporu zopakoval tentýž řádek. Rozdíl 16 tak změní náskok GRU o 13 na náskok Window o tři.
- Špatný identifikátor otázky, chybné rozhodnutí, neplatný JSON, chybějící odpověď i další chyby mimo pole citací nadále znamenají neúspěch. Diagnostika žádný výstup neopravuje ani nemění původní verdikt.

## Stane se to i u ostatních sad?

Tento rozbor jsme zvolili až po prohlédnutí chyb. Použili jsme všechny původní studie v balíčku se dvěma měřenými systémy. Window a GRU jsou malé lokálně trénované jazykové modely. Bayes a Tree jsou klasifikátory. Z těchto výsledků nelze soudit na výkon GPT. Některé sady využívají stejná data a otázky. Každý řádek posuzuj zvlášť.

| Sada | Systémy A · B | Otázky | Přesně A · B | Platný formát A · B | Bez citací A · B |
| --- | --- | ---: | ---: | ---: | ---: |
| Districts-576 | Window · GRU | 576 | 401 · 432 | 481 · 494 | 507 · 504 |
| Signal-48 | Window · GRU | 48 | 28 · 28 | 31 · 30 | 32 · 30 |
| Filters-756 | Window · GRU | 756 | 701 · 754 | 701 · 754 | 706 · 754 |
| Order-1512 | Window · GRU | 1512 | 1439 · 1504 | 1439 · 1504 | 1481 · 1510 |
| Territories-80 | Bayes · Tree | 80 | 52 · 48 | 54 · 48 | 54 · 48 |
| Tables-576 | Bayes · Tree | 576 | 350 · 264 | 354 · 264 | 354 · 264 |
| Depots-864 | Bayes · Tree | 864 | 574 · 524 | 622 · 524 | 622 · 524 |
| Wordings-5184 | Bayes · Tree | 5184 | 3473 · 3209 | 3755 · 3209 | 3755 · 3209 |

K obrácení původního náskoku došlo jen u Districts. U Signal začínaly oba modely shodně. Když vždy vynecháme otázky na jednu z dvanácti dvojic okresů, zbude 528 otázek. Při přesné kontrole vede GRU o 20 až 36 odpovědí. Při vynechání citací vede Window o jednu až šest. Řádky ve zdrojových tabulkách zůstávají. Tyto přepočty využívají z velké části stejné otázky, takže nejde o nezávislé vzorky.

**Záleží i na formulaci.** U 288 přímých dotazů vede GRU podle všech tří pravidel. U dalších 288 dotazů se zákazem použití konkrétního řádku dosáhly oba modely 150 přesných odpovědí. Bez kontroly citací má Window 234 a GRU 218. Výsledný rozdíl závisí na složení otázek. Z náskoku tří případů nelze vyvozovat obecnou převahu.

## Jak rozbor zopakovat bez internetu

Vyber nové výstupní složky. První příkaz ověří osm původních dvojic měření, znovu sestaví oba grafy a nezávisle přepočítá všechny případy Districts z uložených zadání a prvních odpovědí. Druhý porovná dva uložené běhy veřejného zadání Order.

~~~sh
python -BS -m experiments.criteria --out runs/criteria
python -BS -m tools.compare_checks --task order-1512 --first experiments/order/original/window --second experiments/order/original/gru --out runs/order-checks
~~~

Otevři **runs/criteria/SUMMARY.md** a v téže složce **Districts-576/CHECKS.md**. Každý soubor **pairs.jsonl** uvádí u každé otázky nejpřísnější splněné pravidlo pro oba systémy. **checks.json** obsahuje otisky obou popisů běhů, odpovědí i dvojic výsledků. Ve **Districts-576/subsets.json** najdeš všech dvanáct přepočtů a rozdělení podle formulace, roku a shody věku. Očekávaný SHA-256 souboru **runs/criteria/SHA256SUMS** je `42f17d2011d54e7d353861ef2b522a116511896b7349321415c5a13798efa646`.

U nových veřejných příspěvků [ověř původ a nastavení](submissions.md#recompute-a-contribution) a zadej složky v uvedeném pořadí. Pokud příspěvek označí veřejně dostupnou sadu jako dosud neznámou, kontrola ho odmítne. Historický přepočet zachovává původní záznamy z doby měření. U [nově registrované studie](fresh-study.cs.md) se dvěma účastníky přidej k **tools.fresh_study score** volbu `--compare-checks`. Ve výsledné složce otevři **criteria/CHECKS.md**. Spolu s rozborem zachovej plán, popisy systémů, údaje o zdrojích a původní přísné vyhodnocení.
