"""Transparent, preference-weighted ranking with human-readable explanations."""

from __future__ import annotations

from .money import inr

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
        c["reasons"], c["reasons_hi"] = _explain(c, sp, cheapest)

    candidates.sort(key=lambda c: -c["score"])
    for i, c in enumerate(candidates, 1):
        c["rank"] = i
    return candidates


def _explain(c: dict, sp: dict, cheapest: float) -> tuple[list[str], list[str]]:
    """The same reasons in English and in Hindi, line for line."""
    out: list[tuple[str, str]] = []
    top = sorted(sp.items(), key=lambda kv: -kv[1])
    rated = c.get("rating") is not None
    labels = {"cost": ("lower cost", "कम खर्च"), "distance": ("closer to you", "आपके पास होने"),
              "quality": ("higher patient rating", "मरीज़ों की अच्छी रेटिंग") if rated
              else ("emergency care and size", "इमरजेंसी सुविधा और अस्पताल के आकार"),
              "accreditation": ("NABH accreditation", "NABH मान्यता")}
    strong = [labels[k] for k, v in top if v > 0.05][:2]
    if strong:
        out.append(("Ranks well mainly for " + " and ".join(s[0] for s in strong) + ".",
                    "ऊपर आने की मुख्य वजह: " + " और ".join(s[1] for s in strong) + "।"))
    if c["cost"] <= cheapest * 1.001:
        out.append(("Lowest estimated cost among the options compared.", "तुलना किए गए विकल्पों में सबसे कम अनुमानित खर्च।"))
    else:
        more = inr(int(c["cost"] - cheapest))
        out.append((f"About {more} more than the cheapest option.", f"सबसे सस्ते विकल्प से लगभग {more} ज़्यादा।"))
    out.append((f"{c['distance_km']:.1f} km away" + (f" · rated {c['rating']}/5." if rated else "."),
                f"{c['distance_km']:.1f} किमी दूर" + (f" · रेटिंग {c['rating']}/5।" if rated else "।")))
    if c.get("accepts_pmjay"):
        out.append(("Accepts Ayushman Bharat PM-JAY (eligible patients may be covered).",
                    "आयुष्मान भारत PM-JAY स्वीकार करता है (पात्र मरीज़ों को कवर मिल सकता है)।"))
    if c.get("emergency_24x7"):
        out.append(("24×7 emergency available.", "24×7 इमरजेंसी उपलब्ध।"))
    return [en for en, _ in out], [hi for _, hi in out]
