"""No network or real patient records required."""
import pytest
from app.services import assistant, llm


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(llm, "extractors", lambda: [])


def exchange(*lines):
    messages, results = [], []
    for line in lines:
        messages.append({"role": "user", "content": line})
        result = assistant.chat(messages)
        messages.append({"role": "assistant", "content": result["reply"]})
        results.append(result)
    return results


def test_knee_context():
    a, b, c, d = exchange("My knee hurts", "Three days", "Both", "Getting worse")
    assert "start" in a["reply"]
    assert "one knee" in b["reply"]
    assert "better" in c["reply"]
    assert "weight" in d["reply"] and len(d["follow_up_questions"]) == 1
    assert not d["specialties"]
    assert len({r["reply"] for r in (a,b,c,d)}) == 4


def test_skip_known_details_and_switch_topic():
    a, b = exchange("Both knees hurt for three months", "Actually I have a headache")
    assert "better" in a["reply"]
    assert "start" in b["reply"]


def test_hindi():
    a, b = exchange("मुझे दो दिन से बुखार है", "101")
    assert "तापमान" in a["reply"]
    assert "बढ़" in b["reply"]
    assert b["language"] == "hi"


def test_cost_then_city():
    a, b = exchange("How much could cataract surgery cost?", "Kanpur")
    assert "city" in a["reply"]
    assert b["estimate"] == {"code": "SX-CAT", "city": "Kanpur"}
    assert not b["specialties"]


def test_emergency_interrupts_questions():
    r = exchange("I have a cough", "I cannot breathe")[-1]
    assert r["show_emergency"] and not r["follow_up_questions"]


def test_question_is_visible_and_not_repeated(monkeypatch):
    monkeypatch.setattr(llm, "extractors", lambda: ["stub"])
    monkeypatch.setattr(llm, "judge_provider", lambda: None)
    monkeypatch.setattr(llm, "call_json", lambda *args: {
        "reply": "Let's narrow that down.", "urgency": "routine",
        "follow_up_questions": ["Is it one knee or both?", "How long?"]})
    a, b = exchange("My knee hurts", "Both")
    assert a["reply"].count("?") == 1
    assert "one knee" not in b["reply"]
    assert "start" in b["reply"]


def test_greeting_and_direct_request():
    a, b = exchange("Hello", "Which doctor should I see for knee pain?")
    assert not a["specialties"] and not a["suggested_tests"]
    assert "orthopedic doctor" in b["reply"] and b["specialties"][0]["specialty"] == "Orthopedics"


def test_short_answers_keep_specific_concern():
    a, b, c = exchange("My knee hurts", "Only when climbing stairs", "Three days")
    assert "one knee" in b["reply"]
    assert "stairs" in b["reply"]
    assert "better" in c["reply"]


def test_change_from_price_to_symptoms():
    a, b = exchange("How much is cataract surgery in Kanpur?", "My knee hurts")
    assert a["estimate"]["city"] == "Kanpur"
    assert "start" in b["reply"] and "estimate" not in b


def test_no_diagnosis_or_tests_for_ambiguous_request():
    a, b = exchange("I need some help", "I am in pain")
    assert "bothering" in a["reply"]
    assert "Where" in b["reply"]
    assert not b["suggested_tests"]


def test_chat_endpoint_conversation():
    from fastapi.testclient import TestClient
    from app.main import app

    history = []
    with TestClient(app) as client:
        for text in ("I have had a cough for two days", "Dry", "About the same", "32"):
            history.append({"role": "user", "content": text})
            response = client.post("/api/assistant/chat", json={"messages": history})
            assert response.status_code == 200
            data = response.json()
            history.append({"role": "assistant", "content": data["reply"]})
    assert "dry" in history[1]["content"]
    assert "better" in history[3]["content"]
    assert "How old" in history[5]["content"]
    assert "general physician" in history[7]["content"]


def test_roman_hindi_followup_and_explicit_language():
    a, b = exchange("Mere ghutne mein dard hai", "3 din se")
    assert "kab se" in a["reply"] and "dono" in b["reply"]
    assert "start" in assistant.chat([{"role": "user", "content": "Mere ghutne mein dard hai"}], "en")["reply"]


def test_dry_cough_and_switch():
    a = exchange("Mujhe 4 din se sukhi khansi hai")[0]
    assert "kam ho" in a["reply"] and "sukhi" not in a["reply"]
    a, b = exchange("My knee hurts", "Actually I have a headache")
    assert a["reply"] != b["reply"] and "headache" in b["reply"]


def test_worsening_after_navigation():
    result = exchange("My knee hurts", "Three days", "Both", "Only when climbing stairs", "It is getting worse")[-1]
    assert "worse" in result["reply"] and "cost" not in result["reply"]


@pytest.mark.parametrize("age,expected", [("7","Pediatrics"),("32","General Medicine"),("adult","General Medicine"),("6 years","Pediatrics")])
def test_age_changes_cough_routing(age,expected):
    a,b = exchange("Dry cough for 3 days, unchanged", age)
    assert "How old" in a["reply"] and not a["specialties"]
    assert [s["specialty"] for s in b["specialties"]] == [expected]


@pytest.mark.parametrize("message", [
    "My 8-year-old son has a dry cough for two days, unchanged",
    "मेरी बेटी 7 साल की है, दो दिन से सूखी खांसी है, वैसा ही है",
    "Mera beta 5 saal ka hai, 2 din se sukhi khansi hai, same hai",
])
def test_child_context(message):
    r = exchange(message)[0]
    assert [s["specialty"] for s in r["specialties"]] == ["Pediatrics"]


def test_knee_followup_yes_and_no():
    first = ["Mere ghutne mein dard hai","3 din se","dono mein","ab badh raha hai"]
    question, urgent = exchange(*first,"nahi")[-2:]
    assert "wazan" in question["reply"]
    assert urgent["urgency"] == "urgent" and not urgent["follow_up_questions"]
    for age,expected in [("9","Pediatrics"), ("40","Orthopedics")]:
        ask, final = exchange(*first,"haan",age)[-2:]
        assert "umar" in ask["reply"]
        assert [s["specialty"] for s in final["specialties"]] == [expected]


def test_infant_fever_and_inability_to_walk_skip_interview():
    for text in ["My 2-month-old has a fever","2 महीने के बच्चे को बुखार है","Knee hurts and I cannot walk"]:
        r = exchange(text)[0]
        assert r["urgency"] == "urgent" and not r["follow_up_questions"]


def test_question_model_used_without_diagnosis():
    a,b = exchange("My face is covered with pimples and blackheads","On my face")
    assert a["question_source"] == "local-tfidf"
    assert "skin" in a["reply"] and not a["specialties"]
    assert a["reply"] != b["reply"]


def test_age_is_not_symptom_duration():
    assert "start" in exchange("My 8 year old has a cough")[0]["reply"]
    assert "How old" in exchange("My cough has been dry for 2 years and is unchanged")[0]["reply"]


@pytest.mark.parametrize("lines,expected,detail", [
    (["चेहरे पर मुंहासे हैं", "तीन दिन से", "नहीं", "same", "२४"], "Dermatology", "फैल"),
    (["mere gaal pe pimples aa rahe hain", "2 din se", "nahi", "same", "23"], "Dermatology", "phail"),
    (["दो हफ्तों से खांस रही हूं", "सूखी", "वैसी ही है", "25"], "General Medicine", "बलगम"),
    (["meri beti ko khaansi hai", "6 saal", "3 din", "sukhi", "same"], "Pediatrics", "balgam"),
    (["दोनों आँखों में कल से जलन है", "वैसी ही है", "38"], "Ophthalmology", "बढ़"),
    (["dono ghutno mein 2 din se dard hai", "same", "36"], "Orthopedics", "kam ho"),
])
def test_bilingual_conversations(lines, expected, detail):
    replies = exchange(*lines)
    assert any(detail in r["reply"] for r in replies)
    assert all(len(r["follow_up_questions"]) == 1 and not r["specialties"] for r in replies[:-1])
    assert len({r["reply"] for r in replies}) == len(lines)
    assert [s["specialty"] for s in replies[-1]["specialties"]] == [expected]
    if expected == "Dermatology":
        assert replies[1]["question_source"] == "local-bilingual"
        assert ("उम्र" if detail == "फैल" else "umar") in replies[-2]["reply"]


def test_model_suggestion_requires_confirmation(monkeypatch):
    from app.ml import bilingual
    monkeypatch.setattr(bilingual, "predict", lambda _: "skin")
    a, b = exchange("mujhe ajeeb lag raha hai", "nahi")
    assert a["question_source"] == "local-bilingual"
    assert not a["specialties"] and not b["specialties"] and a["reply"] != b["reply"]
    assert exchange("मेरा बच्चा २ महीने का है उसे बुख़ार है")[0]["urgency"] == "urgent"
    assert exchange("saans nahi aa rahi hai")[0]["urgency"] == "emergency"


def test_bilingual_classifier_abstains_and_preserves_script():
    from app.ml import bilingual
    assert bilingual.predict("दो हफ्तों से खांस रही हूं") == "cough"
    assert bilingual.predict("gaal pe pimples aa rahe hain") == "skin"
    assert bilingual.predict("123 xyz") is None
    assert "बलगम" in exchange("दो हफ्तों से खांस रही हूं")[0]["reply"]
    assert "उम्र" in exchange("दो हफ्तों से खांस रही हूं", "dry", "same")[-1]["reply"]


@pytest.mark.parametrize("line,yes,expected", [
    ("कार्डियोलॉजी की ओपीडी कहाँ है", "हाँ", "Cardiology"),
    ("dermatology ki opd kab hai", "haan", "Dermatology"),
    ("ortho doctor ka appointment chahiye", "haan", "Orthopedics"),
    ("न्यूरोलॉजी विभाग कहाँ है", "हाँ", "Neurology"),
    ("ENT ki opd kahan hai", "haan", "ENT"),
    ("urology ki appointment leni hai", "haan", "Urology"),
    ("त्वचा रोग विशेषज्ञ की ओपीडी कहाँ है", "हाँ", "Dermatology"),
    ("cardiologist ko dikhana hai", "haan", "Cardiology"),
])
def test_requested_department(line, yes, expected):
    a, b = exchange(line, yes)
    assert not a["specialties"] and len(a["follow_up_questions"]) == 1
    assert a["question_source"] in {"mediq", "department-alias"}
    assert [s["specialty"] for s in b["specialties"]] == [expected]
    assert not b["follow_up_questions"]


def test_department_is_not_a_symptom_referral():
    line = "ENT ki opd kahan hai"
    a, b = exchange(line, "nahi")
    assert a["question_source"] == "mediq"
    assert not b["specialties"] and a["reply"] != b["reply"]
    assert exchange(line, "saans nahi aa rahi hai")[-1]["urgency"] == "emergency"
    assert "khansi" in exchange(line, "mujhe khansi hai")[-1]["reply"].lower()
    assert not exchange("ENT or dermatology appointment")[0]["specialties"]
    assert "question_source" not in exchange("ENT appointment dard hai")[0]
