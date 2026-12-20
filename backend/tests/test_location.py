"""Near-me: nearest covered city, and the live OpenStreetMap lookup (network mocked)."""
from fastapi.testclient import TestClient

from app.main import app
from app.services import live_osm

client = TestClient(app)


def test_nearest_city_inside_and_outside_coverage():
    with client:
        r = client.get("/api/cities/nearest", params={"lat": 26.76, "lng": 83.37}).json()  # Gorakhpur
        assert r["city"] == "Gorakhpur" and r["covered"] is True
        far = client.get("/api/cities/nearest", params={"lat": 25.0, "lng": 92.0}).json()  # rural north-east
        assert far["covered"] is False and far["distance_km"] > 40


ELEMENTS = [
    {"type": "node", "id": 1, "lat": 25.001, "lon": 92.001, "tags": {"name": "District Hospital", "amenity": "hospital", "operator:type": "government"}},
    {"type": "node", "id": 2, "lat": 25.02, "lon": 92.0, "tags": {"name": "Sharma Clinic", "amenity": "clinic"}},
    {"type": "node", "id": 3, "lat": 25.0, "lon": 92.0, "tags": {"name": "Shiv Mandir", "amenity": "hospital"}},  # junk
    {"type": "node", "id": 4, "lat": 25.001, "lon": 92.001, "tags": {"name": "District Hospital", "amenity": "hospital"}},  # duplicate
]


def test_live_lookup_filters_and_sorts(monkeypatch):
    monkeypatch.setattr(live_osm, "fetch_rows", lambda lat, lng, r: live_osm.rows_from_elements(ELEMENTS))
    with client:
        res = client.get("/api/facilities/live", params={"lat": 25.0, "lng": 92.0}).json()["results"]
        assert [x["name"] for x in res] == ["District Hospital", "Sharma Clinic"]
        assert res[0]["source"] == "osm-live" and res[0]["emergency_24x7"] and res[0]["accepts_pmjay"]
        em = client.get("/api/facilities/emergency", params={"lat": 25.0, "lng": 92.0}).json()["results"]
        assert em[0]["name"] == "District Hospital"  # live hospital beats a DB one hundreds of km away


def test_live_lookup_failure_is_503(monkeypatch):
    def boom(*a):
        raise RuntimeError("busy")
    monkeypatch.setattr(live_osm, "fetch_rows", boom)
    with client:
        assert client.get("/api/facilities/live", params={"lat": 25.0, "lng": 92.0}).status_code == 503
        assert client.get("/api/facilities/emergency", params={"lat": 25.0, "lng": 92.0}).status_code == 200
