"""Totals add up, unsuitable centres are not suggested, and nothing unverified is stated as fact."""
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import quote, suitability


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.mark.parametrize("name", ["Primary Health Centre Rampur", "Government Ayurvedic Dispensary", "Urban PHC Alambagh"])
def test_primary_care_is_recognised(name):
    assert suitability.is_primary_care(name)


@pytest.mark.parametrize("name", ["Mayur Hospital", "Yogananda Hospital", "Siddharth Hospital", "City Hospital & Diagnostic Center"])
def test_real_hospitals_are_not_caught(name):
    assert not suitability.is_primary_care(name)


@pytest.mark.parametrize("code,cat", [("SX-TKR", "private"), ("SX-CAT", "government"), ("SX-TKR", "corporate")])
def test_estimate_lines_add_up_to_the_total(client, code, cat):
    r = client.post("/api/estimate", json={"procedure_code": code, "city": "Lucknow", "hospital_category": cat}).json()
    b = r["buffer"]
    assert sum(x["amount"] for x in b["lines"]) == b["plan_for"]
    assert b["lines"][0]["amount"] == r["estimate"]["typical"]


def test_quote_adds_up_and_questions_use_its_own_words(client):
    text = client.get("/api/quote/sample").json()["text"]
    r = client.post("/api/quote/analyze", json={"text": text}).json()
    a, heads = r["adjusted_total"], r["heads"]
    extra = sum(h["estimated_amount"] or 0 for h in heads if h["status"] == "excluded")
    unclear = sum(h["estimated_amount"] or 0 for h in heads if h["status"] == "unclear" and h["key"] != "package")
    assert a["likely"] == a["quoted"] + extra
    assert a["possible_max"] == a["likely"] + unclear
    amounts = [q["amount"] or 0 for q in r["questions"] if q["head"] != "package"]
    assert amounts == sorted(amounts, reverse=True)
    out = [q for q in r["questions"] if q["status"] == "excluded"]
    assert out and all(q["en"].startswith('Your quotation says "') for q in out)


def test_question_without_an_amount_makes_no_claim():
    q = quote._question({"key": "extra_stay", "status": "unclear", "evidence": "", "estimated_amount": None})
    assert "estimate" not in q["en"] and q["amount"] is None


def test_pmjay_is_only_claimed_from_the_official_list():
    assert suitability.scheme_reason({"category": "private", "accepts_pmjay": True}) is None
    en, _ = suitability.scheme_reason({"category": "government", "accepts_pmjay": True})
    assert "may take" in en
    en, _ = suitability.scheme_reason({"pmjay_empanelled": True, "pmjay_as_of": "2026-09"})
    assert "official" in en


def test_compare_says_where_each_price_sits(client):
    r = client.post("/api/compare", json={"procedure_code": "SX-CAT", "city": "Lucknow"}).json()
    assert r["results"]
    for h in r["results"]:
        lo, hi = h["ml_range"]["low"], h["ml_range"]["high"]
        assert h["vs_type"] == ("above" if h["cost"] > hi else "below" if h["cost"] < lo else "within")
        assert h["evidence"]["price"]["status"] == "estimated"
        assert not suitability.is_primary_care(h["name"])


def test_sample_hospital_is_labelled_sample():
    h = SimpleNamespace(source="synthetic", city=SimpleNamespace(name="Lucknow"), osm_id=None, name="Demo Hospital")
    assert suitability.evidence(h)["listing"]["status"] == "sample"


def test_model_card_shows_routing_tests_with_their_limits(client):
    r = client.get("/api/model-card").json()["routing"]
    assert len(r["sets"]) == 3 and "No doctor" in r["note"]


def test_plan_budget_uses_what_was_actually_paid():
    from types import SimpleNamespace as N

    from app.routers.plans import plan_dict

    def item(i, est, actual=None, done=False):
        return N(id=i, kind="procedure", title="x", scheduled_on=None, hospital_id=None,
                 estimated_cost=est, actual_cost=actual, done=done)

    plan = N(id=1, title="t", notes="", budget=30000, created_at=None,
             items=[item(1, 18000, 19500, True), item(2, 7550)])
    totals = plan_dict(plan)["totals"]
    assert totals == {"estimated": 25550, "spent": 19500, "expected": 27050,
                      "remaining_budget": 2950, "over_budget": False}

    plan.items[0].actual_cost = 23000
    assert plan_dict(plan)["totals"]["over_budget"] is True
    plan.items[0].done = False  # unticked by mistake: no longer counted as paid
    assert plan_dict(plan)["totals"]["spent"] == 0


def test_equipment_is_never_claimed_for_a_real_hospital(client):
    rows = client.get("/api/facilities", params={"lat": 26.85, "lng": 80.95, "limit": 50}).json()["results"]
    real = [r for r in rows if r["source"] == "osm"]
    assert real and all(r["services"] == [] for r in real)
