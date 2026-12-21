from app.ml import triage_data, triage_model


def test_triage_holdout():
    texts = {triage_model.normalize(r["text"]) for r in triage_data.test_rows("triage_blind_test_2.jsonl")}
    assert len(texts) == 54
    assert texts.isdisjoint(triage_model.normalize(r["text"]) for r in triage_data.training_rows())
    model = triage_model.get_model()
    assert model.metrics["test_blind_multilingual"]["top1_accuracy"] >= 77 / 90



def test_v4_new_phrases_are_disjoint():
    added = {triage_model.normalize(r["text"]) for r in triage_data.training_rows() if r["source"] == "extra_v4"}
    assert len(added) == 117
    for name in ("triage_test", "triage_blind_test", "triage_blind_test_2", "triage_blind_test_3"):
        assert added.isdisjoint(triage_model.normalize(r["text"]) for r in triage_data.test_rows(name + ".jsonl"))
    newest = triage_data.test_rows("triage_blind_test_3.jsonl")
    assert len(newest) == 42
    assert {triage_model.normalize(r["text"]) for r in newest}.isdisjoint(
        triage_model.normalize(r["text"]) for r in triage_data.training_rows())
