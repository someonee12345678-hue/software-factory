import unittest
from factory.quality.formal_protocol_lab import model,run,witness_valid,SCENARIOS

class FormalLab(unittest.TestCase):
    def test_only_known_models(self):
        self.assertEqual(len(SCENARIOS),12)
        for name in SCENARIOS:
            self.assertIn("(check-sat)",model(name))
        with self.assertRaises(ValueError): model("untrusted SMT")

    def test_valid_release_and_stop_counterexample(self):
        good=["idle"]*5+["record-proof","review-proof"]
        self.assertTrue(witness_valid("reachable_release",good))
        self.assertFalse(witness_valid("safe",good))
        stop=["idle"]*4+["record-proof","review-proof","stop"]
        self.assertTrue(witness_valid("ignore_stop",stop))
        self.assertFalse(witness_valid("reachable_release",stop))

    def test_reproof_and_stale_artifact(self):
        reproof=["idle"]*4+["record-proof","review-proof","record-proof"]
        self.assertTrue(witness_valid("ignore_review_epoch",reproof))
        stale=["idle"]*4+["record-proof","review-proof","change-artifact"]
        self.assertFalse(witness_valid("ignore_artifact",stale))
        self.assertTrue(witness_valid("ignore_artifact_and_review",stale))

    def test_invalid_trace_and_missing_solver(self):
        self.assertFalse(witness_valid("status_only",["review-proof"]+["idle"]*6))
        self.assertFalse(witness_valid("status_only",["x"]*7))
        self.assertFalse(witness_valid("status_only",["idle"]))
        r=run("/nonexistent/libz3.so")
        self.assertEqual(r["status"],"NOT CHECKED")
        self.assertFalse(r["release_authorized"])

if __name__=="__main__":unittest.main()
