import copy
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from factory.quality.branch_guard import protection_verdict,inspect
from factory.lanes.phone_handoff_candidate import PhoneHandoffCandidate

class Branch(unittest.TestCase):
    def setUp(self):
        self.branch={"name":"main","protected":True,"commit":{"sha":"a"*40}}
        self.p={"enforce_admins":{"enabled":True},"allow_force_pushes":{"enabled":False},"allow_deletions":{"enabled":False},
                "required_status_checks":{"strict":True,"checks":[{"context":"factory-release-ci","app_id":42}]},
                "required_pull_request_reviews":{"required_approving_review_count":1,"dismiss_stale_reviews":True,"require_last_push_approval":True,"bypass_pull_request_allowances":{"users":[],"teams":[],"apps":[]}}}
    def check(self,b=None,p=None,app=42):
        return protection_verdict(self.branch if b is None else b,self.p if p is None else p,expected_app_id=app)
    def test_controls_never_release(self):
        r=self.check(); self.assertEqual(r["status"],"CONTROL EVIDENCE PRESENT"); self.assertFalse(r["release_authorized"])
    def test_missing_branch_identity_and_bypass(self):
        self.assertEqual(self.check(b={"name":"main","protected":True})["status"],"BLOCK")
        p=copy.deepcopy(self.p); del p["required_pull_request_reviews"]["bypass_pull_request_allowances"]
        self.assertEqual(self.check(p=p)["status"],"BLOCK")
    def test_unprotected(self):
        self.assertEqual(self.check(b={"name":"main","protected":False})["status"],"BLOCK")
    def test_app_pin(self):
        self.assertEqual(self.check(app=99)["status"],"BLOCK")
        self.assertEqual(self.check(app=True)["status"],"BLOCK")
    def test_no_admin_bypass(self):
        for k in ("enforce_admins","allow_force_pushes","allow_deletions"):
            p=copy.deepcopy(self.p); p[k]["enabled"]=not p[k]["enabled"]
            with self.subTest(key=k): self.assertEqual(self.check(p=p)["status"],"BLOCK")
    def test_stale_review(self):
        for k in ("dismiss_stale_reviews","require_last_push_approval"):
            p=copy.deepcopy(self.p); p["required_pull_request_reviews"][k]=False
            with self.subTest(key=k): self.assertEqual(self.check(p=p)["status"],"BLOCK")
    def test_missing_and_duplicate_check(self):
        for r in ([],self.p["required_status_checks"]["checks"]*2):
            p=copy.deepcopy(self.p); p["required_status_checks"]["checks"]=r
            self.assertEqual(self.check(p=p)["status"],"BLOCK")
    def test_unavailable_protection(self):
        def fetch(path):
            if path.endswith("protection"): raise PermissionError()
            return self.branch
        self.assertEqual(inspect("owner/repo",42,fetch)["status"],"BLOCK")
    def test_branch_change(self):
        rows=iter([self.branch,self.p,{"name":"main","protected":True,"commit":{"sha":"b"*40}}])
        self.assertEqual(inspect("owner/repo",42,lambda p:next(rows))["status"],"BLOCK")
    def test_unprotected_no_second_call(self):
        requested=[]
        def fetch(path):
            requested.append(path); return {"name":"main","protected":False}
        self.assertEqual(inspect("owner/repo",42,fetch)["status"],"BLOCK")
        self.assertEqual(len(requested),1)

class Handoff(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.lane=PhoneHandoffCandidate(self.root/"in",self.root/"run")
        self.job={"id":"j1","target":"qwen","text":"synthetic"}
    def test_duplicate_after_restart_no_rewrite(self):
        a=self.lane.submit(self.job)
        path=self.root/"in/j1.json"
        original=path.read_bytes(); path.unlink()  # simulated consumer pickup
        other=PhoneHandoffCandidate(self.root/"in",self.root/"run")
        b=other.submit(self.job)
        self.assertTrue(a["queued"]); self.assertTrue(b["already_submitted"])
        self.assertFalse(path.exists()); self.assertEqual(a["payload_sha256"],b["payload_sha256"])
    def test_identity_conflict(self):
        self.lane.submit(self.job); changed={**self.job,"text":"different"}
        self.assertFalse(self.lane.submit(changed)["queued"])
    def test_reserve_before_publish_crash(self):
        from factory.lanes import phone_handoff_candidate as mod
        original=mod.write_new
        def fault(path,raw):
            if path.name=="j1.json": raise OSError("simulated fault")
            return original(path,raw)
        with patch.object(mod,"write_new",side_effect=fault):
            with self.assertRaises(RuntimeError): self.lane.submit(self.job)
        self.assertTrue((self.root/"run/.factory-handoff-receipts/j1.reserved").exists())
        self.assertFalse(self.lane.submit(self.job)["queued"])
        self.assertFalse((self.root/"in/j1.json").exists())
    def test_crash_after_publish_before_receipt(self):
        from factory.lanes import phone_handoff_candidate as mod
        original=mod.write_new
        def fault(path,raw):
            if path.name=="j1.submitted": raise OSError("simulated fault")
            return original(path,raw)
        with patch.object(mod,"write_new",side_effect=fault):
            with self.assertRaises(RuntimeError): self.lane.submit(self.job)
        path=self.root/"in/j1.json"; self.assertTrue(path.exists()); path.unlink()
        self.assertFalse(self.lane.submit(self.job)["queued"]); self.assertFalse(path.exists())
    def test_concurrent_bot_reservation(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            results=list(pool.map(lambda i:PhoneHandoffCandidate(self.root/"in",self.root/"run").submit({**self.job,"id":"j"+str(i)}),range(8)))
        self.assertEqual(sum(r["queued"] is True for r in results),1)
    def test_deepseek_unknown_classification(self):
        self.assertFalse(self.lane.submit({**self.job,"target":"deepseek"})["queued"])
        self.assertFalse(self.lane.submit({**self.job,"target":"deepseek","classification":"nonlegal","text":"legal document"})["queued"])
    def test_no_overwrite_legacy_file(self):
        p=self.root/"in/j1.json"; p.write_text("legacy")
        self.assertFalse(self.lane.submit(self.job)["queued"])
        self.assertEqual(p.read_text(),"legacy")
    def test_missing_or_invalid_target(self):
        for target in (None,[],"unknown"):
            self.assertFalse(self.lane.submit({**self.job,"target":target})["queued"])

if __name__=="__main__":
    unittest.main()
