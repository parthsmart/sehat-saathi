"""Download real healthcare facilities for our 20 cities from OpenStreetMap (Overpass API).

Writes a snapshot to app/data/osm_facilities.json, which the seed uses on first start, so the app
never needs the internet for this. Re-run to fill in missing cities (add --refresh to download every city again):

    cd backend
    .venv\\Scripts\\python -m scripts.fetch_osm

Data (c) OpenStreetMap contributors, available under the Open Database Licence (ODbL).
"""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.data.reference import CITIES  # noqa: E402

ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
RADIUS_M = 15000
OUT = Path(__file__).resolve().parents[1] / "app" / "data" / "osm_facilities.json"
KEEP = [
    "name", "name:hi", "amenity", "healthcare", "healthcare:speciality", "operator", "operator:type",
    "beds", "emergency", "phone", "contact:phone", "website", "contact:website",
    "addr:housenumber", "addr:street", "addr:suburb", "addr:city", "addr:postcode",
]


def query(lat: float, lng: float) -> str:
    around = f"(around:{RADIUS_M},{lat},{lng})"
    return f"""[out:json][timeout:90];
(
  nwr["amenity"~"^(hospital|clinic)$"]["name"]{around};
  nwr["healthcare"~"^(hospital|clinic|laboratory)$"]["name"]{around};
);
out center tags;"""


def fetch(client: httpx.Client, q: str) -> list[dict]:
    last = None
    for attempt in range(4):
        for url in ENDPOINTS:
            try:
                r = client.post(url, data={"data": q})
                if r.status_code == 200 and r.content.lstrip().startswith(b"{"):
                    return r.json()["elements"]
                last = f"{url} HTTP {r.status_code}: {r.text[:120]!r}"  # busy servers reply with HTML
            except (httpx.HTTPError, ValueError) as e:
                last = f"{url} {e!r}"
            print("  retry:", last[:160], flush=True)
        time.sleep(30 * (attempt + 1))  # Overpass rate-limits bursts; back off politely
    raise RuntimeError(last)


def main() -> None:
    """Resumable: cities already in the snapshot are kept; the file is saved after every city."""
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    out: dict = {
        "source": "OpenStreetMap contributors (ODbL), via the Overpass API",
        "licence": "https://www.openstreetmap.org/copyright",
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "radius_km": RADIUS_M / 1000,
        "cities": old.get("cities", {}),
    }
    headers = {"User-Agent": "sehat-saathi-hackathon-prototype/0.1"}
    with httpx.Client(timeout=120, headers=headers) as client:
        for name, _state, _tier, lat, lng in CITIES:
            if name in out["cities"] and "--refresh" not in sys.argv:
                continue
            els = fetch(client, query(lat, lng))
            seen, rows = set(), []
            for e in els:
                tags = e.get("tags", {})
                c = e.get("center") or e
                if "lat" not in c:
                    continue
                key = (tags["name"].strip().lower(), round(c["lat"], 3), round(c["lon"], 3))
                if key in seen:
                    continue
                seen.add(key)
                rows.append({"osm": f"{e['type']}/{e['id']}", "lat": round(c["lat"], 6), "lng": round(c["lon"], 6),
                             **{k: tags[k].strip() for k in KEEP if k in tags}})
            rows.sort(key=lambda r: r["osm"])
            out["cities"][name] = rows
            OUT.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
            print(f"{name}: {len(rows)}", flush=True)
            time.sleep(5)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
