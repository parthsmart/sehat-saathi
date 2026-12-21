"""Servers start with the shipped model instead of training, so it must always be loadable."""
from app.ml import cost_model


def test_shipped_model_loads_without_training(monkeypatch, tmp_path):
    monkeypatch.setattr(cost_model, "_model", None)
    monkeypatch.setattr(cost_model.settings, "model_dir", tmp_path)
    monkeypatch.setattr(cost_model, "train", lambda db: (_ for _ in ()).throw(AssertionError("trained at start-up")))
    m = cost_model.get_model(None)
    assert m.version == cost_model.VERSION
    assert m.metrics["median_mape"] < 0.15
