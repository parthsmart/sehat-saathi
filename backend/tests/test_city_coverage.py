"""Regression checks for real city coverage and Hindi/legacy spellings."""
import json
import re

from app.data.reference import CITIES
from app.data.seed import OSM_FILE, _pick, _ftype
from app.services.geo import haversine_km
from app.services.nlu import CITY_HI, _rules


def test_expansion_has_real_osm_facilities_and_aliases():
    snapshot = json.loads(OSM_FILE.read_text(encoding="utf8"))
    names = {c[0] for c in CITIES}
    assert len(names) == len(CITIES) >= 100
    assert names <= snapshot["cities"].keys()
    for city, _, _, lat, lng in CITIES:
        assert _rules(city, "en")["city"] == city
        rows = _pick(snapshot["cities"][city])
        assert any(_ftype(r) == "hospital" for r in rows), city
        if city == "Gaya":  # गया is also a common Hindi verb
            continue
        assert any(v == city and re.search("[ऀ-ॿ]", k) for k, v in CITY_HI.items()), city
        if city in snapshot["city_sources"]:
            source = snapshot["city_sources"][city]
            assert source["url"].startswith("https://") and source["snapshot"] <= snapshot["city_dates"][city]
            assert all(haversine_km(lat, lng, r["lat"], r["lng"]) <= 15.001 for r in rows)
    for alias, city in CITY_HI.items():
        assert _rules("CBC " + alias, "hi")["city"] == city
