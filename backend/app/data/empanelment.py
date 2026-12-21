"""Only audited OSM IDs can carry official PM-JAY status."""
import json
from pathlib import Path
from difflib import SequenceMatcher

from ..services.geo import haversine_km

# SHA supplies empanelment, the Kerala health department supplies institution coordinates.
EVIDENCE = json.loads(Path(__file__).with_name("pmjay_verified.json").read_text(encoding="utf8"))
VERIFIED = {
    (row["city"], row["osm"]): {k: row[k] for k in ("pmjay_empanelled", "pmjay_source", "pmjay_as_of")}
    for row in EVIDENCE
}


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
