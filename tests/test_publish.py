import pytest
from factory.core.publish import PublishRefused, Publisher

def good():
    return {"status": "packaged", "artifact": {"c.py": "ok"}, "proof": {"ok": True}, "rollback_plan": {"restore": "x"}}

def test_publish_ok(tmp_path):
    r = Publisher(str(tmp_path / "a")).publish({"id": "j1"}, good())
    assert "published" in r

def test_refuse_not_packaged(tmp_path):
    with pytest.raises(PublishRefused):
        Publisher(str(tmp_path / "a")).publish({"id": "j2"}, {"status": "failed"})

def test_refuse_proof_red(tmp_path):
    g = good(); g["proof"]["ok"] = False
    with pytest.raises(PublishRefused):
        Publisher(str(tmp_path / "a")).publish({"id": "j3"}, g)

def test_refuse_no_rollback(tmp_path):
    g = good(); del g["rollback_plan"]
    with pytest.raises(PublishRefused):
        Publisher(str(tmp_path / "a")).publish({"id": "j4"}, g)

def test_refuse_unsafe_id(tmp_path):
    with pytest.raises(PublishRefused):
        Publisher(str(tmp_path / "a")).publish({"id": "../e"}, good())
