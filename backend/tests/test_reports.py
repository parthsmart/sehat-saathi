from unittest.mock import patch

from app.services import reports

REPORT = "Hemoglobin: 9.8 g/dL\nFasting Blood Sugar: 132 mg/dL\nTSH: 2.1 mIU/L"


def test_rules_fallback_without_providers():
    with patch.object(reports.llm, "extractors", return_value=[]):
        out = reports.summarize(REPORT)
    assert out["engine"] == "rules"
    status = {f["test"]: f["status"] for f in out["findings"]}
    assert status == {"hemoglobin": "low", "fasting glucose": "high", "tsh": "normal"}


def test_llm_findings_are_grounded_and_status_checked():
    fake = {
        "summary": "Two values need attention.",
        "findings": [
            {"test": "Hemoglobin", "value": "9.8 g/dL", "status": "normal", "plain_meaning": "Carries oxygen."},
            {"test": "Vitamin D", "value": "12 ng/mL", "status": "low", "plain_meaning": "Invented."},
        ],
        "questions_for_doctor": ["Why is my haemoglobin low?"],
        "suggested_specialty": "General Medicine",
    }
    with patch.object(reports.llm, "extractors", return_value=["gemini"]), \
         patch.object(reports.llm, "call_json", return_value=fake):
        out = reports.summarize(REPORT)
    assert out["engine"] == "gemini"
    assert [f["test"] for f in out["findings"]] == ["Hemoglobin"]  # 12 is not in the report
    assert out["findings"][0]["status"] == "low"  # rules engine overrides the model's "normal"


def test_malformed_reply_falls_back_to_rules():
    with patch.object(reports.llm, "extractors", return_value=["gemini"]), \
         patch.object(reports.llm, "call_json", return_value={"oops": 1}):
        assert reports.summarize(REPORT)["engine"] == "rules"
