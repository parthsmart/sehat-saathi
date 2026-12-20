from app.ml import triage_data, triage_model


def test_triage_holdout():
    texts = {triage_model.normalize(r["text"]) for r in triage_data.test_rows("triage_blind_test_2.jsonl")}
    assert len(texts) == 54
    assert texts.isdisjoint(triage_model.normalize(r["text"]) for r in triage_data.training_rows())
    model = triage_model.get_model()
    assert model.metrics["test_blind_multilingual"]["top1_accuracy"] >= 77 / 90
