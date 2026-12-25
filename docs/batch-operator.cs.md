# Příprava dávky pro přidělenou čtečku

Tento volitelný místní příkaz použij pouze s ověřeným zadáním pro **OpenAI Batch Responses**. Příprava vychází z nastavení bez data v přiděleném zadání. Oba původní soubory ponech beze změny.

Rozbal složku s nástroji pro obsluhu a spusť příkaz z této složky. Ve vedlejší složce **task** ponech jen **Reader.zip** a **assignment.json**. Nahraď `EXPECTED_DIGEST` samostatně získaným součtem SHA-256 souboru **assignment.json**. Podle návodu v **README.cs.md** ověř původ přiděleného zadání a použité nastavení.

~~~sh
python -BS -m tools.batch_input --assignment ../task --assignment-sha256 EXPECTED_DIGEST --out ../prepared
~~~

Vypsaný součet **Preparation SHA-256** si ulož zvlášť. Ve výstupní složce najdeš **input.jsonl** s jedním požadavkem pro každou otázku a **prepared.json** s počtem a kontrolními součty. Příprava nic neodesílá. Nepotřebuješ k ní API klíč, účet ani platbu. Skutečné zpracování může být placené a vyžaduje samostatné oprávnění. Před použitím ověř, jaká nastavení konkrétní model podporuje. V soukromí uchovej původní vstup, zadání, součty a všechny soubory výsledků. Hodnotitel je může místně ověřit nástrojem **tools.batch_responses** z celého výzkumného balíčku.
