# Jak zachytit zhoršení čtení tabulek

[English](ci.md) · [Průvodce v prohlížeči](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#cs) · [Hodnocení (EN)](scoring.md)

Použij Python 3.10 nebo novější v kořenovém adresáři zdrojových souborů Veritas 1.4. Stačí standardní knihovna a nové výstupní složky. Po instalaci balíčku můžeš místo `python -BS -m veritas.world` psát `veritas-languages`. Příkaz žádné AI nevolá.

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

Pro dvě AI přidej `--max-regressions 0`, pokud nechceš přijít ani o jednu dříve správnou odpověď. Do výsledku vstupují všechny otázky. U tří otázek dvě správné na hranici 67 % nestačí.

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
| Kontrolovaná sada | Poslední sada, tedy A u samostatného testu a B u dvojice |
| Přesnost | Výchozí hranice je 100 %. Porovnávají se celá čísla před zaokrouhlením |
| Neplatné odpovědi | Výchozí maximum je nula. Neplatné odpovědi, výpadky i chybějící odpovědi zůstanou v celkovém počtu |
| Nepodložená čísla | Volitelný limit počtu číselných odpovědí při rozporu nebo chybějících údajích |
| Zhoršení | Volitelný limit počtu správných odpovědí A, které B ztratí. Vyžaduje dvě sady |
| Otisk | Volitelný otisk celého souboru zadání. V ukázce je povinný. Projekt s vestavěnými cvičnými pravidly tento požadavek nesplní |

Kód **0** znamená splnění všech podmínek. Kód **1** znamená nejméně jednu nesplněnou podmínku. V obou případech vznikne souhrnný JSON a při zadání **--out** také soubory **gate.json** a **junit.xml**. Kód **2** znamená chybný vstup, jiná zadání, nepoužitelné podmínky nebo chybu souboru. Existující složku příkaz nepřepíše.

Výstupy vynechávají zdrojové řádky, názvy modelů a původní odpovědi. JSON obsahuje otisk zadání a počty. Před zveřejněním zvaž jejich citlivost. Podklady pro ověření si uchovej zvlášť. Otisk sám neprokáže identitu modelu, nezávislost testu ani původ odpovědí.
