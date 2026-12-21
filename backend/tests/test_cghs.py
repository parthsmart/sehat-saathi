from app.data.cghs import RATES
from app.data.reference import CITIES, PROCEDURES


def test_cghs_references():
    assert len(RATES) == len(CITIES) * 9
    assert RATES["Agartala", "DX-TMT"]["nabh"] == 1008
    assert RATES["Kurnool", "DX-TMT"]["nabh"] == 896
    for (city, code), row in RATES.items():
        assert code in {p[0] for p in PROCEDURES}
        assert city in {c[0] for c in CITIES}
        assert row["city"] == city and 0 < row["non_nabh"] < row["nabh"]
        assert ".pdf#page=" in row["url"]



def test_estimate_and_external_checks():
    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as client:
        result = client.post("/api/estimate", json={"city": "Lucknow", "procedure_code": "DX-ECG"}).json()
        assert result["cghs"]["code"] == "CI001"
        metrics = result["data_source"]["model_metrics"]
        assert metrics["mape"] > 0
        assert metrics["pmjay_check"]["cghs"]["private"]["pairs"] == 36
        assert client.post("/api/estimate", json={"city": "Gaya", "procedure_code": "DX-ECG"}).json()["cghs"]["nabh"] == 140
