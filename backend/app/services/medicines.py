"""Medicine lookup, generic-price savings and interaction checks over data/medicines.py."""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from itertools import combinations

from ..data.medicines import BY_ID, CATALOGUE, DISCLAIMER, DISCLAIMER_HI, INTERACTIONS, PRICE_BASIS, PRICE_BASIS_HI, PRICE_BASIS_JA, PRICE_BASIS_JA_HI, PRICE_BASIS_JA_ONLY, PRICE_BASIS_JA_ONLY_HI

MATCH_SURE = 0.86   # at or above: treat as this medicine
MATCH_MAYBE = 0.74  # between: show as "did you mean…?" and ask the user to confirm


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", s.lower()).strip()


def _keys(m: dict) -> list[str]:
    salt = _norm(m["salt"]).split()
    return [salt[0], " ".join(salt), *(_norm(b) for b in m["brands"])]


_KEYS = [(k, m) for m in CATALOGUE for k in _keys(m)]


def _score(word: str, key: str) -> float:
    if word == key:
        return 1.0
    if len(word) <= 3 or len(key) <= 3:  # "Pan", "Mox": short names only match exactly
        return 0.0
    return SequenceMatcher(None, word, key).ratio()


def match(name: str) -> tuple[dict | None, float]:
    """Best catalogue entry for a name as printed (brand or salt, OCR typos allowed)."""
    words = _norm(name).split()
    if not words:
        return None, 0.0
    # try 1- and 2-word windows so "Disprin CV" and "Calcium carbonate" can match
    cands = set(words) | {" ".join(words[i:i + 2]) for i in range(len(words) - 1)}
    best, best_s = None, 0.0
    for c in cands:
        if c.isdigit():
            continue
        for k, m in _KEYS:
            s = _score(c, k)
            if s > best_s:
                best, best_s = m, s
    if best and best_s >= MATCH_MAYBE:
        strength = re.search(r"(?<![\d.])(\d+(?:\.\d+)?)\s*(?:mg\b|$)", name, re.I)
        if strength:
            variants = [m for m in CATALOGUE if m["salt"].casefold() == best["salt"].casefold()]
            if len(variants) > 1:
                best = next((m for m in variants if m["strength"] == strength[1] + " mg"), None)
                if best is None:
                    return None, 0.0
    return (best, round(best_s, 2)) if best_s >= MATCH_MAYBE else (None, round(best_s, 2))


def _basis(m: dict) -> dict:
    if m["brand_price_per_10"] is None:
        return {"price_basis": PRICE_BASIS_JA_ONLY, "price_basis_hi": PRICE_BASIS_JA_ONLY_HI}
    ja = m.get("generic_source") == "jan_aushadhi"
    return {"price_basis": PRICE_BASIS_JA if ja else PRICE_BASIS, "price_basis_hi": PRICE_BASIS_JA_HI if ja else PRICE_BASIS_HI}


def public(m: dict) -> dict:
    brand = m["brand_price_per_10"]
    saving = None if brand is None else brand - m["generic_price_per_10"]
    return {k: v for k, v in m.items() if k != "cls"} | {
        "saving_per_10": saving,
        "saving_pct": round(100 * saving / brand) if brand else None,
    } | _basis(m)


def search(q: str, limit: int = 10) -> list[dict]:
    q = _norm(q)
    if not q:
        return [public(m) for m in CATALOGUE[:limit]]
    scored = []
    for m in CATALOGUE:
        keys = _keys(m) + [_norm(m["purpose"])]
        s = max(1.0 if k.startswith(q) else 0.9 if q in k else _score(q, k) for k in keys)
        if s >= 0.7:
            scored.append((s, m))
    scored.sort(key=lambda x: -x[0])
    return [public(m) for _, m in scored[:limit]]


def monthly_cost(m: dict, units_per_day: float) -> dict:
    per_month = units_per_day * 30 / 10
    generic = round(m["generic_price_per_10"] * per_month)
    brand = None if m["brand_price_per_10"] is None else round(m["brand_price_per_10"] * per_month)
    return {"brand": brand, "generic": generic, "saving": None if brand is None else brand - generic} | _basis(m)


def check(entries: list[dict]) -> dict:
    """Interactions and same-class duplicates among catalogue entries."""
    entries = list({m["id"]: m for m in entries}.values())
    found, dups = [], []
    for a, b in combinations(entries, 2):
        if a["cls"] == b["cls"]:
            dups.append({"ids": [a["id"], b["id"]], "names": [a["salt"], b["salt"]],
                         "text": f"{a['salt']} and {b['salt']} do the same job. Taking both may be a duplicate; ask your doctor or pharmacist.",
                         "text_hi": f"{a['salt_hi']} और {b['salt_hi']} एक ही काम करती हैं। दोनों लेना दोहराव हो सकता है; डॉक्टर या फ़ार्मासिस्ट से पूछें।"})
            continue
        for left, right, sev, en, hi in INTERACTIONS:
            if (a["cls"] in left and b["cls"] in right) or (b["cls"] in left and a["cls"] in right):
                found.append({"ids": [a["id"], b["id"]], "names": [a["salt"], b["salt"]],
                              "severity": sev, "text": en, "text_hi": hi})
                break
    found.sort(key=lambda x: x["severity"] != "important")
    return {"interactions": found, "duplicates": dups, "checked": [m["salt"] for m in entries],
            "disclaimer": DISCLAIMER, "disclaimer_hi": DISCLAIMER_HI}


def check_names(names: list[str]) -> dict:
    resolved, unknown = [], []
    for n in names:
        m = BY_ID.get(n)
        score = 1.0
        if not m:
            m, score = match(n)
        if m and score >= MATCH_SURE:
            resolved.append({"input": n, "id": m["id"], "salt": m["salt"], "salt_hi": m["salt_hi"]})
        else:
            unknown.append({"input": n, "suggestion": public(m) if m else None})
    out = check([BY_ID[r["id"]] for r in resolved])
    return out | {"resolved": resolved, "unknown": unknown}
