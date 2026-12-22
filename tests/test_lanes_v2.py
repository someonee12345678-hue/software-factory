import json
import os
from factory.lanes.phone_bridge import PhoneBridgeLane
from factory.lanes.folder_watch_lane import FolderWatchLane
from factory.core.queue import JobQueue
from factory.adapters.storage import Ledger
from factory.core.best_of_n import BestOfN
from factory.core.self_audit import SelfAudit

def test_phone_unknown_target_refused(tmp_path):
    lane = PhoneBridgeLane(str(tmp_path / "in"), str(tmp_path / "out"), str(tmp_path / "run"))
    t = lane.submit({"id": "j1", "target": "claude", "text": "hi"})
    assert t["queued"] is False

def test_phone_qwen_pinned(tmp_path):
    lane = PhoneBridgeLane(str(tmp_path / "in"), str(tmp_path / "out"), str(tmp_path / "run"))
    lane.submit({"id": "j2", "target": "qwen", "text": "x"})
    payload = json.load(open(tmp_path / "in" / "j2.json"))
    assert payload["target"] == "qwen4"

def test_phone_busy_lock(tmp_path):
    lane = PhoneBridgeLane(str(tmp_path / "in"), str(tmp_path / "out"), str(tmp_path / "run"))
    assert lane.submit({"id": "a", "target": "qwen", "text": "1"})["queued"] is True
    assert lane.submit({"id": "b", "target": "qwen", "text": "2"})["queued"] is False

def test_phone_legal_refused(tmp_path):
    lane = PhoneBridgeLane(str(tmp_path / "in"), str(tmp_path / "out"), str(tmp_path / "run"))
    assert lane.submit({"id": "c", "target": "deepseek", "text": "legal contract"})["queued"] is False

def test_folder_lane_feeds_queue(tmp_path):
    cfg = {"watcher": {"inbox": str(tmp_path / "in"), "processed": str(tmp_path / "p"), "quarantine": str(tmp_path / "q"), "debounce_seconds": 0.01}}
    os.makedirs(tmp_path / "in", exist_ok=True)
    open(tmp_path / "in" / "j.json", "w").write(json.dumps({"id": "f1", "text": "job"}))
    q = JobQueue()
    lane = FolderWatchLane(cfg, q, Ledger(str(tmp_path / "l.jsonl")))
    assert lane.poll_once() == 1 and q.depth() == 1

def test_best_of_n_cap():
    bon = BestOfN(None, None, None)
    try:
        bon.run("x", n=5)
        assert False
    except AssertionError:
        pass

def test_self_audit_proposes(tmp_path):
    from factory.adapters.storage import Fingerprints
    fp = Fingerprints(str(tmp_path / "f.json"))
    for i in range(3):
        fp.record("k%d" % i, "SameError line1", "fix")
    p = SelfAudit(fp, Ledger(str(tmp_path / "l.jsonl"))).run()
    assert p is not None and "x3" in p["text"]
