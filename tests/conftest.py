"""Shared fixtures. Everything runs offline in mock mode."""
import json, os, sys
import pytest
# The folder that holds factory/, not factory/ itself: factory/queue.py would hide Python's own queue.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from factory.adapters.chatbot import MockChatbot
from factory.adapters.storage import Fingerprints, Ledger
from factory.core.gates import PolicyGate
from factory.core.pipeline import Pipeline
from factory.core.queue import JobQueue

@pytest.fixture
def workspace(tmp_path):
    return {"ledger": Ledger(str(tmp_path / "ledger.jsonl")), "fingerprints": Fingerprints(str(tmp_path / "fingerprints.json")), "tmp": str(tmp_path)}

@pytest.fixture
def config(tmp_path):
    return {"chatbot": {"adapter": "mock"}, "telephony": {"adapter": "mock", "webhook_secret": "test-secret"}, "storage": {"ledger": str(tmp_path / "ledger.jsonl"), "fingerprints": str(tmp_path / "fingerprints.json"), "queue_state": str(tmp_path / "queue_state.json")}, "watcher": {"inbox": str(tmp_path / "inbox"), "processed": str(tmp_path / "processed"), "quarantine": str(tmp_path / "quarantine"), "debounce_seconds": 0.05}, "sandbox": {"allow_host_exec": False, "max_seconds": 5, "max_memory_mb": 128}, "pipeline": {"max_retries": 3, "max_seconds": 10, "max_diff_lines": 400, "best_of_n": 1}, "gates": {"auto_approve": True, "protected_paths": ["infra/"], "high_risk_paths": ["security/", "payments/"]}}

@pytest.fixture
def pipeline(config, workspace):
    return Pipeline(config, MockChatbot(), workspace["ledger"], workspace["fingerprints"])

@pytest.fixture
def gate(config):
    return PolicyGate(config)
