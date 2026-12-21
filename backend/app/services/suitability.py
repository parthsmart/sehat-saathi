"""What we actually know about a hospital, and what we only assume.

Most of our hospitals come from OpenStreetMap. That proves a place is listed there: it does not prove
that it does a treatment, what it charges, or that it takes a scheme. Everything the app says about a
hospital goes through here so that each fact carries its own label.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache

from ..data.empanelment import VERIFIED
from ..data.seed import NAME_SPECIALTY, OSM_FILE

# Places that see patients but do not operate: never suggested for a surgery, procedure or MRI/CT.
_NEVER = re.compile(
    r"primary health|urban health|family +health|rural health|\bu?phc\b|sub.?cent|health post|health sub|dispensar"
    r"|\bayur|\bhom(o)?eo|\bunani|\bsiddha\b|naturopat|\byoga\b|\bspa\b|veterin|\banimal|\bcghs\b", re.I)
_UNLESS_HOSPITAL = re.compile(
    r"\bclinics?\b|poly ?clinic|diagnos|imaging|\bscans?\b|patholog|\blabs?\b|laborator|x-?ray|health cent"
    r"|wellness|fitness|physio|pharmac|medical store|blood bank", re.I)
_HOSPITAL = re.compile(
    r"\bclinics?\b|poly ?clinic|diagnos|imaging|\bscans?\b|patholog|\blabs?\b|laborator|x-?ray|health cent", re.I)
_HOSPITAL = re.compile(r"hospital|medical college|nursing home|institute of medical|aiims", re.I)

# Usual days to a planned admission by type of hospital. An assumption about the type, not about one hospital.
TYPICAL_WAIT = {"government": 39, "trust": 13, "private": 4, "corporate": 3}


def is_primary_care(name: str) -> bool:
    return bool(_NEVER.search(name) or (_UNLESS_HOSPITAL.search(name) and not _HOSPITAL.search(name)))


def can_suggest(h, proc) -> bool:
    """False when a place is clearly the wrong kind for this treatment."""
    if proc.category == "consultation":
        return True
    if proc.category == "diagnostic":
        return proc.code not in ("DX-MRI", "DX-CT") or not is_primary_care(h.name) or h.facility_type == "diagnostic"
    return h.facility_type == "hospital" and not is_primary_care(h.name)


@lru_cache(maxsize=1)
def _listed_on() -> tuple[str | None, dict]:
    try:
        d = json.loads(OSM_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, {}
    return d.get("fetched_at"), d.get("city_dates") or {}


def listed_on(city: str) -> str | None:
    default, by_city = _listed_on()
    return by_city.get(city, default)


def pmjay_status(h) -> dict:
    """Verified only from an official list. Otherwise unknown, whatever our estimate says."""
    return VERIFIED.get((h.city.name, h.osm_id), {"pmjay_empanelled": None})


def evidence(h, proc=None) -> dict:
    """One status per fact: verified | public_listing | estimated | unconfirmed | sample."""
    sample = h.source == "synthetic"
    out = {
        "listing": {"status": "sample" if sample else "public_listing",
                    "source": None if sample else "OpenStreetMap",
                    "date": None if sample else listed_on(h.city.name)},
        "price": {"status": "estimated"},
        "scheme": {"status": "verified" if pmjay_status(h)["pmjay_empanelled"] else "unconfirmed",
                   "date": pmjay_status(h).get("pmjay_as_of"), "source": pmjay_status(h).get("pmjay_source")},
    }
    if proc is not None:
        named = any(rx.search(h.name) and proc.specialty == sp[0] for rx, sp in NAME_SPECIALTY)
        out["treatment"] = {"status": "sample" if sample else "unconfirmed", "name_suggests": bool(named)}
    return out


def scheme_reason(c: dict) -> tuple[str, str] | None:
    """The one sentence about PM-JAY we can stand behind for this hospital."""
    if c.get("pmjay_empanelled"):
        when = c.get("pmjay_as_of") or ""
        return (f"On the official PM-JAY hospital list ({when}).", f"आधिकारिक PM-JAY अस्पताल सूची में है ({when})।")
    if c.get("category") == "government" and c.get("accepts_pmjay"):
        return ("Government hospital, so it may take PM-JAY. Ask its Ayushman desk before you go.",
                "सरकारी अस्पताल है, इसलिए PM-JAY चल सकता है। जाने से पहले इसकी आयुष्मान डेस्क से पूछ लें।")
    return None
