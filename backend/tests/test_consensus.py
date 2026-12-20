"""Cross-checking logic, tested with stub providers (no network, no keys)."""
import pytest

from app.config import settings
from app.services import assistant, llm, nlu, quote

TEXT = "My father needs cataract surgery. We live in Lucknow and our total budget is Rs 30,000."


@pytest.fixture
def stubs(monkeypatch):
    """Configure two extractors plus a judge, and let each test script what they return."""
    replies: dict[str, object] = {}
    monkeypatch.setattr(settings, "use_llm", True)
    monkeypatch.setattr(settings, "gemini_api_key", "x")
    monkeypatch.setattr(settings, "groq_api_key", "x")
    monkeypatch.setattr(settings, "openrouter_api_key", "x")
    monkeypatch.setattr(settings, "llm_extractors", "gemini,groq")
    monkeypatch.setattr(settings, "llm_judge", "openrouter")
    llm._cache.clear()

    def fake(provider, system, user, schema=None, max_tokens=0):
        r = replies.get(provider)
        if isinstance(r, Exception):
            raise r
        return r(system, user) if callable(r) else r
    monkeypatch.setattr(llm, "call_json", fake)
    return replies


def nlu_out(code="SX-CAT", city="Lucknow", budget=30000):
    return {"procedure_code": code, "city": city, "budget_inr": budget, "language": "en",
            "intent": "compare_treatment_costs", "patient": "father", "preferences": []}


def test_agreement(stubs):
    stubs["gemini"] = nlu_out()
    stubs["groq"] = nlu_out()
    r = nlu.parse(TEXT)
    assert (r["procedure_code"], r["city"], r["budget_inr"]) == ("SX-CAT", "Lucknow", 30000)
    assert set(r["agreement"]["city"]) == {"gemini", "groq", "rules"}


def test_rules_outvote_a_wrong_model(stubs):
    stubs["gemini"] = nlu_out(city="Kanpur")  # wrong
    stubs["groq"] = nlu_out()
    r = nlu.parse(TEXT)
    assert r["city"] == "Lucknow"
    assert set(r["agreement"]["city"]) == {"groq", "rules"}


def test_ungrounded_budget_is_dropped(stubs):
    stubs["gemini"] = nlu_out(budget=50000)  # 50,000 is not in the text
    stubs["groq"] = nlu_out(budget=50000)
    assert nlu.parse(TEXT)["budget_inr"] == 30000  # only the grounded rules value survives


def test_split_goes_to_judge(stubs):
    text = "papa ka operation karwana hai, budget 30 hazar"  # rules find no procedure
    stubs["gemini"] = nlu_out(code="SX-CAT", city=None)
    stubs["groq"] = nlu_out(code="SX-HERN", city=None)
    stubs["openrouter"] = lambda s, u: {"choice": u.split("Options:")[1].count("\n") - 1}  # picks the last: null
    r = nlu.parse(text)
    assert r["procedure_code"] is None
    assert r["agreement"]["procedure_code"] == ["judge:openrouter"]


def test_invalid_json_and_timeout_abstain(stubs):
    stubs["gemini"] = None  # invalid JSON
    stubs["groq"] = TimeoutError("slow")
    r = nlu.parse(TEXT)
    assert r["engine"] == "rules" and r["city"] == "Lucknow"


def test_quote_conflict_becomes_unclear_and_fake_evidence_is_ignored(stubs):
    text = quote.SAMPLE_QUOTE
    lens = "Foldable lens (IOL): as per patient choice, charged separately."
    base = lambda st, ev: {"procedure_code": "SX-CAT", "quoted_total": 18000,
                           "heads": [{"key": "implants", "status": st, "evidence": ev},
                                     {"key": "medicines", "status": "included", "evidence": "medicines are free"}]}
    stubs["gemini"] = base("excluded", lens)
    stubs["groq"] = base("included", lens)
    statuses, quoted, code, engine, agreement = quote._consensus(text)
    assert statuses["implants"][0] == "excluded"  # gemini + rules beat groq
    assert statuses["medicines"][0] == "excluded"  # "medicines are free" is not in the quote, so both LLM votes drop
    assert quoted == 18000 and code == "SX-CAT"


def test_reviewer_raises_urgency_and_corrects(stubs):
    draft = {"reply": "This is a migraine, take paracetamol 500mg.", "language": "en", "urgency": "routine",
             "specialties": [{"specialty": "Neurology", "reason": "headache"}], "suggested_tests": [], "follow_up_questions": []}
    stubs["gemini"] = draft
    stubs["groq"] = {"safe": False, "problems": ["diagnosis", "dose"], "urgency": "soon",
                     "revised_reply": "A neurologist can help find the cause of these headaches."}
    r = assistant.chat([{"role": "user", "content": "I have had headaches for two weeks"}])
    assert r["urgency"] == "soon" and "paracetamol" not in r["reply"]
    assert r["engine"] == "gemini, corrected by groq"


def test_scrub():
    s = llm.scrub("Patient: Ramesh Kumar\nCall 9876543210 or a@b.com. Package Rs 18,000")
    assert "Ramesh" not in s and "9876543210" not in s and "a@b.com" not in s and "18,000" in s
