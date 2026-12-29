"""Policy gates: auto-approve vs escalate, protected paths, review record."""
from factory.core.gates import PolicyGate
PROOF = {"ok": True, "review": {"reviewer": "second-company-model", "verdict": "pass"}}

def test_policy_green_auto_approves(gate):
    assert gate.decide({"_changed_paths": ("src/app.py",)}, PROOF, "a\nb", PROOF["review"])["action"] == "auto_approve"

def test_protected_path_escalates(gate):
    assert "protected" in gate.decide({"_changed_paths": ("infra/main.tf",)}, PROOF, "x", PROOF["review"])["reason"]

def test_high_risk_path_escalates(gate):
    verdict = gate.decide({"_changed_paths": ("payments/refund.py",)}, PROOF, "x", PROOF["review"])
    assert verdict["action"] == "escalate" and "cross-company" in verdict["reason"]

def test_security_path_is_protected_even_when_only_listed_as_high_risk(gate):
    verdict = gate.decide({"_changed_paths": ("security/auth.py",)}, PROOF, "x", PROOF["review"])
    assert verdict["action"] == "escalate" and "protected" in verdict["reason"]

def test_oversized_diff_escalates(gate):
    assert "over budget" in gate.decide({"_changed_paths": ("s/",)}, PROOF, "\n" * 500, PROOF["review"])["reason"]

def test_review_record_is_always_kept(gate):
    review = {"reviewer": "x", "verdict": "pass"}
    assert gate.decide({"_changed_paths": ()}, PROOF, "x", review)["review"] == review

def test_rollback_is_armed():
    assert PolicyGate.rollback({"previous": "b41"})["rolled_back_to"] == "b41"
