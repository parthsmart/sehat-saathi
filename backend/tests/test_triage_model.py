"""Quality gates for the trained symptom classifier and the red-flag safety rules."""

from app.ml import triage, triage_model

RED_FLAG_CASES = [
    "severe chest pain and sweating", "सीने में दर्द और पसीना", "seene me dard ho raha hai", "he is unconscious and not responding",
    "my father fainted", "बेहोश हो गए", "face drooping and slurred speech", "cannot breathe properly lips blue", "heavy bleeding after accident",
    "child swallowed poison", "snake bite on leg", "सांप ने काटा", "I want to kill myself", "आत्महत्या का विचार", "pregnant and bleeding",
    "seizure for 5 minutes", "water broke at 34 weeks",
]


def test_red_flag_recall_is_total():
    missed = [c for c in RED_FLAG_CASES if not triage.red_flags(c)]
    assert missed == []


def test_model_beats_keyword_baseline_on_blind_set():
    m = triage_model.get_model().metrics["test_blind_multilingual"]
    assert m["top3_accuracy"] >= 0.85
    assert m["top1_accuracy"] >= 0.75
    assert m["top1_accuracy"] > m["baseline_keyword_top1"] + 0.2


def test_public_test_split():
    assert triage_model.get_model().metrics["test_public_symptom2diagnosis"]["top1_accuracy"] >= 0.9


def test_multilingual_examples():
    for text, want in [("papa ko 2 hafte se khansi aur balgam", "Pulmonology"), ("मोतियाबिंद, धुंधला दिखता है", "Ophthalmology"),
                       ("my 3 year old son has fever", "Pediatrics"), ("ghutne me dard seedhi chadhne par", "Orthopedics")]:
        top3 = [p["specialty"] for p in triage_model.classify(text)["specialties"]]
        assert want in top3, (text, top3)


def test_assistant_records_model_second_opinion(monkeypatch):
    from app.services import assistant
    monkeypatch.setattr(assistant, "_generate_and_review", lambda *a, **k: (None, "rules"))
    r = assistant.chat([{"role": "user", "content": "masoodon se khoon aata hai brush karte waqt"}])
    assert r["model_specialties"][0]["specialty"] == "Dentistry"
    assert r["model_specialties"][0]["probability"] > 0
