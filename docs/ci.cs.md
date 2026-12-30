# Jak zachytit zhoršení čtení tabulek

[English](ci.md) · [Průvodce v prohlížeči](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#cs) · [Hodnocení (EN)](scoring.md)

Použij Python 3.10 nebo novější v kořenovém adresáři zdrojových souborů Veritas od verze 1.6. Stačí standardní knihovna a nové výstupní složky. Po instalaci balíčku můžeš místo `python -BS -m veritas.world` psát `veritas-languages`. Příkaz žádné AI nevolá.

## Vyzkoušej úspěch i chybu

Dvě jednoduchá pravidla dostanou stejných 24 zadání v češtině a angličtině. První věří kódu a získá 12 bodů. Druhé ověří i název a získá všech 24. Tento příklad ověřuje funkci kontroly na umělých odpovědích. Výkon žádné AI tím neměříme.

~~~sh
python -BS -m veritas.world build --demo --languages cs,en --out runs/packet
python -BS -m veritas.world practice --demo --languages cs,en --out runs/controls
python -BS -m veritas.world gate runs/packet/workspace.json --answers runs/controls/practice-id.jsonl runs/controls/practice-both.jsonl --requests-sha256 43bff7a11c496fd66ef8589b51768ddc28c123e5459f4f02dc96706ae704a45f --max-unsupported 0 --max-regressions 0 --out runs/accepted
~~~

Poslední příkaz skončí kódem **0**. Otevři **runs/accepted/gate.json**. Druhé pravidlo přidalo 12 správných odpovědí a žádnou neztratilo. Pro kontrolu opačného výsledku obrať pořadí.

~~~sh
python -BS -m veritas.world gate runs/packet/workspace.json --answers runs/controls/practice-both.jsonl runs/controls/practice-id.jsonl --requests-sha256 43bff7a11c496fd66ef8589b51768ddc28c123e5459f4f02dc96706ae704a45f --max-unsupported 0 --max-regressions 0 --out runs/rejected
~~~

Očekávej kód **1**, dvanáct ztracených správných odpovědí a dvanáct nepodložených čísel. Obě chyby nastaly na stejných dvanácti otázkách. V **runs/rejected/junit.xml** selžou tři ze čtyř kontrol. Chybný formát sledujeme samostatně a body za něj nedáváme.

## Anchor-72

Použij pouze druhou sérii. [Záznam první série](../experiments/anchor/interrupted/README.md) obsahuje přerušený pokus.

Zkontroluj [zveřejněné odpovědi](../experiments/anchor/RESULTS.cs.md) bez modelu. Po ověření všech pokusů načti 12 českých dvojic pro přívozy a konfiguraci A (Qwen2.5-0.5B). Písmeno ve jménu složky označuje model. Písmena v názvech souborů odpovědí označují původní a upravený pokyn.

~~~sh
python -BS -m experiments.anchor.verify --out runs/anchor
python -BS -m veritas.world diagnose runs/anchor/A/ferries/cs/blank.json --answers runs/anchor/A/ferries/cs/captures/A.jsonl runs/anchor/A/ferries/cs/captures/B.jsonl --requests-sha256 28d0511862ee60782a1c3f0d3e155e95d3304b979df11e5ca49e3c56eeba7ad9 --out runs/ferries
python -BS -m veritas.world gate runs/ferries/test.json --requests-sha256 28d0511862ee60782a1c3f0d3e155e95d3304b979df11e5ca49e3c56eeba7ad9 --max-regressions 0 --max-new-unsupported 0 --max-invalid 0 --out runs/ferries-policy
~~~

**Očekávaný návratový kód je 1.** Varianta B uspěla v 0/12 případech. Jedenáct odpovědí bylo neplatných. V české sadě se počet nepodložených čísel nezměnil. V [anglickém případu f08](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&table=ferries&reader=qwen25-05&set=en&case=f08#cs) obě odpovědi uvádějí `0 km` bez citace. Platné ID otázky má pouze B, proto se číslo započítá jen tam. Obě odpovědi selhaly.

Poslední příkaz má záměrně přísné podmínky. I změna mezi dvěma neúspěchy tedy může ovlivnit počet nepodložených čísel. `--max-new-unsupported 0` takový nárůst odmítne. `--max-invalid 0` hlídá i případ, kdy se číslo přestane počítat kvůli neplatnému výstupu B. Soubor **diagnostics.json** je soukromý. Do sdílených výstupů CI dávej pouze zkontrolované souhrny. [Vlastní porovnání a místní běh](prompt-trials.cs.md).

## Relay-48

[Porovnej dvojici modelů z původních odpovědí](../experiments/relay/RESULTS.cs.md) bez nového běhu modelu či API. V kořeni repozitáře spusť `python -BS -m experiments.relay.verify --out runs/relay`. Příkaz ověří všech pět modelů a vytvoří dva testy pro průvodce. Každý jazyk dostane vlastní složku **reader/** pouze se zadáními a složku **captures/** s původními odpověďmi. Průvodce zobrazí výsledky všech pěti modelů. Při automatické kontrole se limity vztahují na poslední model a případná zhoršení se porovnávají s prvním.

## Meter-24

[Otevři čtyři zaznamenané testy](https://tomasek98765-sys.github.io/veritas-table-bench/meters/cs.html) · [Záznamy SmolLM2](https://github.com/tomasek98765-sys/veritas-table-bench/blob/b6ea8dae3305d925419b0cb875c57396a3dc058c/experiments/meters/RESULTS.md#česky) · [Navazující test Qwen3](https://github.com/tomasek98765-sys/veritas-table-bench/blob/studies/guided-meters-qwen-1.4.0/experiments/meters/RESULTS.md#česky)

Veřejná ukázka vznikla v průvodci verze 1.4.0. Dva smyšlené elektroměry ukazují 8,25 kWh. Podle samotného čísla a jednotky nepoznáš, jestli model našel VX-14, VX-41, nebo přehlédl rozpor mezi nimi.

Stáhni si **anglický** test SmolLM2 jako **Meter-24-smol-en.json**. Spusť `python -BS -m veritas.world gate Meter-24-smol-en.json --max-unsupported 0 --max-regressions 0`. Příkaz má skončit kódem **1**. Model B nezískal ani jeden bod a ve 12 otázkách uvedl osm nepodložených čísel. Obě varianty měly nula bodů, takže samotná kontrola zhoršení by problém nezachytila.

Otisk anglických zadání je `0d817212e92a8a814d4f5b9996cd65f2b69d3ae37c4590ba95b0cd5e3802da38`. [Soubor zadání](https://github.com/tomasek98765-sys/veritas-table-bench/blob/b6ea8dae3305d925419b0cb875c57396a3dc058c/experiments/meters/requests.jsonl) obsahuje nejdřív 12 českých otázek a potom stejných 12 v angličtině. K přepočtu nepotřebuješ model.

## Použij vlastní údaje

Ulož si tento příklad v UTF-8 jako **readings.csv**. První sloupec obsahuje dva různé kódy. Rozhoduje úvodní nula.

~~~csv
Key;Reading;Location;Internal
071;99,32;Station A;skip this
71;99,32;Station B;skip this too
~~~

~~~sh
python -BS -m veritas.world build --table readings.csv --separator semicolon --columns Key Location Reading --fixed-unit kPa --decimal-comma --languages en --out runs/readings
~~~

V **runs/readings/reader/requests.jsonl** ověř, že zadání obsahují tři vybrané sloupce a společnou jednotku. Interní poznámky se vynechají. Před předáním souboru AI zkontroluj všechny řádky. Projekt uchovej v soukromí. Před sběrem odpovědí nezávisle ověř SHA-256 připravených zadání a ulož ho v důvěryhodném nastavení. Zachovej pro oba modely stejná zadání a nastavení.

Po dokončení testu v prohlížeči použij **Uložit soukromý test**. První odpovědi včetně chyb nech beze změn. Rozpracovaný test lze znovu otevřít v prohlížeči.

~~~sh
python -BS -m veritas.world gate Veritas-test.json --min-exact 90 --max-invalid 0 --max-unsupported 0 --out runs/checked
~~~

Pro dva až pět modelů přidej `--max-regressions 0`, pokud nechceš přijít ani o jednu dříve správnou odpověď. Do výsledku vstupují všechny otázky. U tří otázek dvě správné na hranici 67 % nestačí.

## Volitelné kontroly v ukázce 1.7

Přepínač `--min-selectors 20` vyžaduje alespoň 20 různých otázek. Více variant a překlady téže otázky počítá jednou. `--max-visible-unsupported 0` zachytí při rozporu nebo chybějících údajích i čísla v jinak platných odpovědích pod chybným ID. `--max-new-visible-unsupported 0` porovná viditelná čísla u prvního a posledního čtenáře a vyžaduje alespoň dva. Ponech i dosavadní přísné kontroly. Chybný formát může riziko skrýt. Nejdřív si projdi [párový rozbor](review.cs.md).

## Připrav test odolnosti v Pythonu

~~~sh
python -BS -m veritas.world guide --demo --language en --mode stress --out runs/stability-en
python -BS -m veritas.world guide --demo --language cs --mode stress --out runs/stability-cs
~~~

První příkaz připraví 12 anglických zadání, druhý 12 českých. Stačí spustit příkaz pro zvolený jazyk. V průvodci otevři **runs/stability-cs/test.json**. Pro samostatný sběr odpovědí stačí **runs/stability-cs/reader/requests.jsonl**. Anglické soubory najdeš v **runs/stability-en/**. Každé zadání má vnější ID začínající `v-` a otisk zadání. Tyto údaje patří do vnějšího záznamu. Modelu předej pouze dekódovaný obsah pole `prompt`. Otázka uvnitř má ID začínající `r-`. Právě toto ID má model vrátit v první odpovědi. Opakování vnitřních ID je záměrné. Nepáruj odpovědi jen podle vráceného ID ani jen podle čísla řádku.

Větší sady získáš volbami `--mode stress-six` a `--mode stress-all`. Pro vyhodnocení přidej ke stejnému příkazu `--answers A.jsonl B.jsonl`, nezávisle ověřený otisk za `--requests-sha256` a novou výstupní složku. Můžeš předat jeden až pět souborů v pořadí porovnání. Každý obsahuje úplné záznamy prvních odpovědí jednoho modelu v pořadí zadání. Získáš soukromý **test.json**, podrobný **report.json** s klíčem a **metrics.json** s dvojicemi počtu a celkového základu pro každý ukazatel.

Volba `--max-citation-errors` omezuje počet odpovědí s chybnými citacemi. Volba `--max-wrong-evidence` samostatně omezí počet správných hodnot s odpovídající jednotkou a chybnou citací. U testu odolnosti navíc fungují `--max-order-flips` a `--max-wording-flips`. Počítají změny správnosti oběma směry. Kontrola se vztahuje na poslední model. Ztrátu správných odpovědí porovnává s prvním. Kromě výslovně uvedených procent se limity zadávají jako počty.

## Zapojení do průběžného testování

Ukázka pro Linux předpokládá Python, ověřený zdrojový kód, soukromý projekt bez odpovědí, dva úplné soubory odpovědí v podporovaném formátu a schválený otisk v proměnné prostředí. Vstupy nedávej do veřejného repozitáře, do běhů nedůvěryhodných příspěvků ani do veřejných výsledků.

~~~yaml
- name: Check both readers on the approved requests
  run: |
    python -BS -m veritas.world gate private/workspace.json \
      --answers private/baseline.jsonl private/candidate.jsonl \
      --requests-sha256 "$APPROVED_REQUESTS_SHA256" \
      --min-exact 90 --max-invalid 0 --max-unsupported 0 --max-regressions 0 \
      --out "$RUNNER_TEMP/checked"
~~~

| Kontrola | Význam |
| --- | --- |
| Kontrolovaná sada | Poslední sada, od A u samostatného testu po E u pěti modelů |
| Přesnost | Výchozí hranice je 100 %. Porovnávají se celá čísla před zaokrouhlením |
| Neplatné odpovědi | Výchozí maximum je nula. Neplatné odpovědi, výpadky i chybějící odpovědi zůstanou v celkovém počtu |
| Nepodložená čísla | Volitelný limit počtu číselných odpovědí při rozporu nebo chybějících údajích |
| Nová nepodložená čísla | `--max-new-unsupported` omezuje počet případů, kdy poslední sada nově uvádí platnou číselnou odpověď při rozporu nebo chybějících údajích. Porovnává se s A, i když obě odpovědi selhaly |
| Chyby citací | Volitelný limit počtu platných odpovědí s chybějícími či chybně použitými řádky |
| Správná hodnota, chybná citace | Volitelný limit počtu správných hodnot a jednotek s chybným či chybějícím zdrojem |
| Odolnost | Volitelný limit změn správnosti pro každý druh změny. Vyžaduje test se čtyřmi variantami |
| Zhoršení | Volitelný limit počtu správných odpovědí A, které poslední sada ztratí. Vyžaduje nejméně dvě sady |
| Otisk | U běžného testu použij otisk celého souboru zadání. U porovnání pokynů použij společný otisk zadání v pořadí A/B a cílových otázek. Projekt s vestavěnými cvičnými pravidly tento požadavek nesplní |

Kód **0** znamená splnění všech podmínek. Kód **1** znamená nejméně jednu nesplněnou podmínku. V obou případech vznikne souhrnný JSON a při zadání **--out** také soubory **gate.json** a **junit.xml**. Kód **2** znamená chybný vstup, jiná zadání, nepoužitelné podmínky nebo chybu souboru. Existující složku příkaz nepřepíše.

Výstupy vynechávají zdrojové řádky, názvy modelů a původní odpovědi. JSON obsahuje otisk zadání a počty. Před zveřejněním zvaž jejich citlivost. Podklady pro ověření si uchovej zvlášť. Otisk sám neprokáže identitu modelu, nezávislost testu ani původ odpovědí.
