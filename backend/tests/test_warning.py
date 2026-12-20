"""Warning signs on quotations: deterministic checks, no network."""
import pytest

from app.config import settings
from app.db import SessionLocal
from app.services import quote

SHADY = """City Care Hospital
Cataract surgery package: Rs 6,000
Lens: as per patient choice, extra charges
Medicines: as per actuals
Tests: billed at actuals
Complication management will be extra.
Rates subject to change.
100% advance, non-refundable. Cash only."""

FAIR = """Arogya Eye Hospital, Kanpur
Cataract surgery (phaco) package: Rs 24,000
Package includes surgeon fee, anaesthetist fee, OT charges, day-care bed, monofocal foldable lens, medicines during stay, pre-op tests and 2 follow-up visits.
Eye drops after discharge are not included (about Rs 600)."""


@pytest.fixture
def run(monkeypatch):
    monkeypatch.setattr(settings, "use_llm", False)
    db = SessionLocal()
    yield lambda text: quote.analyze(db, text)["warning"]
    db.close()


def codes(w):
    return {f["code"] for f in w["flags"]}


def test_shady_quote_raises_the_right_flags(run):
    w = run(SHADY)
    assert w["level"] == "high"
    assert {"price_low", "open_ended", "pressure", "no_cap", "may_change"} <= codes(w)
    assert all(f["en"] and f["hi"] for f in w["flags"])
    assert w["flags"][0]["severity"] == "high"  # most serious first


def test_fair_all_inclusive_quote_is_clean(run):
    assert run(FAIR) == {"level": "none", "flags": []}


def test_totals_that_do_not_add_up(run):
    w = run("Appendix surgery\nSurgeon fee Rs 20,000\nOT charges Rs 10,000\nRoom 3 days Rs 9,000\nMedicines Rs 6,000\nTotal Rs 52,000")
    math = next(f for f in w["flags"] if f["code"] == "math")
    assert "₹45,000" in math["en"] and "₹52,000" in math["en"]


def test_totals_that_add_up_are_not_flagged(run):
    w = run("Appendix surgery\nSurgeon fee Rs 20,000\nOT charges Rs 10,000\nRoom 3 days Rs 9,000\nMedicines Rs 6,000\nTotal Rs 45,000")
    assert "math" not in codes(w)


def test_missing_total(run):
    assert "no_total" in codes(run("Cataract surgery. Surgeon fee and OT included. Lens extra."))


def test_inr_grouping():
    assert quote._inr(1234567) == "₹12,34,567" and quote._inr(950) == "₹950"
