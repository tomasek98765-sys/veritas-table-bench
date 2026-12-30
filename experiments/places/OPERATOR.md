# Places-72 · offline verification and collection

[Česky](#česky) · [Study design](PROTOCOL.md) · [Exact inputs](plan.json)

**Prepared design. No study results are included.** The checks below need only Python 3.10+ and the source checkout. They never open a model. An issued folder and a SHA-256 digest are insufficient evidence of an actual run.

```sh
python -BS -m experiments.places.verify
python -BS -m unittest experiments.places.test_plan experiments.places.test_evidence
```

The first command reconstructs all tickets from the extract. The tests exercise interrupted journals, loss of a source file, ordering and the reporting path. Any simulated replies used to test the full reporting path belong to unrelated tree tables and explicit rule controls. None are retained as measurements. To independently recheck the extract, also follow the [source instructions](PROTOCOL.md#data).

## For a future authorized collection

1. Publish and independently read back the frozen protocol, inputs, plan, verifier and source revision **before collecting replies**. Write down the full 40-character commit ID and SHA-256 of the exact `plan.json` bytes. The local observation records an operator claim. Independently check the remote revision and time. The verifier has no network access.
2. Use the three files and revisions in `plan.json`, a compatible CPU runtime with the recorded digest, and private, isolated directories. Keep weights and the repository outside the reader directories. Use `python -BS -m experiments.places.register --out READERS` with an unused path. The folders S, M and L contain only reader inputs. Give each operator access to its own folder, runtime and weights. Keep the references and reviewer code separate.
3. Before any generation, check all frames in all three folders. From inside the corresponding folder run `python -IB collect.py S --weights PATH --plan PIN --inspect` with the appropriate model letter, absolute file path and independently recorded plan digest. A failed inspection blocks collection. From the checkout, after all three inspections, use `python -BS -m experiments.places.verify --readers READERS --observe REVISION --plan PIN`. This writes one local UTC observation bound to those inspections. It cannot be added retroactively by this command.
4. In order S, M, L, run the same reader command with `--through 1` in place of `--inspect`. Stop on any failure. Preserve each first reply including malformed and empty answers. Only after all three first attempts finish, complete S through 144, then M through 144, then L through 144. Use increasing absolute positions within a reader if splitting into blocks. Do not mix readers, reorder prompts, replace an attempt or give the operator feedback about scores.
5. With collection stopped between blocks, check `python -BS -m experiments.places.verify --readers READERS`. Exit 0 means the inventory is complete. Exit 1 means incomplete, including an unresolved start. Exit 2 means the evidence could not be verified. Preserve the whole folder in all cases. A dangling start, damaged data or a remaining collection lock requires investigation. Never retry a pending request. Resume a clean prefix only from the next scheduled position.
6. Only a complete inventory can be scored. Use `python -BS -m experiments.places.verify --readers READERS --out EVIDENCE` with a new folder. It retains the observation, inspections and journals under `original/`, 18 private browser tests under `tests/`, the 216 pair records in `verdicts.jsonl`, the prespecified evaluation in `results.json`, supplementary diagnostics and `SHA256SUMS`. Review raw data before any sharing. Public claims require the original material, exact source revision and independent verification.

The registered rule in `results.json` governs this one comparison. The general-purpose review under `diagnostics/` also flags individual cell losses, remaining risk, format-only gains and small sets. A more cautious diagnostic is possible. Neither procedure authorizes automatic deployment. The 18 equal-value conflicts reuse just three selector pairs across languages and configurations. Report that denominator explicitly. A length stop can also be malformed, so those categories must not be added.

## Česky

První dva příkazy zkontrolují připravený plán a nástroje bez spuštění modelu. Plán obsahuje 144 zadání na konfiguraci. Srovnání vyžaduje všech 432 prvních odpovědí a zahrnuje i chyby. Zkušební vstupy pro ověření programu pracují s jinými tabulkami a mechanickými pravidly.

Před budoucím schváleným sběrem nezávisle zkontroluj veřejnou revizi a otisk plánu. Odděl složky čtenářů od kontrolního klíče a ověř všechny tři konfigurace. Záznam `--observe` dokládá prohlášení obsluhy, sám neověří čas zveřejnění. Nejprve patří jeden pokus každé konfiguraci v pořadí S, M, L. Pak vždy dokonči jednu celou konfiguraci ve stejném pořadí. Každý zahájený pokus se počítá. Při chybě zachovej celou složku a nezkoušej neukončený pokus znovu.

Příkaz `--readers` bez výstupní složky kontroluje úplnost. Kód 0 označuje úplné podklady, 1 neúplné a 2 neověřitelné. Výsledky lze uložit do nové složky pomocí `--out` až po dokončení. Rozhodovací pravidlo studie je v `results.json`. Obecný přehled v `diagnostics/` navíc upozorní na dílčí zhoršení. Ani kladné hodnocení nenahrazuje nezávislé ověření. Osmnáct rozporů se stejnou hodnotou vychází jen ze tří dvojic, které se opakují ve dvou jazycích a třech konfiguracích.
