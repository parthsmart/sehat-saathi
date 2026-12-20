"""Medicines: prescription parsing safety, interactions, schedule and idempotent dose logging."""
import re
import uuid
from datetime import date

from fastapi.testclient import TestClient

from app.main import app
from app.services import medicines as med
from app.services import prescription as rx

from app.db import Base, engine

Base.metadata.create_all(engine)  # lifespan does this when the server starts
c = TestClient(app)

MESSY = """Dr. R. K. Sharma MBBS MD  Reg No 12345
Date: 12-05-2026   BP 140/90   Wt 72 kg
Rx
1. Tab. Telma 40  1-0-0  x 30 days
2) T.Glycomet 500mg 1-0-1 PC
Cap Pan 40 OD AC Tab Amlodlpine 5mg 0-0-1
Syp Crocin 5ml SOS
Tab Ecosprin 75 HS
Tab Xyzzol 10mg BD x 5 days
Tab Metolar 1/2-0-1
Tab Rosuvas 10
Review after 1 week. Walk daily 30 min.
"""


def _by_name(items):
    return {i["name_read"].lower(): i for i in items}


def test_never_invents_a_medicine():
    items = rx.parse(MESSY, use_ai=False)["items"]
    text = MESSY.lower()
    for i in items:
        assert i["name_read"].lower() in text  # every name is printed in the text
        assert i["line"].lower() in re.sub(r"[\n;]", " ", text) or i["line"].lower() in text
    names = set(_by_name(items))
    assert not names & {"dr", "review", "walk", "date", "bp"}


def test_dosing_shorthand():
    got = _by_name(rx.parse(MESSY, use_ai=False)["items"])
    assert got["telma"]["times"] == ["08:00"] and got["telma"]["duration_days"] == 30
    assert got["glycomet"]["times"] == ["08:00", "21:00"] and got["glycomet"]["with_food"] == "after"
    assert got["pan"]["times"] == ["08:00"] and got["pan"]["with_food"] == "before"
    assert got["amlodlpine"]["match"]["salt"] == "Amlodipine" and got["amlodlpine"]["times"] == ["21:00"]
    assert got["crocin"]["as_needed"] and got["crocin"]["times"] == []
    assert got["ecosprin"]["times"] == ["21:00"]
    assert "dose_varies" in got["metolar"]["reasons"] and got["metolar"]["needs_confirmation"]


def test_unknown_and_missing_frequency_are_flagged_not_guessed():
    got = _by_name(rx.parse(MESSY, use_ai=False)["items"])
    assert got["xyzzol"]["match"] is None and "not_in_catalogue" in got["xyzzol"]["reasons"]
    assert got["rosuvas"]["times"] == [] and "no_frequency" in got["rosuvas"]["reasons"]


def test_dates_and_bp_are_not_dosing():
    assert rx.parse("Date 1-1-2026\nBP 120/80", use_ai=False)["items"] == []


def test_ai_cannot_add_lines_not_in_text(monkeypatch):
    from app.services import llm
    monkeypatch.setattr(llm, "extractors", lambda: ["fake"])
    monkeypatch.setattr(llm, "call_many", lambda *a, **k: {"fake": {"lines": [
        "Tab Warfarin 5mg 1-0-0",        # not in the text: must be dropped
        "Losar 50 1-0-0",                 # in the text without "Tab": allowed, flagged
    ]}})
    out = rx.parse("Rx\nLosar 50 1-0-0\nfollow up", use_ai=True)
    names = [i["name_read"] for i in out["items"]]
    assert "Warfarin" not in " ".join(names)
    assert any(i["match"] and i["match"]["salt"] == "Losartan" for i in out["items"])


def test_interactions_and_duplicates():
    r = med.check_names(["Telma", "Cardace", "Brufen", "Losar", "nonsense-pill"])
    pairs = {frozenset(i["names"]) for i in r["interactions"]}
    assert frozenset({"Telmisartan", "Ramipril"}) in pairs
    assert frozenset({"Ibuprofen", "Ramipril"}) in pairs or frozenset({"Ibuprofen", "Telmisartan"}) in pairs
    assert {frozenset(d["names"]) for d in r["duplicates"]} == {frozenset({"Telmisartan", "Losartan"})}
    assert r["unknown"][0]["input"] == "nonsense-pill"
    for i in r["interactions"]:  # never tells people to stop a medicine
        assert not re.search(r"\b(stop|discontinue|don't take|do not take)\b", i["text"], re.I)


def test_search_and_savings():
    hits = c.get("/api/medicines/search", params={"q": "glycomet"}).json()
    assert hits[0]["salt"] == "Metformin" and hits[0]["saving_per_10"] > 0 and hits[0]["price_basis"]


TODAY = date.today().isoformat()  # medicines start today, so the schedule must be read for today


def test_schedule_and_idempotent_dose_log():
    h = {"X-User-Id": f"test-{uuid.uuid4().hex[:8]}"}
    m = c.post("/api/medications", headers=h, json={
        "name": "Glycomet 500", "catalogue_id": "metformin-500", "dose": 1, "times": ["21:00", "08:00"],
        "stock": 10, "refill_alert_days": 7}).json()
    assert m["times"] == ["08:00", "21:00"] and m["days_left"] == 5 and m["refill_due"]
    assert m["monthly_cost"]["saving"] > 0

    day = c.get("/api/medications/today", headers=h, params={"day": TODAY, "now": f"{TODAY}T08:30"}).json()
    assert [d["status"] for d in day["doses"]] == ["due", "upcoming"]

    body = {"scheduled_for": f"{TODAY}T08:00", "status": "taken"}
    for _ in range(3):  # offline retries
        r = c.post(f"/api/medications/{m['id']}/doses", headers=h, json=body)
        assert r.status_code == 200
    assert r.json()["stock"] == 9  # counted once
    assert c.post(f"/api/medications/{m['id']}/doses", headers=h,
                  json={"scheduled_for": f"{TODAY}T08:00", "status": "skipped"}).json()["stock"] == 10
    assert c.post(f"/api/medications/{m['id']}/doses", headers=h,
                  json={"scheduled_for": f"{TODAY}T09:15", "status": "taken"}).status_code == 422

    day = c.get("/api/medications/today", headers=h, params={"day": TODAY, "now": f"{TODAY}T23:00"}).json()
    assert [d["status"] for d in day["doses"]] == ["skipped", "missed"]

    other = {"X-User-Id": "someone-else"}
    assert c.post(f"/api/medications/{m['id']}/doses", headers=other, json=body).status_code == 404
    assert c.delete(f"/api/medications/{m['id']}", headers=h).status_code == 204
    assert c.get("/api/medications", headers=h).json() == []


def test_rejects_bad_times():
    r = c.post("/api/medications", headers={"X-User-Id": "t"}, json={"name": "x", "times": ["8am"]})
    assert r.status_code == 422
