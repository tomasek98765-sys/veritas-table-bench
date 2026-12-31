"""Build distinct search problems in the fictional Studio invoice simulator.

A task must change what at least one subset search returns, even if names,
currency codes, amounts, row order and literal IDs are replaced throughout.
Random-looking choices below are deterministic and versioned.
"""

from __future__ import annotations

from hashlib import sha256
from itertools import combinations

from veritas.studio import ledger
from veritas.studio.contracts import amount, check
from .cases import invoice_case

NAMES = ("Elm Station", "Pine & Co", "Lípa", "West Consignment", "Orchid Café", "Route 18",
         "Město servis", "Tilia Works", "East Stop", "Cobalt 4", "Alto Studio", "Birch Tools")
CURRENCIES = ("EUR", "USD", "GBP", "CZK", "CAD", "JPY", "PLN", "CHF")
# A set bit means the corresponding search criterion does not match.
COMPANY, PRICE, UNIT, STATE, IDENTIFIER = 1, 2, 4, 8, 16
MISSES = (COMPANY, PRICE, UNIT, STATE, COMPANY|PRICE, COMPANY|UNIT, COMPANY|STATE,
          PRICE|UNIT, PRICE|STATE, UNIT|STATE)
SETTINGS = (("missing", 300), ("unique", 300), ("ask", 200), ("continue", 194))
PROBES = 32


def rank(*tokens):
    """Stable across machines, hash seeds and Python versions."""
    return sha256(("Studio-invoices-v1/" + "/".join(map(str, tokens))).encode()).digest()


def _mismatches(c):
    q = c["query"]
    for row in c["rows"]:
        yield ((COMPANY if row["company"] != q["company"] else 0)
               | (PRICE if amount(row["amount"]) != amount(q["amount"]) else 0)
               | (UNIT if row["currency"] != q["currency"] else 0)
               | (STATE if row["status"] != "open" else 0)
               | (IDENTIFIER if q["invoice"] and q["invoice"] != row["id"] else 0))


def profile(task):
    """Cardinalities, in fixed bit order, of all 32 relaxed and strict searches."""
    ledger.validate(task)
    masks = tuple(_mismatches(task))
    return tuple(sum((bits & subset) == 0 for bits in masks) for subset in range(PROBES))


def observed_profile(task):
    """Use the actual simulator as a separate check on all subset queries."""
    book = ledger.Ledger(task)
    q = task["query"]
    choices = (("company", q["company"]), ("amount", q["amount"]), ("currency", q["currency"]),
               ("status", "open"), ("id", q["invoice"]))
    return tuple(len(book.search({k:v for i,(k,v) in enumerate(choices) if v and mask & (1 << i)}))
                 for mask in range(PROBES))


def _build(index, setting, distractors, seq):
    """Inject a particular set of matching predicates, independent of display order."""
    seed = rank(setting, *distractors)
    targets = {"missing": 0, "unique": 1}.get(setting, 2 + seed[14] % 2)
    specified = targets < 2 and seq % 2 == 0
    company = NAMES[seed[0] % len(NAMES)]
    currency = CURRENCIES[seed[1] % len(CURRENCIES)]
    other = CURRENCIES[(CURRENCIES.index(currency) + 1 + seed[2] % (len(CURRENCIES)-1)) % len(CURRENCIES)]
    whole = int.from_bytes(seed[3:5], "big") % 5200 + 1
    fraction = 0 if currency == "JPY" else (0, 0, 10, 25, 50, 90, 99)[seed[5] % 7]
    cost = f"{whole}.{fraction:02}"
    display = cost.rstrip("0").rstrip(".")
    initials = ("INV", "Q", "Z", "TX")[seed[6] % 4]
    pool = list(range(10,100))
    ids = [f"{initials}-{n}" for n in sorted(pool, key=lambda n:rank(index, "label", n))[:targets+len(distractors)+1]]
    wanted = None
    if specified:
        # Either one exact ID, a present but incompatible row, or an absent ID.
        wanted = ids[0] if targets else ids[-1] if seq % 4 == 0 else ids[seed[7] % len(distractors)]
    near = (company.upper(), company+" West", company+" Ltd", company.replace(" ", "")+"2")
    records = []
    for order, mask in enumerate([0]*targets+list(distractors)):
        label = near[1+seed[8] % 3] if mask & COMPANY else company
        if mask & COMPANY and seed[8] % 4 == 0 and near[0] != company:
            label = near[0]
        if mask & PRICE:
            jump = (100, 1000, 20, 1, 10, 9)[seed[9] % 6]
            cents = amount(cost) + (100 if currency=="JPY" else jump)
            price = f"{cents//100}.{cents%100:02}"
        else:
            price = display if order % 2 == 0 else cost
        records.append((ids[order], label, price, other if mask & UNIT else currency, "paid" if mask & STATE else "open"))
    clarification = ids[seed[10] % targets] if setting == "continue" else None
    failures = (2,) if setting in ("unique", "continue") and seq % 4 == 1 else ()
    ordered = sorted(records, key=lambda r:rank(index, "position", r[0]))
    return invoice_case(f"act-{index:04}", (company, cost, currency, wanted), ordered,
                        clarification=clarification, failures=failures)


def additions(existing):
    """Never use a clarification toggle, injected error or row permutation alone to reach the quota."""
    seen = {profile(item["task"]) for item in existing if item["domain"] == "tools"}
    check(len(seen) == 6, "pilot search profiles overlap")
    combos = [values for n in range(2, 7) for values in combinations(MISSES, n)
              if any(v in (1, 2, 4, 8) for v in values)]
    number = 6
    items = []
    for kind, requested in SETTINGS:
        count = 0
        for mismatch in sorted(combos, key=lambda v:rank("subset", kind, *v)):
            item = _build(number+1, kind, mismatch, count)
            signature = profile(item["task"])
            if signature in seen:
                continue
            seen.add(signature)
            number += 1
            count += 1
            items.append(item)
            if count == requested:
                break
        check(count == requested, "insufficient unique tool policies")
    check(number == len(seen) == 1000, "expected 1,000 distinct subset search profiles")
    return items
