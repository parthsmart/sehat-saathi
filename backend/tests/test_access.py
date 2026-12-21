"""Admin tools need the server's passcode, and one device cannot see another device's plans or profile."""
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.db import Base, engine
from app.main import app

CODE = "correct-horse-battery"
ADMIN = [("GET", "/api/admin/stats"), ("GET", "/api/admin/llm-status"), ("GET", "/api/admin/facilities"),
         ("PATCH", "/api/admin/facilities/1"), ("PUT", "/api/admin/facilities/1/prices"), ("POST", "/api/admin/retrain")]


@pytest.fixture
def c():
    Base.metadata.create_all(engine)
    return TestClient(app)


def test_every_admin_route_is_covered():
    routes = {(m.upper(), p) for p, ops in app.openapi()["paths"].items() if p.startswith("/api/admin") for m in ops}
    assert routes == {(m, p.replace("/1", "/{hospital_id}")) for m, p in ADMIN}


@pytest.mark.parametrize("method,path", ADMIN)
@pytest.mark.parametrize("headers", [{}, {"X-Role": "admin"}, {"X-Admin-Passcode": "wrong"}, {"X-Admin-Passcode": ""}])
def test_admin_refuses_without_passcode(c, monkeypatch, method, path, headers):
    monkeypatch.setattr(settings, "admin_passcode", CODE)
    assert c.request(method, path, headers=headers, json={}).status_code == 403


@pytest.mark.parametrize("configured", ["", "short", "            "])
def test_admin_closed_when_passcode_missing_or_short(c, monkeypatch, configured):
    monkeypatch.setattr(settings, "admin_passcode", configured)
    assert c.get("/api/admin/facilities", headers={"X-Admin-Passcode": configured}).status_code == 503


def test_admin_opens_with_passcode(c, monkeypatch):
    monkeypatch.setattr(settings, "admin_passcode", CODE)
    assert c.get("/api/admin/facilities", headers={"X-Admin-Passcode": CODE}).status_code == 200


def test_devices_do_not_share_plans_or_profile(c):
    a, b = {"X-User-Id": "device-a"}, {"X-User-Id": "device-b"}
    pid = c.post("/api/plans", headers=a, json={"title": "Private plan"}).json()["id"]
    assert pid in [p["id"] for p in c.get("/api/plans", headers=a).json()]
    assert pid not in [p["id"] for p in c.get("/api/plans", headers=b).json()]
    assert c.delete(f"/api/plans/{pid}", headers=b).status_code == 404
    assert c.delete(f"/api/plans/{pid}", headers=a).status_code == 200


@pytest.mark.parametrize("path", ["/api/plans", "/api/profile", "/api/reminders", "/api/medications"])
def test_no_shared_default_user(c, path):
    assert c.get(path).status_code == 422
