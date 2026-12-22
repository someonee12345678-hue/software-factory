import os
import time
from factory.adapters.watcher import FolderWatcher

def make(tmp_path, d=0.01):
    return FolderWatcher(str(tmp_path / "in"), str(tmp_path / "pr"), str(tmp_path / "q"), debounce_seconds=d)

def w(p, c):
    open(p, "w").write(c)

def test_valid_collected(tmp_path):
    wtr = make(tmp_path)
    w(tmp_path / "in" / "j.json", chr(123) + chr(34) + "id" + chr(34) + ": " + chr(34) + "j1" + chr(34) + ", " + chr(34) + "text" + chr(34) + ": " + chr(34) + "hi" + chr(34) + chr(125))
    jobs = wtr.scan()
    assert len(jobs) == 1 and jobs[0]["id"] == "j1"

def test_bad_quarantined(tmp_path):
    wtr = make(tmp_path)
    w(tmp_path / "in" / "bad.json", "not json")
    assert wtr.scan() == []
    assert os.listdir(tmp_path / "q") == ["bad.json"]

def test_dedup(tmp_path):
    wtr = make(tmp_path)
    body = chr(123) + chr(34) + "id" + chr(34) + ": " + chr(34) + "j1" + chr(34) + ", " + chr(34) + "text" + chr(34) + ": " + chr(34) + "s" + chr(34) + chr(125)
    w(tmp_path / "in" / "a.json", body)
    assert len(wtr.scan()) == 1
    w(tmp_path / "in" / "b.json", body)
    assert wtr.scan() == []
