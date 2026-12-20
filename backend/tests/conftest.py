"""Tests never touch the database in .env (it may be the hosted one): they run on a throwaway SQLite copy."""
import os
import shutil
import tempfile
from pathlib import Path

_src = Path(__file__).resolve().parents[1] / "healthnav.db"
_tmp = Path(tempfile.mkdtemp(prefix="healthnav-test-")) / "test.db"
if _src.exists():
    shutil.copyfile(_src, _tmp)
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.as_posix()}"
