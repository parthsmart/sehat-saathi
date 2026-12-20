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
    assert len(data["rows"]) == 27
    assert all(match(row, [], data["source"], data["as_of"]) is None for row in data["rows"])
