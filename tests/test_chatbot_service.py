"""The shared chatbot service: one layer under phone bridge and HTTP API."""
from factory.adapters.chatbot import MockChatbot, chatbot_from_config

def test_mock_service_is_deterministic():
    service = MockChatbot()
    assert service.complete("build a quote checker") == service.complete("build a quote checker")
    assert "PLAN:" in service.complete("x")

def test_mock_service_fails_first_attempt_on_flaky():
    service = MockChatbot()
    assert "raise" in service.complete("fix the flaky parser")
    assert "raise" not in service.complete("fix the flaky parser fingerprint")

def test_factory_selects_mock_by_default(config):
    assert isinstance(chatbot_from_config(config), MockChatbot)
