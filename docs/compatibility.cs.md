# Výběr, ověření a aktualizace Veritasu

[English](compatibility.md) · [Spustit porovnání](lab.cs.md) · [Ověřit předání](returns.cs.md)

Verze 1.8.0 přidává samostatnou kontrolu více platných zdrojů. V aplikaci otevři **Které řádky dokazují odpověď?** nebo spusť `python -m veritas.evidence demo --lang cs --out priklad`. Nový formát má jiná pravidla než původní test jednoho řádku. Výsledky porovnávej vždy v rámci stejného režimu.

Veritas 1.9.0 přidává [porovnání dvou odpovědí](evidence.cs.md) a kontrolu zadání. Dříve uložené projekty si ponechávají původní pravidla. Podklady pro kontrolu zůstávají oddělené od zadání pro model.

## Vyber soubor

| Co chceš udělat | Kde začít | Co potřebuješ |
| --- | --- | --- |
| Vyzkoušet otázky nebo vlastní CSV ve 14 jazycích | Rozbal **Veritas-Languages-1.9.0.zip** a otevři **Veritas-Languages.html** | Moderní prohlížeč s JavaScriptem |
| Procházet studie v češtině nebo angličtině | Rozbal **Veritas-1.9.0.zip** a otevři **index.cs.html** | Moderní prohlížeč |
| Porovnat dva systémy a zkoumat důkazy | **Lab.py** v hlavní složce ZIPu | Python 3.10+ |
| Použít jeden přenosný přehled | **Veritas-1.9.0.html** | Prohlížeč s JavaScriptem |
| Nainstalovat příkazové nástroje | **veritas_table_bench-1.9.0-py3-none-any.whl** | Python 3.10+ a pip |
| Pracovat se zdrojovým kódem | **developer/** nebo zdrojové soubory v1.9.0 | Python 3.10+ a knihovny pro vybrané testy |

Malý ZIP obsahuje jediný soubor HTML, který funguje i bez připojení. V celém ZIPu ho najdeš jako **languages/Veritas-Languages.html**. Při prvním otevření se použije první podporovaný jazyk z nastavení prohlížeče. Pokud žádný nevyhovuje, aplikace se otevře anglicky. Jazyk změníš v horní nabídce. Pokud prohlížeč povolí místní úložiště, zapamatuje si ruční volbu jazyka. Po volbě **Uložit skóre** v něm zůstane i název řady, čas, otisk zadání a výsledky. Uvidí je také ostatní uživatelé stejného profilu prohlížeče. Volba **Smazat historii** tyto záznamy odstraní a ponechá volbu jazyka. Před zavřením si ulož práci. Uložený soubor obsahuje tabulku i odpovědi. Před předáním samotných zadání zkontroluj, zda některý řádek neobsahuje citlivé údaje.

Celý ZIP obsahuje vícejazyčnou aplikaci, původní české a anglické návody, nástroje, všech dvanáct sad pro zopakování měření, původní soubory i řešení. Samostatný původní přehled obsahuje pět původních sad. Balíček wheel poskytuje příkazy `veritas-table-bench`, `veritas-review`, `veritas-overlap` a `veritas-languages`. Spouštěč **Lab.py** a návody najdeš v celém ZIPu. GitHub pod označením **Source code (zip)** nabízí zdrojové soubory. V nich cvičení spustíš příkazem `python -BS -m tools.lab practice --out runs/trial --lang cs`.

Úvodní strana, návody a tři otázky fungují i bez skriptů. K vytvoření sady z CSV a k obnově výsledků potřebuješ prohlížeč s JavaScriptem a Web Crypto. Když poštovní aplikace nebo mobilní náhled zobrazí jen zdrojový text či prázdný panel, ulož a rozbal celý ZIP a otevři HTML v prohlížeči, který smí zobrazovat místní soubory. Při potížích s dlouhými cestami ve Windows rozbal ZIP do složky s krátkou cestou. Dodrž pravidla zabezpečení pracoviště.

## Zkontroluj stažený soubor před spuštěním

Porovnej SHA-256 celého ZIPu s otiskem pro stejný název souboru v důvěryhodném záznamu vydání. V PowerShellu použij `Get-FileHash Veritas-1.9.0.zip -Algorithm SHA256`, na macOS `shasum -a 256 Veritas-1.9.0.zip` a na Linuxu `sha256sum Veritas-1.9.0.zip`. Kdo může změnit soubor, může změnit i přiložený otisk. Ulož důvěryhodnou kopii očekávané hodnoty odděleně.

Potom celý ZIP rozbal do prázdné složky. V ní spusť první příkaz. Pro druhý příkaz dosaď za `INTERNAL` nezávisle uložený SHA-256 souboru **SHA256SUMS uvnitř ZIPu**. Liší se od otisku ZIPu i od otisku vnějšího seznamu čtyř souborů ke stažení.

~~~sh
python -IBS verify.py --strict --json
python -IBS verify.py --strict --manifest-sha256 INTERNAL
~~~

Přesměrovaný text z Lab, kontroly odpovědí a ověření balíčku používá UTF-8. Výsledek JSON sdělí, zda kontrola prošla, kolik souborů ověřila, otisk vnitřního seznamu a zda jsi zadal očekávaný otisk. Kód 0 značí úspěch, 1 neúspěšnou kontrolu a 2 chybný příkaz. Pokud se soubory změnily, nepokračuj. Uschovej vlastní práci a získej novou důvěryhodnou kopii.

**Přísná kontrola** odmítne i položky navíc, včetně složek po cvičení, mezipaměti Pythonu nebo souborů operačního systému. Čistou kopii uchovávej zvlášť. Výchozí režim ověří každý soubor ze seznamu a přírůstky ignoruje. Bezpečnost takových přírůstků neposuzuje. Kód spouštěj z čisté důvěryhodné kopie.

## Zopakuj výpočet výsledků

V novém terminálu začni v hlavní složce celého ZIPu. Příkazy nevolají žádný model ani službu. Druhý porovná 200 znovu vytvořených souborů s přiloženými výzkumnými podklady. První kontroluje celou distribuci včetně ostatních souborů.

~~~sh
python -IBS verify.py
cd developer
python -BS -m tools.recheck --collection
~~~

Samostatné cvičení se čtyřmi řádky přepočítáš příkazem `python -BS -m experiments.values.verify --out runs/values` ve složce **developer/**. Volitelné nové spuštění modelů vyžaduje popsanou verzi NumPy. Tyto kontroly reprodukují uložené vstupy a výsledky. Veřejné příklady lze opakovaně použít pro regresní testy. Pro nezávislé měření vyhraď nové tabulky a otázky.

## Zachovej starší práci

- Verze 1.7.0 doplňuje [souhrnný rozbor](review.cs.md) a podporu až 200 řádků. Pro soubory nad původní limity použij novější aplikaci.
- Veritas 1.7 načte uložené testy AI z verzí 1.4, 1.5 a 1.6. Běžné testy pro jeden či dva modely dál ukládá ve formátu v1. Větší porovnání a testy odolnosti používají v2. Samostatná vícejazyčná plocha nadále přijímá dva soubory odpovědí.
- Porovnání pokynů a výběr dřívějších chyb vyžadují verzi 1.6 a formát `veritas-prompt-trial-v1`. Ulož původní soubor i otisk celého porovnání. Pro `verify-local` uchovej také prázdný test a celou složku běhu. Podrobný postup je v **languages/README.cs.md**.
- Zálohuj původní vstupy, první odpovědi, plány, otisky zadání a výsledků. Každou verzi ulož do jiné složky. Rozpracovaný sběr dokonči s nástroji, se kterými začal.
- Interaktivní přehled v JSON a registrovaná studie mají odlišný účel. Přehled přebírá číslo vydání. Registrované studie stále používají jádro **0.3.0**. Změna pravidel hodnocení by vyžadovala samostatné měření.
- Přehled přijímá podporované verze od 0.2.0 do 1.9.0 včetně uvedených vývojových verzí a kandidátů řady 0.3.0. Použij **Ověřit a otevřít** nebo `python -m veritas restore saved.json --out runs/restored` ve zdrojové složce. Pro ručně sestavené otázky a data z PDF uchovej odpovídající původní sadu. Zadej ji pomocí `--suite` a uveď původní formát zdroje. Skóre se přepočítá z odpovědí. Při neznámé verzi nebo neshodě otázek použij původní prostředí.
- Dokončené porovnání z Lab 0.9.0 ověř s uloženými otisky projektu a výsledku. U starších záznamů vynech `--return-sha256`. U nových plánovaných běhů [zaznamenej oba otisky](returns.cs.md) před odevzdáním.
- Při doplnění dalšího jazyka zachovej původní zadání a identifikátory dvojic. Připrav samostatnou sadu, nezávisle ověř každý překlad, zkontroluj překryv a předem popiš jazykové podmínky. Nové výsledky počítej odděleně od dvojic CS/EN.

## Ověř dřívější balíčky

Ve složce **developer/** nebo v důvěryhodné zdrojové kopii nastav cestu k místní kopii větve **downloads**. První příkaz potřebuje jen **v1.7.0/** a jejích pět souborů. Druhý prověří všechna stabilní vydání od **v0.3.0/** do **v1.7.0/**. Kontrola nestahuje data ani nespouští kód ze zkoumaných složek.

~~~sh
python -BS -m tools.check_history ../downloads --version 1.7.0
python -BS -m tools.check_history ../downloads
~~~

Každá verze obsahuje stejných sedm přehledů s 18 běhy a 3 468 odpověďmi. Kontrola znovu sestaví původní sady a porovná každou odpověď, verdikt i souhrn. Opakováním nad více verzemi zkoušíme kompatibilitu na stejných datech. Počet měření se tím nezvyšuje.
