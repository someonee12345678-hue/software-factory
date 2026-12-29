"""Executable standard-library regression; no real provider, phone, or server credentials."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock,patch
from factory.core.queue import JobQueue
from factory.core.publish import Publisher,PublishRefused
from factory.server.app import FactoryApp
from factory.quality.acceptance import digest,verify_acceptance,verify_trace,ZERO

def good():
    return {"id":"j","status":"packaged","artifact":{"code.py":"print(1)"},"proof":{"ok":True},"rollback_plan":{"restore":"previous"}}

class Recovery(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.path=str(self.root/"queue.json")
        self.q=JobQueue(state_path=self.path)
    def test_claim_restart(self):
        self.q.enqueue({"id":"j","text":"x"})
        self.q.claim()
        q=JobQueue(state_path=self.path)
        self.assertEqual(q.recovery()["unacknowledged"],["j"])
        self.assertIsNone(q.claim())
        self.assertTrue(q.enqueue({"id":"j","text":"x"})["duplicate"])
        q.ack("j","reconciled")
        self.assertEqual(q.depth(),0)
        self.assertTrue(JobQueue(state_path=self.path).enqueue({"id":"j","text":"x"})["duplicate"])
    def test_durable_retry(self):
        self.q.enqueue({"id":"j","text":"x"})
        self.q.claim()
        self.q.retry("j",good())
        q=JobQueue(state_path=self.path)
        self.assertEqual(q.claim()["_factory_result"],good())
    def test_two_instances_one_worker(self):
        self.q.enqueue({"id":"j","text":"x"})
        self.q.enqueue({"id":"k","text":"x"})
        other=JobQueue(state_path=self.path)
        self.assertEqual(self.q.claim()["id"],"j")
        self.assertIsNone(other.claim())
        self.q.ack("j","done")
        self.assertEqual(other.claim()["id"],"k")
    def test_disk_failure_not_accepted(self):
        self.q.enqueue({"id":"j","text":"x"})
        with patch("factory.core.durable_queue.os.replace",side_effect=OSError("fault")):
            with self.assertRaises(OSError): self.q.enqueue({"id":"k","text":"x"})
        self.assertEqual(JobQueue(state_path=self.path).depth(),1)
    def test_atomic_rename_failure(self):
        p=Publisher(self.root/"pub")
        with patch("factory.core.atomic_publish.os.rename",side_effect=OSError("fault")):
            with self.assertRaises(OSError): p.publish({"id":"j"},good())
        self.assertEqual(list((self.root/"pub").iterdir()),[])
    def test_same_candidate_idempotent_and_tamper_refused(self):
        p=Publisher(self.root/"pub")
        r=p.publish({"id":"j"},good())
        self.assertFalse(r["published"]["release_authorized"])
        p.publish({"id":"j"},good())
        (self.root/"pub/j/code.py").write_text("bad")
        with self.assertRaises(PublishRefused): p.publish({"id":"j"},good())
        self.assertEqual((self.root/"pub/j/code.py").read_text(),"bad")
    def test_wrong_candidate_identity(self):
        with self.assertRaises(PublishRefused): Publisher(self.root/"pub").publish({"id":"k"},good())
    def app(self):
        a=object.__new__(FactoryApp)
        a.queue=self.q
        a.watchdog=Mock()
        a.ledger=Mock()
        a.pipeline=Mock()
        a.pipeline.run.return_value=good()
        a.publisher=Mock()
        a.phone_bridge=Mock()
        a.self_audit=Mock()
        a.self_audit.run.return_value=None
        return a
    def test_no_phone_after_refusal(self):
        a=self.app()
        self.q.enqueue({"id":"j","text":"x","target":"qwen"})
        a.publisher.publish.side_effect=PublishRefused("test")
        self.assertEqual(a.drain_once()["status"],"publish-refused")
        a.phone_bridge.submit.assert_not_called()
    def test_crash_holds_claim(self):
        a=self.app()
        self.q.enqueue({"id":"j","text":"x","target":"qwen"})
        a.phone_bridge.submit.side_effect=OSError("unknown external outcome")
        with self.assertRaises(OSError): a.drain_once()
        self.assertEqual(JobQueue(state_path=self.path).recovery()["unacknowledged"],["j"])
        self.assertIsNone(a.drain_once())
        self.assertEqual(a.phone_bridge.submit.call_count,1)
    def test_retry_does_not_rebuild(self):
        a=self.app()
        self.q.enqueue({"id":"j","text":"x","target":"qwen"})
        a.phone_bridge.submit.side_effect=[{"queued":False,"reason":"busy"},{"queued":True,"bot":"qwen4"}]
        a.drain_once(); a.drain_once()
        self.assertEqual(a.pipeline.run.call_count,1)
        self.assertEqual(self.q.depth(),0)
    def test_empty_secret_not_authorized(self):
        a=self.app(); a._config={}
        self.assertEqual(a.webhook({"X-Event-Id":"j"},b'{"text":"x"}')[0],401)
    def test_invalid_payloads(self):
        a=self.app(); a._config={"telephony":{"webhook_secret":"s"}}
        h={"X-Factory-Signature":"s","X-Event-Id":"j"}
        for raw in (b'{"text":null}',b'{"text":true}',b'{"text":[]}',b'{"text":" "}',b'x'*65537,b'[]'):
            with self.subTest(raw=raw[:30]): self.assertEqual(a.webhook(h,raw)[0],400)
        self.assertEqual(self.q.depth(),0)

class Acceptance(unittest.TestCase):
    def setUp(self):
        self.c=[{"id":"positive","expected_exit":0,"description":"baseline"},{"id":"negative","expected_exit":1,"description":"reject corrupt fixture"}]
        self.k=dict(trusted_criteria_sha=digest(self.c),head="a"*40,artifact_sha="b"*64,builder="build",verifier="audit")
        self.r=[{"id":x["id"],"exit":x["expected_exit"],"head":self.k["head"],"artifact_sha":self.k["artifact_sha"],"criteria_sha":self.k["trusted_criteria_sha"],"verifier":"audit","evidence_sha":"c"*64} for x in self.c]
    def check(self,rows=None,criteria=None,**kw):
        return verify_acceptance(self.c if criteria is None else criteria,self.r if rows is None else rows,**{**self.k,**kw})
    def test_control(self):
        r=self.check()
        self.assertEqual(r["status"],"PASS")
        self.assertFalse(r["release_authorized"])
        self.assertFalse(r["identity_authenticated"])
    def test_reject_receipt_mutations(self):
        for key,value in (("head","d"*40),("artifact_sha","d"*64),("criteria_sha","d"*64),("verifier","build"),("exit",False),("exit",1),("evidence_sha","fake"),("id",[]),("id","negative")):
            rows=copy.deepcopy(self.r); rows[0][key]=value
            with self.subTest(key=key,value=value): self.assertEqual(self.check(rows)["status"],"FAIL")
    def test_reject_missing_duplicate_self_and_rewritten_criteria(self):
        for r in (self.r[:1],self.r+[self.r[0]],[self.r[0]]*2):
            self.assertEqual(self.check(r)["status"],"FAIL")
        self.assertEqual(self.check(verifier="BUILD")["status"],"FAIL")
        changed=copy.deepcopy(self.c); changed[1]["expected_exit"]=0
        self.assertEqual(self.check(criteria=changed)["status"],"FAIL")
    def test_trace(self):
        events=[]
        prev=ZERO
        for n in range(1,4):
            e={"seq":n,"tool":"search","input_sha":"a"*64,"output_sha":"b"*64,"revision":"c"*64,"status":"PASS","previous":prev}
            e["hash"]=digest(e); prev=e["hash"]; events.append(e)
        self.assertTrue(verify_trace(events,trusted_tail=prev,expected_count=3))
        for bad in (events[:-1],events[::-1],events+[events[-1]]):
            self.assertFalse(verify_trace(bad,trusted_tail=prev,expected_count=3))
        changed=copy.deepcopy(events); changed[1]["output_sha"]="d"*64
        self.assertFalse(verify_trace(changed,trusted_tail=prev,expected_count=3))
        self.assertFalse(verify_trace(events,trusted_tail=ZERO,expected_count=3))

if __name__=="__main__":
    unittest.main()
