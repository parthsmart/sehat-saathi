"""Train the cost model and save it with the code, so servers load it instead of training at start-up.

Run from backend/:  python -m scripts.bundle_cost_model
Uses a throwaway SQLite database, never the one in .env.
"""
import os
import tempfile
from pathlib import Path

_dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(_dir.name) / 'train.db').as_posix()}"

import joblib  # noqa: E402

from app.data.seed import seed  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.ml import cost_model  # noqa: E402

if __name__ == "__main__":
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
        model = cost_model.train(db)
    joblib.dump(model, cost_model.BUNDLED, compress=3)
    print(f"{cost_model.BUNDLED}: {cost_model.BUNDLED.stat().st_size / 1e6:.1f} MB, "
          f"median error {model.metrics['median_mape']:.1%}")
