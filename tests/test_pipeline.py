"""Pipeline: success, failure, retry, self-repair, budget."""
import json

def test_success_reaches_packaged_artifact(pipeline):
    result = pipeline.run({"id": "ok1", "text": "build a quote checker"})
    assert result["status"] == "packaged"
    assert "code.py" in result["artifact"]

class AlwaysFails:
    def complete(self, prompt):
        return "```python\ndef solved():\n    raise RuntimeError(\"boom\")\n```\n"

def test_failure_terminates_cleanly_at_retry_cap(pipeline):
    pipeline._chatbot = AlwaysFails()
    result = pipeline.run({"id": "bad1", "text": "impossible"})
    assert result["status"] == "failed"
    assert result["reason"] == "retry cap"
    assert result["clean"] is True

def test_self_repair_fingerprint_updated_then_consulted(pipeline):
    result = pipeline.run({"id": "fix1", "text": "fix the flaky parser"})
    assert result["status"] == "packaged"
    stored = json.load(open(pipeline._fingerprints._path))
    assert len(stored) == 1
    states = pipeline._ledger.states("fix1")
    assert any("attempt-failed" in s for s in states)
    assert any(s.startswith("proof-green") for s in states)

def test_unverified_change_never_reaches_artifact(pipeline):
    pipeline._chatbot = AlwaysFails()
    result = pipeline.run({"id": "nv1", "text": "unverified"})
    assert result["status"] == "failed"
    assert "artifact" not in result

def test_budget_termination_is_clean(pipeline):
    import time
    pipeline._max_seconds = 0
    started = time.time()
    result = pipeline.run({"id": "slow1", "text": "any"})
    assert result["status"] == "failed"
    assert result["reason"] == "time budget"
    assert result["clean"] is True
    assert time.time() - started < 2.0
