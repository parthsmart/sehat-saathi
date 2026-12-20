"""Doctor search filters, against the seeded synthetic data."""
from fastapi.testclient import TestClient

from app.main import app

c = TestClient(app)


def get(**params):
    r = c.get("/api/doctors", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def test_fee_filter_and_default_sort():
    d = get(city="Lucknow", max_fee=500)
    assert all(x["source"] == "sample" and x["name"].startswith("Sample clinician ") for x in d["results"])
    fees = [x["consultation_fee"] for x in d["results"]]
    assert fees and max(fees) <= 500 and fees == sorted(fees)


def test_day_language_experience_and_distance():
    d = get(city="Lucknow", day="Sat", min_experience=15, max_distance_km=10, specialty="Cardiology")
    for x in d["results"]:
        assert "Sat" in x["available_days"] and x["experience_years"] >= 15
        assert x["distance_km"] <= 10 and x["specialty"] == "Cardiology"
    lang = get(city="Lucknow")["languages"][0]
    assert all(lang in x["languages"] for x in get(city="Lucknow", language=lang)["results"])


def test_sorts():
    exp = [x["experience_years"] for x in get(city="Lucknow", sort="experience")["results"]]
    assert exp == sorted(exp, reverse=True)
    dist = [x["distance_km"] for x in get(city="Lucknow", sort="distance")["results"]]
    assert dist == sorted(dist)


def test_bad_day_rejected():
    assert c.get("/api/doctors", params={"day": "Funday"}).status_code == 422
