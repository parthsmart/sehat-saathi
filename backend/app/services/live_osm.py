"""Live "near me" lookup from OpenStreetMap, for places outside the cities we hold in the database.

When someone shares a location where our database has few facilities (a town we don't cover yet,
or a highway), we ask the Overpass API for hospitals, clinics and labs around that point. Results
are cached by rounded location for a day, so repeat taps are instant and Overpass is not hammered.
These facilities are real but have no price or doctor data; the app labels them "Live from
OpenStreetMap". Data (c) OpenStreetMap contributors, ODbL.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path

import httpx

from ..config import settings
from ..data.seed import JUNK_RE, MEDICAL_RE, _category, _ftype
from .geo import haversine_km
from .suitability import is_primary_care

log = logging.getLogger(__name__)

ENDPOINTS = ["https://overpass.private.coffee/api/interpreter", "https://overpass-api.de/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
HEADERS = {"User-Agent": "sehat-saathi-hackathon-prototype/0.1"}
KEEP = [
    "name", "name:hi", "amenity", "healthcare", "healthcare:speciality", "operator", "operator:type",
    "beds", "emergency", "phone", "contact:phone", "website", "contact:website",
    "addr:housenumber", "addr:street", "addr:suburb", "addr:city", "addr:postcode",
]
TTL_S = 24 * 3600
_cache: dict[str, tuple[float, list[dict]]] = {}


def query(lat: float, lng: float, radius_m: int) -> str:
    around = f"(around:{radius_m},{lat},{lng})"
    return f"""[out:json][timeout:25];
(
  nwr["amenity"~"^(hospital|clinic)$"]["name"]{around};
  nwr["healthcare"~"^(hospital|clinic|laboratory)$"]["name"]{around};
);
out center tags;"""


def rows_from_elements(elements: list[dict]) -> list[dict]:
    """Overpass elements → flat rows with the tags we use; duplicates (same name and spot) dropped."""
    seen, rows = set(), []
    for e in elements:
        tags = e.get("tags", {})
        c = e.get("center") or e
        if "lat" not in c or "name" not in tags:
            continue
        key = (tags["name"].strip().lower(), round(c["lat"], 3), round(c["lon"], 3))
        if key in seen:
            continue
        seen.add(key)
        rows.append({"osm": f"{e['type']}/{e['id']}", "lat": round(c["lat"], 6), "lng": round(c["lon"], 6),
                     **{k: tags[k].strip() for k in KEEP if k in tags}})
    rows.sort(key=lambda r: r["osm"])
    return rows


def _cache_file() -> Path:
    return settings.model_dir / "osm_live_cache.json"


def _load_disk() -> None:
    if _cache or not _cache_file().exists():
        return
    try:
        _cache.update({k: (v[0], v[1]) for k, v in json.loads(_cache_file().read_text(encoding="utf-8")).items()})
    except (ValueError, OSError):
        pass


def _save_disk() -> None:
    try:
        settings.model_dir.mkdir(parents=True, exist_ok=True)
        fresh = {k: v for k, v in _cache.items() if time.time() - v[0] < TTL_S}
        _cache_file().write_text(json.dumps(fresh, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def fetch_rows(lat: float, lng: float, radius_m: int) -> list[dict]:
    _load_disk()
    key = f"{round(lat, 2)},{round(lng, 2)},{radius_m}"
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < TTL_S:
        return hit[1]
    last = None
    with httpx.Client(timeout=30, headers=HEADERS) as client:
        for url in ENDPOINTS:
            try:
                r = client.post(url, data={"data": query(lat, lng, radius_m)})
                if r.status_code == 200 and r.content.lstrip().startswith(b"{"):
                    rows = rows_from_elements(r.json()["elements"])
                    _cache[key] = (time.time(), rows)
                    _save_disk()
                    return rows
                last = f"HTTP {r.status_code}"
            except (httpx.HTTPError, ValueError) as e:
                last = repr(e)
    log.warning("Live OpenStreetMap lookup failed: %s", last)
    raise RuntimeError("OpenStreetMap is busy right now")


def nearby(lat: float, lng: float, radius_km: float = 10, emergency: bool = False, limit: int = 40) -> list[dict]:
    out = []
    for r in fetch_rows(lat, lng, int(radius_km * 1000)):
        if JUNK_RE.search(r["name"]) or not MEDICAL_RE.search(r["name"]):
            continue
        ftype, cat = _ftype(r), _category(r)
        beds = int(r["beds"]) if r.get("beds", "").isdigit() else 0
        tag = r.get("emergency", "").lower()
        is_em = tag == "yes" or (tag != "no" and ftype == "hospital" and (cat == "government" or beds >= 100))
        if emergency and (not is_em or is_primary_care(r["name"])):
            continue
        addr = ", ".join(x for x in [" ".join(p for p in (r.get("addr:housenumber"), r.get("addr:street")) if p),
                                     r.get("addr:suburb"), r.get("addr:city")] if x)
        out.append({
            "id": None, "osm_id": r["osm"], "name": r["name"][:160], "facility_type": ftype, "category": cat,
            "lat": r["lat"], "lng": r["lng"], "address": addr, "beds": beds, "emergency_24x7": is_em,
            "phone": (r.get("phone") or r.get("contact:phone") or "").split(";")[0].strip(),
            "accepts_pmjay": cat == "government" and ftype == "hospital", "rating": None, "nabh": False,
            "specialties": [], "services": [], "source": "osm-live", "price": None,
            "distance_km": round(haversine_km(lat, lng, r["lat"], r["lng"]), 2),
        })
    out.sort(key=lambda x: (not x["emergency_24x7"] if emergency else 0, x["distance_km"]))
    return out[:limit]
