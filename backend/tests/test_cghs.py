from app.data.cghs import RATES
from app.data.reference import CITIES, PROCEDURES


def test_cghs_references():
    assert len(RATES) == 16
    for (city, code), row in RATES.items():
        assert code in {p[0] for p in PROCEDURES}
        assert city in {c[0] for c in CITIES if c[2] == 2}
        assert row["city"] == city and 0 < row["non_nabh"] < row["nabh"]
        assert row["url"].endswith(".pdf#page=161")
