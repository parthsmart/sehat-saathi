"""Cost drivers, buffer, journey savings, model card and the scheme check."""
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def c():
    with TestClient(app) as client:  # runs startup: tables, seed, model
        yield client


def _estimate(c, code="SX-HERN", **kw):
    r = c.post("/api/estimate", json={"procedure_code": code, "city": "Gorakhpur", **kw})
    assert r.status_code == 200, r.text
    return r.json()


def test_estimate_keeps_its_shape_and_adds_drivers_and_buffer(c):
    e = _estimate(c, hospital_category="private", room="private")
    for key in ("estimate", "confidence", "breakdown", "pmjay", "data_source"):
        assert key in e
    assert "median_mape" in e["data_source"]["model_metrics"]  # the existing estimate page reads this

    d = e["cost_drivers"]
    factors = {f["factor"]: f for f in d["factors"]}
    assert set(factors) == {"hospital_category", "nabh", "city_tier", "room"}  # never age or other conditions
    for f in factors.values():
        assert sum(o["current"] for o in f["options"]) == 1
        assert f["label_hi"] and all(o["label_hi"] for o in f["options"])
    gov = next(o for o in factors["hospital_category"]["options"] if o["value"] == "government")
    assert gov["difference"] < 0  # a government hospital is cheaper than private
    assert d["savings_tips"] and d["savings_tips"][0]["saving"] > 0
    assert all(t["text"] and t["text_hi"] for t in d["savings_tips"])

    b = e["buffer"]
    assert b["amount"] >= e["estimate"]["high"] - e["estimate"]["typical"]
    assert abs(b["plan_for"] - (e["total_with_likely_extras"]["typical"] + b["amount"])) <= 100


def test_day_care_treatment_has_no_room_lever(c):
    e = _estimate(c, code="SX-CAT")  # cataract is day care: no room to choose
    assert "room" not in {f["factor"] for f in e["cost_drivers"]["factors"]}


def test_cheapest_choices_give_no_tips_for_those_factors(c):
    e = _estimate(c, hospital_category="government", room="general", nabh=False)
    tipped = {t["factor"] for t in e["cost_drivers"]["savings_tips"]}
    assert "hospital_category" not in tipped and "room" not in tipped


def test_journey_has_structured_savings(c):
    r = c.post("/api/journey/optimize", json={"procedure_code": "SX-CAT", "city": "Lucknow"})
    assert r.status_code == 200, r.text
    j = r.json()
    if len(j["results"]) < 2:
        pytest.skip("not enough hospitals")
    s = j["savings"]
    assert s["vs_most_expensive"]["rupees"] >= 0 and s["buffer"] >= 0
    rec = next(x for x in j["results"] if x["id"] == j["recommended"])
    assert rec["savings"] == s
    if s["vs_cheapest_procedure"]:
        assert s["vs_cheapest_procedure"]["rupees"] > 0


def test_model_card(c):
    r = c.get("/api/model-card")
    assert r.status_code == 200, r.text
    m = r.json()
    assert m["counts"]["facilities"] > 0 and m["counts"]["treatments"] > 0
    assert "median_error" in m["performance"] and m["performance"]["median_error"].endswith("%")
    kinds = {s["kind"] for s in m["data_sources"]}
    assert kinds == {"real", "synthetic"}
    assert m["limitations"] and m["not_for"]


def test_scheme_check_senior_with_card(c):
    r = c.post("/api/schemes/check", json={"age": 72, "ayushman_card": "yes", "city": "Gorakhpur",
                                           "procedure_code": "SX-CAT"})
    assert r.status_code == 200, r.text
    s = r.json()
    ids = {x["id"]: x for x in s["schemes"]}
    assert ids["pmjay"]["status"] == "likely" and ids["vay_vandana"]["status"] == "likely"
    assert "esic" not in ids and "cghs" not in ids
    cov = s["coverage"]
    assert cov["in_pmjay_package_list"] and cov["package"]["total"] == 7500  # tier-3 cataract: 4500 + 3000 lens
    assert cov["if_covered"]["treatment"] == 0 and cov["if_not_covered"]["typical"] > 0
    assert cov["nearby_pmjay_hospitals"] and all(h["distance_km"] >= 0 for h in cov["nearby_pmjay_hospitals"])
    assert s["disclaimer"] and s["disclaimer_hi"]


def test_scheme_check_never_says_eligible_without_card(c):
    s = c.post("/api/schemes/check", json={"age": 40, "ayushman_card": "not_sure", "esic": True,
                                           "state": "Maharashtra"}).json()
    ids = {x["id"]: x for x in s["schemes"]}
    assert ids["pmjay"]["status"] == "check" and "vay_vandana" not in ids
    assert ids["esic"]["status"] == "likely"
    assert s["state_scheme"]["name"].startswith("Mahatma Jyotiba Phule")
    assert s["coverage"] is None
    for x in s["schemes"]:
        assert x["source_url"].startswith("https://") and x["checked_on"]
    assert "eligible" not in " ".join(x["status_text"] for x in s["schemes"]).lower()


def test_scheme_check_rejects_bad_input(c):
    assert c.post("/api/schemes/check", json={"ayushman_card": "maybe"}).status_code == 422
