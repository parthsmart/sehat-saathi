from types import SimpleNamespace

from app.ml.cost_model import _facility_group


def test_osm_overlap_and_local_facilities():
    def key(db_id, osm_id=None):
        return _facility_group(SimpleNamespace(id=db_id, osm_id=osm_id))

    assert key(1, "way/20") == key(2, "way/20")
    assert key(1, "node/20") != key(1, "way/20")
    assert key(1) != key(2)
