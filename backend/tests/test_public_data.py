"""Real public data: OpenStreetMap facilities and official PM-JAY package rates."""
import json

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.data import seed as seed_mod
from app.data.reference import PMJAY_RATES, PROCEDURES
from app.db import Base
from app.main import app
from app.models import City, Hospital, Procedure

c = TestClient(app)


def test_pmjay_rates_are_known_procedures_and_tiers_ascend():
    codes = {p[0] for p in PROCEDURES}
    for code, (hbp, _name, t3, t2, t1, implant, _note) in PMJAY_RATES.items():
        assert code in codes, code
        assert hbp[:2].isalpha() and t3 <= t2 <= t1, code
        assert implant is None or implant > 0


def test_cataract_rate_matches_hbp_2022():
    est = c.post("/api/estimate", json={"procedure_code": "SX-CAT", "city": "Gorakhpur"})
    assert est.status_code == 200, est.text
    pm = est.json()["pmjay"]
    assert pm["code"] == "SE020A" and pm["rate"] == 4500 and pm["implant"] == 3000  # Gorakhpur is tier 3


def test_category_and_type_inference():
    row = lambda name, **kw: {"name": name, "osm": "node/1", "lat": 0, "lng": 0, "amenity": "hospital", **kw}
    assert seed_mod._category(row("District Hospital Gorakhpur")) == "government"
    assert seed_mod._category(row("Apollo Medics")) == "corporate"
    assert seed_mod._category(row("Ramakrishna Mission Sevashrama")) == "trust"
    assert seed_mod._category(row("Sharma Nursing Home")) == "private"
    assert seed_mod._category(row("City Hospital", **{"operator:type": "government"})) == "government"
    assert seed_mod._ftype(row("Pathkind Diagnostics", amenity="clinic")) == "diagnostic"
    assert seed_mod._ftype(row("Dr Gupta Clinic", amenity="clinic")) == "clinic"


def test_seed_uses_real_facilities_without_invented_ratings(tmp_path, monkeypatch):
    snap = {"cities": {"Lucknow": [
        {"osm": f"node/{i}", "lat": 26.85 + i / 1000, "lng": 80.95, "amenity": "hospital", "name": f"Test Hospital {i}",
         "beds": "120", "emergency": "yes", "phone": "+91 522 000000"} for i in range(8)]}}
    f = tmp_path / "osm.json"
    f.write_text(json.dumps(snap), encoding="utf-8")
    monkeypatch.setattr(seed_mod, "OSM_FILE", f)
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as db:
        seed_mod.seed(db)
        lko = db.query(City).filter_by(name="Lucknow").one()
        real = db.query(Hospital).filter_by(city_id=lko.id, source="osm").all()
        assert len(real) == 8
        assert all(h.rating is None and h.osm_id and h.beds == 120 and h.emergency_24x7 for h in real)
        # a city missing from the snapshot still works, with clearly labelled sample facilities
        agra = db.query(City).filter_by(name="Agra").one()
        sample = db.query(Hospital).filter_by(city_id=agra.id).all()
        assert sample and all(h.source == "synthetic" and h.name.endswith("(sample)") for h in sample)
        assert db.get(Procedure, "SX-TKR").pmjay["rates"]["3"] == 36400


def test_karnataka_snapshot_and_aliases():
    from app.services.nlu import _rules

    snapshot = json.loads(seed_mod.OSM_FILE.read_text(encoding="utf-8"))
    for city, aliases in [("Belagavi", ["बेलगावी", "Belgaum"]), ("Davanagere", ["दावणगेरे", "Davangere"])]:
        assert seed_mod._pick(snapshot["cities"][city])
        assert snapshot["city_dates"][city]
        for alias in aliases:
            assert _rules(f"CBC {alias}", "en")["city"] == city
