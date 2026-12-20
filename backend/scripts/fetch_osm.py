"""Download real healthcare facilities for every city in reference.CITIES from OpenStreetMap (Overpass API).

Writes a snapshot to app/data/osm_facilities.json, which the seed uses on first start, so the app
never needs the internet for this. Re-run to fill in missing cities (add --refresh to download every city again):

    cd backend
    .venv\\Scripts\\python -m scripts.fetch_osm

When mirrors are busy, download HOT_URL and run with --hot path/to/archive.zip.
This reads the dated India extract offline and only fills missing cities by default.

Data (c) OpenStreetMap contributors, available under the Open Database Licence (ODbL).
"""

from __future__ import annotations

import argparse
import hashlib
import zipfile
import json
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.data.reference import CITIES  # noqa: E402
from app.services.geo import haversine_km  # noqa: E402
from app.services.live_osm import rows_from_elements  # noqa: E402

ENDPOINTS = ["https://overpass.private.coffee/api/interpreter", "https://overpass-api.de/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
RADIUS_M = 15000
OUT = Path(__file__).resolve().parents[1] / "app" / "data" / "osm_facilities.json"
KEEP = [
    "name", "name:hi", "amenity", "healthcare", "healthcare:speciality", "operator", "operator:type",
    "beds", "emergency", "phone", "contact:phone", "website", "contact:website",
    "addr:housenumber", "addr:street", "addr:suburb", "addr:city", "addr:postcode",
]


def query(lat: float, lng: float) -> str:
    # Use the spatial index first and check exact centre distance locally.
    dy = RADIUS_M / 110_000
    dx = dy / math.cos(math.radians(lat))
    bounds = f"({lat-dy:.6f},{lng-dx:.6f},{lat+dy:.6f},{lng+dx:.6f})"
    return f"""[out:json][timeout:90];
(
  nwr["amenity"~"^(hospital|clinic)$"]["name"]{bounds};
  nwr["healthcare"~"^(hospital|clinic|laboratory)$"]["name"]{bounds};
);
out center tags;"""


def fetch(client: httpx.Client, q: str) -> list[dict]:
    last = None
    for attempt in range(4):
        for url in ENDPOINTS:
            try:
                r = client.get(url, params={"data": q})
                if r.status_code == 200 and r.content.lstrip().startswith(b"{"):
                    payload = r.json()
                    if payload.get("remark") or not isinstance(payload.get("elements"), list):
                        raise ValueError("Incomplete Overpass response")
                    return payload["elements"]
                last = f"{url} HTTP {r.status_code}: {r.text[:120]!r}"  # busy servers reply with HTML
            except (httpx.HTTPError, ValueError) as e:
                last = f"{url} {e!r}"
            print("  retry:", last[:160], flush=True)
        time.sleep(30 * (attempt + 1))  # Overpass rate-limits bursts; back off politely
    raise RuntimeError(last)


HOT_URL = "https://production-raw-data-api.s3.amazonaws.com/ISO3/IND/health_facilities/hotosm_ind_health_facilities_osm_geojson.zip"


def hot_elements(path: Path, missing: list) -> tuple[dict, dict]:
    """Read HOT India GeoJSON once. Use bounding-box centres like Overpass out center."""
    with zipfile.ZipFile(path) as archive:
        date = json.loads(archive.read("metadata.json"))["properties"]["datetime"][:10]
        features = json.loads(archive.read("health_facilities.geojson"))["features"]
    groups = {c[0]: [] for c in missing}
    for feature in features:
        p, g = feature["properties"], feature["geometry"]
        if not g or not (p.get("name") or "").strip():
            continue
        if p.get("amenity") not in ("hospital", "clinic") and p.get("healthcare") not in (
            "hospital", "clinic", "laboratory"
        ):
            continue
        coords = g["coordinates"]
        if g["type"] == "Point":
            lng, lat = coords[:2]
        elif g["type"] in ("Polygon", "MultiPolygon"):
            polygons = [coords] if g["type"] == "Polygon" else coords
            xs, ys = zip(*(point[:2] for poly in polygons for point in poly[0]))
            lng, lat = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        else:
            continue
        for name, _, _, y, x in missing:
            if abs(lat - y) > 0.14 or abs(lng - x) > 0.18 or haversine_km(y, x, lat, lng) > RADIUS_M / 1000:
                continue
            kind, osm_id = p["id"].split("/")
            tags = {k: p[k.replace(":", "_")] for k in KEEP if p.get(k.replace(":", "_"))}
            groups[name].append(dict(type=kind, id=osm_id, lat=lat, lon=lng, tags=tags))
    return groups, dict(url=HOT_URL, snapshot=date, sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def main() -> None:
    """Resumable: cities already in the snapshot are kept; the file is saved after every city."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--hot", type=Path, help="Local HOT India health facilities GeoJSON zip")
    args = parser.parse_args()
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    out: dict = {
        "source": "OpenStreetMap contributors (ODbL), via Overpass unless specified in city_sources",
        "licence": "https://www.openstreetmap.org/copyright",
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "radius_km": RADIUS_M / 1000,
        "osm_url": "https://www.openstreetmap.org/{osm}",
        "city_dates": old.get("city_dates", {c: old.get("fetched_at") for c in old.get("cities", {})}),
        "cities": old.get("cities", {}),
    }
    pending = [c for c in CITIES if args.refresh or c[0] not in out["cities"]]
    out["city_sources"] = old.get("city_sources", {})
    if args.hot:
        groups, source = hot_elements(args.hot, pending)
    headers = {"User-Agent": "sehat-saathi-hackathon-prototype/0.1"}
    with httpx.Client(timeout=120, headers=headers) as client:
        for name, _state, _tier, lat, lng in pending:
            els = groups[name] if args.hot else fetch(client, query(lat, lng))
            rows = [row for row in rows_from_elements(els)
                    if haversine_km(lat, lng, row["lat"], row["lng"]) <= RADIUS_M / 1000]
            if not rows:
                print(f"{name}: no facilities, leaving snapshot unchanged")
                continue
            if args.hot:
                out["city_sources"][name] = source
            else:
                out["city_sources"].pop(name, None)
            out["cities"][name] = rows
            out["city_dates"][name] = out["fetched_at"]
            temp = OUT.with_suffix(".tmp")
            temp.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
            temp.replace(OUT)
            print(f"{name}: {len(rows)}", flush=True)
            if not args.hot:
                time.sleep(5)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
