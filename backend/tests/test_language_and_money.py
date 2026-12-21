"""Prices use Indian grouping, Hindi text exists wherever English is sent, and the assistant keeps one language."""
import re

import pytest
from fastapi.testclient import TestClient

from app.config import DISCLAIMER_EN, DISCLAIMER_HI
from app.data.reference import COST_HEADS, COST_HEADS_HI
from app.db import SessionLocal
from app.main import app
from app.ml import cost_model
from app.services import assistant, insights, journey, llm, ranking, schemes
from app.services.money import inr

WESTERN = re.compile(r"₹\d{3},\d{3}")
DEVANAGARI = re.compile(r"[ऀ-ॿ]")


@pytest.fixture(scope="module", autouse=True)
def filled_database():
    """Starting the app creates and fills the tables, so a fresh checkout passes too."""
    with TestClient(app):
        yield


@pytest.mark.parametrize("n,text", [(0, "₹0"), (950, "₹950"), (4500, "₹4,500"), (250400, "₹2,50,400"),
                                    (12345678, "₹1,23,45,678"), (99999.6, "₹1,00,000"), (-250400, "-₹2,50,400")])
def test_inr(n, text):
    assert inr(n) == text


def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from _strings(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _strings(v)


def test_no_western_grouping_in_any_answer():
    with SessionLocal() as db:
        est = cost_model.estimate(db, "SX-TKR", city="Lucknow", hospital_category="corporate")
        answers = [insights.buffer(est), insights.cost_drivers(db, est),
                   journey.optimize(db, "SX-TKR", city="Lucknow", budget=300000),
                   schemes.check(db, state="Uttar Pradesh", age=72, procedure_code="SX-CABG", city="Lucknow")]
    text = "\n".join(s for a in answers for s in _strings(a))
    assert "₹" in text and not WESTERN.search(text)


def test_every_cost_head_and_extra_has_hindi():
    assert {h for heads in COST_HEADS.values() for h in heads} <= set(COST_HEADS_HI)
    with SessionLocal() as db:
        est = cost_model.estimate(db, "SX-TKR", city="Lucknow", hospital_category="private")
    rows = [b["head_hi"] for b in est["breakdown"]] + [x["item_hi"] for x in est["additional_expenses"]]
    assert est["additional_expenses"] and all(DEVANAGARI.search(r) for r in rows)
    assert DEVANAGARI.search(est["data_source"]["label_hi"])


def test_ranking_reasons_match_in_both_languages():
    c = [{"id": i, "cost": 100000 + i * 250400, "distance_km": 5.0 + i, "rating": None, "nabh": bool(i), "beds": 50,
          "emergency_24x7": True, "accepts_pmjay": True} for i in range(3)]
    for r in ranking.rank(c, None):
        assert len(r["reasons"]) == len(r["reasons_hi"]) and all(DEVANAGARI.search(x) for x in r["reasons_hi"])
        assert not WESTERN.search(" ".join(r["reasons"] + r["reasons_hi"]))


def _draft(**kw):
    return {"reply": "Please see a doctor who treats diabetes.", "language": "en", "urgency": "routine", "red_flags": [],
            "specialties": [{"specialty": "Endocrinology", "reason": "Treats diabetes"}], "suggested_tests": [],
            "follow_up_questions": [], "show_emergency": False, **kw}


def _ask(monkeypatch, text, drafts, lang=None):
    """Run chat with fake models: each call takes the next draft, and review calls pass."""
    prompts, queue = [], list(drafts)

    def fake(name, system, *_):
        prompts.append(system)
        if "Requested reply language" in system and "follow_up_questions alike" in system:
            return queue.pop(0) if queue else None
        return {"safe": True, "urgency": "routine", "problems": [], "revised_reply": None}
    monkeypatch.setattr(llm, "extractors", lambda: ["a", "b"])
    monkeypatch.setattr(llm, "judge_provider", lambda: None)
    monkeypatch.setattr(llm, "call_json", fake)
    return assistant.chat([{"role": "user", "content": text}], lang), prompts


ENGLISH = "Which doctor should I see for diabetes?"


def test_english_question_never_gets_hindi_disclaimer_or_hinglish_question(monkeypatch):
    bad = _draft(language="hi", follow_up_questions=["Aapko sugar kab se hai aur kya aap dawai le rahe hain?"])
    r, prompts = _ask(monkeypatch, ENGLISH, [bad])
    assert r["engine"] != "rules" and r["language"] == "en" and r["disclaimer"] == DISCLAIMER_EN
    assert "Aapko" not in r["reply"] and r["follow_up_questions"] == []
    assert "English only" in prompts[0]


def test_english_follow_up_question_is_kept(monkeypatch):
    q = "Have you had a blood sugar test this year?"
    r, _ = _ask(monkeypatch, ENGLISH, [_draft(follow_up_questions=[q])])
    assert r["reply"].endswith(q)


def test_wrong_language_reply_falls_to_the_next_model(monkeypatch):
    r, _ = _ask(monkeypatch, ENGLISH, [_draft(reply="कृपया डॉक्टर से मिलें।", language="hi"), _draft()])
    assert r["reply"].startswith("Please see") and r["disclaimer"] == DISCLAIMER_EN


def test_hindi_question_gets_hindi_throughout(monkeypatch):
    good = _draft(reply="कृपया शुगर के डॉक्टर से मिलें।", language="en",
                  follow_up_questions=["When did it start?"], specialties=[{"specialty": "Endocrinology", "reason": "शुगर का इलाज"}])
    r, _ = _ask(monkeypatch, "शुगर के लिए किस डॉक्टर को दिखाऊं?", [good])
    assert r["language"] == "hi" and r["disclaimer"] == DISCLAIMER_HI and "When did" not in r["reply"]


def test_hinglish_question_still_gets_hinglish(monkeypatch):
    r, prompts = _ask(monkeypatch, "Mujhe diabetes hai, kahan dikhana chahiye?",
                      [_draft(reply="Aapko sugar ke doctor ko dikhana chahiye.", follow_up_questions=["Yeh kab se hai?"])])
    assert "Romanized Hinglish" in prompts[0] and r["reply"].startswith("Aapko") and "kab se" in r["reply"]


def test_model_card_has_hindi_for_every_text():
    with SessionLocal() as db:
        card = insights.model_card(db)
    for key in ("what_it_does", "model", "training_data", "performance_note", "safety", "label"):
        assert DEVANAGARI.search(card[f"{key}_hi"]), key
    for key in ("intended_use", "not_for", "limitations"):
        assert len(card[key]) == len(card[f"{key}_hi"]) and all(DEVANAGARI.search(x) for x in card[f"{key}_hi"])
    assert all(DEVANAGARI.search(s["name_hi"] + s["source_hi"]) for s in card["data_sources"])
    assert DEVANAGARI.search(card["performance"]["split_hi"])
