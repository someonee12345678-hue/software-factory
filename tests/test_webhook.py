import json
import pytest
from factory.server.app import FactoryApp

@pytest.fixture
def app(config):
    return FactoryApp(config)

def h(event="e1", secret="test-secret"):
    return {"X-Factory-Signature": secret, "X-Event-Id": event}

def test_accepts_new(app):
    code, payload = app.webhook(h(), json.dumps({"text": "job"}).encode())
    assert code == 202 and payload["eta_seconds"] > 0

def test_bad_signature(app):
    assert app.webhook(h(secret="no"), b"{}")[0] == 401

def test_missing_event_id(app):
    assert app.webhook({"X-Factory-Signature": "test-secret"}, b"{}")[0] == 400

def test_malformed(app):
    assert app.webhook(h("bad-1"), b"nope")[0] == 400

def test_duplicate(app):
    app.webhook(h(), json.dumps({"text": "a"}).encode())
    assert app.webhook(h(), json.dumps({"text": "a"}).encode())[0] == 409

def test_depth(app):
    app.webhook(h("x1"), json.dumps({"text": "a"}).encode())
    assert app.queue_status()[1]["depth"] == 1
