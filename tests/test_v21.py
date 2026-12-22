import hashlib
from unittest.mock import patch
from factory.adapters.drive_lane import DriveLane
from factory.lanes.verify_lane import VerifyLane

class FakePipeline:
    def run(self, job):
        return {"id": job["id"], "status": "packaged", "artifact": {"code.py": "ok"}, "proof": {"ok": True}, "rollback_plan": {"restore": "x"}}

class FakePublisher:
    def publish(self, job, result):
        return result

class FakeLane:
    def __init__(self, busy=False):
        self._busy = busy

    def submit(self, job):
        if self._busy:
            return {"id": job["id"], "queued": False, "reason": "busy"}
        return {"id": job["id"], "queued": True, "bot": "qwen4", "human_pause_seconds": 7.0}

def test_drain_submits(tmp_path, config):
    from factory.server.app import FactoryApp
    app = FactoryApp(config)
    app.pipeline = FakePipeline()
    app.publisher = FakePublisher()
    app.phone_bridge = FakeLane()
    app.queue.enqueue({"id": "ph1", "text": "x", "target": "qwen"})
    result = app.drain_once()
    assert result["status"] == "packaged"
    assert any("phone-submitted" in s for s in app.ledger.states("ph1"))


def test_drain_requeues_when_busy(tmp_path, config):
    from factory.server.app import FactoryApp
    app = FactoryApp(config)
    app.pipeline = FakePipeline()
    app.publisher = FakePublisher()
    app.phone_bridge = FakeLane(busy=True)
    app.queue.enqueue({"id": "ph2", "text": "x", "target": "deepseek"})
    app.drain_once()
    assert app.queue.depth() == 1
    assert any("phone-retry" in s for s in app.ledger.states("ph2"))


def test_drive_fallback(tmp_path, monkeypatch):
    lane = DriveLane(remote="gdrive", folder="X", fallback_url="https://example/f?id=X")
    def fake_try(self, args):
        if args[0] == "curl":
            return True, "flip-entry-title>file.md<"
        return False, ""
    monkeypatch.setattr(DriveLane, "_try", fake_try)
    names, method = lane.list()
    assert method == "public-link"
