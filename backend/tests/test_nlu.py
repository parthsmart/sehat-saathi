"""Request understanding (treatment, city, budget) with the offline rules, on labelled EN/HI/Hinglish requests.

nlu_test.jsonl (50) was used while fixing the rules; nlu_blind_test.jsonl (15) was written afterwards. It caught
one regression (prefix words like "tonsillectomy"), which was then fixed, so treat both as development sets.
"""
import json
from pathlib import Path

import pytest

from app.services import nlu

DATA = Path(__file__).resolve().parents[1] / "app" / "ml" / "data"
FIELDS = ("procedure_code", "city", "budget_inr")


def _rows(name):
    return [json.loads(line) for line in (DATA / name).read_text(encoding="utf-8").splitlines() if line.strip()]


@pytest.mark.parametrize("name", ["nlu_test.jsonl", "nlu_blind_test.jsonl", "nlu_blind_test_2.jsonl", "nlu_blind_test_3.jsonl"])
def test_field_accuracy(name):
    rows = _rows(name)
    for field in FIELDS:
        right = sum(nlu._rules(r["text"], "en").get(field) == r[field] for r in rows)
        assert right / len(rows) >= 0.95, (name, field, right, len(rows))


def test_short_keywords_need_whole_words():
    assert nlu._rules("any discount on treatment in Patna?", "en")["procedure_code"] is None
    assert nlu._rules("disc surgery in Patna", "en")["procedure_code"] == "SX-SPINE"
    assert nlu._rules("chemotherapy in Patna", "en")["procedure_code"] == "PR-CHEMO"


def test_gaya_the_verb_is_not_a_city():
    assert nlu._rules("मैं कल अस्पताल गया था", "hi")["city"] is None
