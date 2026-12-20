"""Scan endpoint tests. No network: the PDF path is local, and AI providers are switched off."""
import base64
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

PDF = base64.b64encode((Path(__file__).parent / "sample_report.pdf").read_bytes()).decode()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(settings, "use_llm", False)  # never call real providers from tests
    with TestClient(app) as c:
        yield c


def test_text_pdf_is_read_locally_and_scrubbed(client):
    r = client.post("/api/scan", json={"data": PDF, "mime": "application/pdf"})
    assert r.status_code == 200
    d = r.json()
    assert d["engine"] == "pdf-text"
    assert "Haemoglobin" in d["text"] and "10.2" in d["text"]
    assert "9123456780" not in d["text"] and "Sunita" not in d["text"]


def test_photo_without_ai_says_unavailable(client):
    jpg = base64.b64encode(b"\xff\xd8\xff\xe0fake").decode()
    r = client.post("/api/scan", json={"data": jpg, "mime": "image/jpeg"})
    assert r.status_code == 503 and r.json()["detail"] == "scan_unavailable"


@pytest.mark.parametrize("data,mime,code", [
    (base64.b64encode(b"not a pdf").decode(), "application/pdf", "bad_file"),
    ("!!!not-base64!!!", "image/png", "bad_file"),
])
def test_bad_files_rejected(client, data, mime, code):
    r = client.post("/api/scan", json={"data": data, "mime": mime})
    assert r.status_code == 422 and r.json()["detail"] == code


def test_unsupported_type_rejected_by_schema(client):
    r = client.post("/api/scan", json={"data": PDF, "mime": "image/heic"})
    assert r.status_code == 422
