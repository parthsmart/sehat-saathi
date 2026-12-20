"""Only audited OSM IDs can carry official PM-JAY status."""
from difflib import SequenceMatcher

from ..services.geo import haversine_km

# Keyed by (city, OSM ID). Kerala's district list has no coordinates.
VERIFIED = {}


def match(row, facilities, source, as_of):
    if not row.get("city") or any(row.get(k) is None for k in ("lat", "lng")):
        return None
    def clean(name):
        return " ".join(name.casefold().split())

    hits = [f for f in facilities if f["city"] == row["city"]
            and SequenceMatcher(None, clean(row["name"]), clean(f["name"])).ratio() >= 0.85
            and haversine_km(row["lat"], row["lng"], f["lat"], f["lng"]) <= 1]
    if len(hits) == 1:
        return hits[0]["osm"], dict(pmjay_empanelled=True, pmjay_source=source, pmjay_as_of=as_of)
    return None
