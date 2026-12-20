"""Offline behavior checks using hand-written examples outside the training templates."""
import pytest

from app.ml import symptom_groups
from app.services import assistant, llm


def chat(*lines):
    history, results = [], []
    for line in lines:
        history.append({"role": "user", "content": line})
        response = assistant.chat(history)
        history.append({"role": "assistant", "content": response["reply"]})
        results.append(response)
    return results


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(llm, "extractors", lambda: [])


@pytest.mark.parametrize("lines, expected", [
    (["My nose is running and I keep sneezing","Yesterday","No","About the same","29"], "General Medicine"),
    (["मेरी नाक बह रही है और बार बार छींक आ रही है","कल से","नहीं","वैसा ही है","८"], "Pediatrics"),
    (["naak beh rahi hai aur chheenk aa rahi hai","kal se","nahi","same","27"], "General Medicine"),
    (["I have a headache and nausea since yesterday","No","same","34"], "General Medicine"),
    (["कल से सिर में दर्द है और मतली है","नहीं","वैसा ही है","३०"], "General Medicine"),
    (["kal se sar dard aur ulti jaisa lag raha hai","nahi","same","23"], "General Medicine"),
    (["I am 38 and have headache and nausea since yesterday, same as before. My doctor recommended a specialist."], "Neurology"),
    (["मेरी उम्र ३० है, कल से नाक बह रही है और छींक आ रही है, धूल से, वैसा ही है। डॉक्टर ने विशेषज्ञ से मिलने को कहा है।"], "ENT"),
    (["main 31 saal ka hu, kal se sar dard aur ulti jaisa lag raha hai, pehle bhi hua hai, same hai. doctor ne specialist ko dikhane ko kaha"], "Neurology"),
])
def test_routing(lines, expected):
    results = chat(*lines)
    if len(results) > 1:
        assert any(r.get("question_source") == "symptom-groups" for r in results)
    assert all(len(r["follow_up_questions"]) == 1 and not r["specialties"] for r in results[:-1])
    assert len(set(r["reply"] for r in results)) == len(results)
    assert [s["specialty"] for s in results[-1]["specialties"]] == [expected]


@pytest.mark.parametrize("lines, urgency", [
    (["I am thirsty and urinating often"], "urgent"),
    (["बहुत प्यास लग रही है और बार बार पेशाब आ रहा है"], "urgent"),
    (["bahut pyaas lag rahi hai aur baar baar peshab aa raha hai"], "urgent"),
    (["I have a headache and blurred vision"], "emergency"),
    (["सिर में दर्द है और धुंधला दिख रहा है"], "emergency"),
    (["sar dard hai aur dhundhla dikh raha hai"], "emergency"),
    (["I have a headache", "I also have blurred vision"], "emergency"),
    (["I have thirst and fatigue since yesterday", "yes"], "urgent"),
    (["I am thirsty and urinating often and vomiting"], "emergency"),
    (["मुझे सांस लेने में दिक्कत है"], "urgent"),
])
def test_safety_before_interview(lines, urgency):
    result = chat(*lines)[-1]
    assert result["urgency"] == urgency
    assert not result["follow_up_questions"]


def test_skip_details_and_abstain():
    assert symptom_groups.predict({"head"}) is None
    assert symptom_groups.features("headache but no blurred vision") == {"head"}
    first, second = chat("I have a headache", "I also feel nauseous")
    assert "start" in first["reply"] and "before" in second["reply"]
    assert "better" in chat("Since yesterday I sneeze around dust and my nose is running")[0]["reply"]
    assert "dust" in chat("My child has a runny nose and sneezing since yesterday")[0]["reply"]


def test_roman_emergency_preserves_explicit_language():
    line = "sar dard hai aur dhundhla dikh raha hai"
    assert "Abhi 108" in chat(line)[0]["reply"]
    assert "Call 108" in assistant.chat([{"role": "user", "content": line}], "en")["reply"]
