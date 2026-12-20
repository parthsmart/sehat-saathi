"""Official Jan Aushadhi MRPs are wired to the right medicines and labelled as such."""
import re

from app.data.medicines import BY_ID, CATALOGUE, JAN_AUSHADHI
from app.services import medicines


def test_every_price_row_is_a_known_medicine_with_matching_strength():
    for mid, (code, product, pack, mrp) in JAN_AUSHADHI.items():
        m = BY_ID[mid]
        assert code > 0 and pack > 0 and mrp > 0
        num = re.match(r"[\d.]+", m["strength"]).group(0)
        assert num in product.replace(" ", ""), (mid, product)


def test_generic_is_cheaper_than_brand_and_source_is_labelled():
    for m in CATALOGUE:
        assert m["generic_price_per_10"] < m["brand_price_per_10"], m["id"]
        out = medicines.public(m)
        if m["id"] in JAN_AUSHADHI:
            assert out["generic_source"] == "jan_aushadhi" and "Jan Aushadhi MRP" in out["price_basis"]
        else:
            assert out["generic_source"] == "indicative" and "synthetic" in out["price_basis"]


def test_per_10_conversion():
    assert BY_ID["azithromycin-500"]["generic_price_per_10"] == round(39.38 / 3 * 10, 2)



def test_catalogue_strengths_and_class():
    assert len(CATALOGUE) == len(BY_ID) == 185
    assert len(JAN_AUSHADHI) == 181
    assert all(m["cls"] for m in CATALOGUE)
    for mid, (_, _, pack, mrp) in JAN_AUSHADHI.items():
        assert BY_ID[mid]["generic_price_per_10"] == round(mrp / pack * 10, 2)
    assert medicines.match("Atorvastatin 20mg")[0]["id"] == "atorvastatin-20"
    assert medicines.match("Atorvastatin 999 mg")[0] is None
    assert medicines.match("paracetamol 650 mg")[0]["id"] == "paracetamol-650"
    assert medicines.match("amoxicillin 250 mg")[0]["id"] == "amoxicillin-250"
    assert len({row[0] for row in JAN_AUSHADHI.values()}) == len(JAN_AUSHADHI)
