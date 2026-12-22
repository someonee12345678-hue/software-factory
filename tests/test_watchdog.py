import json
import os
import time

from factory.server.watchdog import Watchdog


def test_beat_then_not_stale(tmp_path):
    wd = Watchdog(str(tmp_path))
    wd.beat("alive")
    assert wd.is_stale() is False
    assert wd.last_beat()["note"] == "alive"


def test_stale_when_no_heartbeat_or_old(tmp_path):
    wd = Watchdog(str(tmp_path))
    assert wd.is_stale() is True
    path = str(tmp_path / "watchdog_heartbeat.json")
    with open(path, "w") as fh:
        json.dump({"pid": 1, "at": time.time() - 999}, fh)
    assert wd.is_stale() is True


def test_recover_clears_only_stale_locks(tmp_path):
    locks = tmp_path / "locks"
    locks.mkdir()
    stale = locks / "a.lock"
    fresh = locks / "b.lock"
    stale.touch()
    fresh.touch()
    old = time.time() - 1000
    os.utime(str(stale), (old, old))
    wd = Watchdog(str(tmp_path))
    result = wd.recover(stale_lock_dirs=(str(locks),))
    assert result["cleared_locks"] == 1
    assert not stale.exists()
    assert fresh.exists()
