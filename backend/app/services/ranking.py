"""Transparent, preference-weighted ranking with human-readable explanations."""

from __future__ import annotations

DEFAULT_WEIGHTS = {"cost": 0.4, "distance": 0.25, "quality": 0.25, "accreditation": 0.1}


def _norm(values: list[float], invert: bool = False) -> list[float]:
    lo, hi = min(values), max(values)
    if hi - lo < 1e-9:
        return [1.0] * len(values)
    out = [(v - lo) / (hi - lo) for v in values]
    return [1 - o for o in out] if invert else out


def quality_signal(c: dict) -> float:
    """0..5. Uses the rating where one exists; real (OpenStreetMap) facilities have none, so for them
    we use only verifiable facts: 24x7 emergency, NABH accreditation and bed count."""
    if c.get("rating") is not None:
        return float(c["rating"])
    beds = c.get("beds") or 0
    return 2.5 + 1.0 * bool(c.get("emergency_24x7")) + 1.0 * bool(c.get("nabh")) + (0.5 if beds >= 100 else 0)


def rank(candidates: list[dict], weights: dict[str, float] | None = None) -> list[dict]:
    """candidates need: cost, distance_km, rating, nabh. Adds score, score_parts, reasons, rank."""
    if not candidates:
        return []
    w = {**DEFAULT_WEIGHTS, **(weights or {})}
    total_w = sum(w.values()) or 1.0
    w = {k: v / total_w for k, v in w.items()}

    parts = {
        "cost": _norm([c["cost"] for c in candidates], invert=True),
        "distance": _norm([c["distance_km"] for c in candidates], invert=True),
        "quality": _norm([quality_signal(c) for c in candidates]),
        "accreditation": [1.0 if c["nabh"] else 0.0 for c in candidates],
    }
    cheapest = min(c["cost"] for c in candidates)
    for i, c in enumerate(candidates):
        sp = {k: round(parts[k][i] * w[k], 3) for k in w}
        c["score"] = round(sum(sp.values()) * 100, 1)
        c["score_parts"] = sp
        c["reasons"] = _explain(c, sp, cheapest)

    candidates.sort(key=lambda c: -c["score"])
    for i, c in enumerate(candidates, 1):
        c["rank"] = i
    return candidates


def _explain(c: dict, sp: dict, cheapest: float) -> list[str]:
    reasons = []
    top = sorted(sp.items(), key=lambda kv: -kv[1])
    labels = {"cost": "lower cost", "distance": "closer to you",
              "quality": "higher patient rating" if c.get("rating") is not None else "emergency care and size",
              "accreditation": "NABH accreditation"}
    strong = [labels[k] for k, v in top if v > 0.05][:2]
    if strong:
        reasons.append("Ranks well mainly for " + " and ".join(strong) + ".")
    if c["cost"] <= cheapest * 1.001:
        reasons.append("Lowest estimated cost among the options compared.")
    else:
        reasons.append(f"About ₹{int(c['cost'] - cheapest):,} more than the cheapest option.")
    reasons.append(f"{c['distance_km']:.1f} km away" + (f" · rated {c['rating']}/5." if c.get("rating") is not None else "."))
    if c.get("accepts_pmjay"):
        reasons.append("Accepts Ayushman Bharat PM-JAY (eligible patients may be covered).")
    if c.get("emergency_24x7"):
        reasons.append("24×7 emergency available.")
    return reasons
