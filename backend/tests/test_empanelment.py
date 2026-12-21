import json
from pathlib import Path

from app.data.empanelment import match


def test_distance_name_city_and_ambiguity():
    f = dict(osm="node/1", name="Sample Hospital", city="Test", lat=10, lng=76)
    def check(**changes):
        return match({**f, **changes}, [f], "sample", "2026-12-21")

    assert check(lat=10.008)[1]["pmjay_empanelled"]
    assert not check(lat=10.01)
    assert not check(city="Other")
    assert not check(name="Other Clinic")
    assert not match(f, [f, f], "sample", "2026-12-21")


def test_kerala_addresses_are_insufficient():
    data = json.loads((Path(__file__).parents[1] / "app/data/pmjay_unmatched.json").read_text(encoding="utf8"))
    assert len(data["rows"]) == 25
    assert all(match(row, [], data["source"], data["as_of"]) is None for row in data["rows"])



def test_official_matches_are_reproducible():
    from app.data.empanelment import EVIDENCE, VERIFIED
    from app.data.seed import OSM_FILE, _pick

    cities = json.loads(OSM_FILE.read_text(encoding="utf8"))["cities"]
    assert len(VERIFIED) == len(EVIDENCE) == 2
    for row in EVIDENCE:
        city = row["city"]
        candidates = [dict(city=city, **r) for r in _pick(cities[city])]
        assert match(row, candidates, row["pmjay_source"], row["pmjay_as_of"]) == (
            row["osm"], VERIFIED[city, row["osm"]])
