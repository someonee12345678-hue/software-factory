"""Synthetic offline regression tests; no real documents, provider or device."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from factory.core.queue import JobQueue
from factory.lanes.folder_watch_lane import FolderWatchLane
from factory.quality.context_recovery import ContextArchive
from factory.quality.context_benchmark import evaluate,exact_lookup,flawed_recency,flawed_edges
from factory.quality.release_diagnostics import inspect_release

class Intake(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.cfg={"watcher":{"inbox":str(self.root/"in"),"processed":str(self.root/"p"),"quarantine":str(self.root/"q"),"debounce_seconds":0}}
        self.q=JobQueue(state_path=str(self.root/"state.json"))
        self.ledger=Mock()
        self.lane=FolderWatchLane(self.cfg,self.q,self.ledger)
    def put(self,name="job.json",value=None):
        p=self.root/"in"/name
        p.write_text(json.dumps(value or {"id":"j","text":"synthetic"}))
        return p
    def test_normal(self):
        p=self.put()
        self.assertEqual(self.lane.poll_once(),1)
        self.assertFalse(p.exists())
        self.assertEqual(self.q.depth(),1)
        self.assertEqual(len(list((self.root/"p").rglob("job.json"))),1)
    def test_enqueue_failure_restart(self):
        self.put()
        with patch.object(self.q,"enqueue",side_effect=OSError("disk failure")):
            with self.assertRaises(OSError): self.lane.poll_once()
        self.assertEqual(self.q.depth(),0)
        self.assertEqual(len(list((self.root/"in/.factory-intake").rglob("job.json"))),1)
        new=FolderWatchLane(self.cfg,JobQueue(state_path=str(self.root/"state.json")),self.ledger)
        self.assertEqual(new.poll_once(),1)
        self.assertEqual(self.q.depth(),1)
    def test_archive_failure_restart_no_duplicate(self):
        self.put()
        with patch.object(self.lane,"_move_stage",side_effect=OSError("archive failure")):
            with self.assertRaises(OSError): self.lane.poll_once()
        self.assertEqual(self.q.depth(),1)
        self.assertEqual(self.lane.poll_once(),0)
        self.assertEqual(self.q.depth(),1)
        self.assertEqual(len(list((self.root/"q").rglob("job.json"))),1)
    def test_same_name_no_overwrite(self):
        self.put(); self.lane.poll_once()
        self.put(value={"id":"k","text":"different"}); self.lane.poll_once()
        self.assertEqual(len(list((self.root/"p").rglob("job.json"))),2)
    def test_same_id_conflict_retained(self):
        self.put(); self.lane.poll_once()
        self.put(value={"id":"j","text":"different"}); self.lane.poll_once()
        self.assertEqual(self.q.depth(),1)
        self.assertEqual(len(list((self.root/"q").rglob("job.json"))),1)
    def test_nonjson_no_egress(self):
        (self.root/"in"/"synthetic.pdf").write_bytes(b"fake")
        self.assertEqual(self.lane.poll_once(),0)
        self.assertEqual(self.q.depth(),0)
        self.assertEqual(len(list((self.root/"q").rglob("synthetic.pdf"))),1)
    def test_malformed(self):
        (self.root/"in"/"bad.json").write_text('{"id":"j","text":false}')
        self.assertEqual(self.lane.poll_once(),0)
        self.assertEqual(len(list((self.root/"q").rglob("bad.json"))),1)
    def test_symlink_not_followed(self):
        outside=self.root/"private"; outside.write_text("synthetic")
        (self.root/"in"/"link.json").symlink_to(outside)
        self.assertEqual(self.lane.poll_once(),0)
        self.assertEqual(outside.read_text(),"synthetic")

class Recovery(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.arc=ContextArchive(self.tmp.name)
        self.entries=[{"id":i,"sha256":self.arc.put(body),"kind":kind,"active":active,"pinned":pin} for i,body,kind,active,pin in [
            ("rule",b"Never use retired law","instruction",True,True),
            ("old",b"retired","document",False,False),
            ("current",b"current","document",True,False),
            ("chat",b"discussion","conversation",True,False)]]
        self.head=self.arc.freeze(project="matter-test",revision=0,parent=None,entries=self.entries)
    def restore(self,**kw):
        return self.arc.restore(self.head,**{"project":"matter-test","selected":["current"],"budget_bytes":100,**kw})
    def test_resume_lazy(self):
        new=ContextArchive(self.tmp.name)
        data,receipt=new.restore(self.head,project="matter-test",selected=["current"],budget_bytes=100)
        self.assertEqual([i for i,_ in data],["rule","current"])
        self.assertEqual(receipt["provider_cache"],"NOT CHECKED")
    def test_wrong_project_old_version_and_budget(self):
        for args in ({"project":"other"},{"selected":["old"]},{"budget_bytes":3},{"selected":["current","current"]}):
            with self.subTest(args=args),self.assertRaises(ValueError): self.restore(**args)
    def test_corruption(self):
        (Path(self.tmp.name)/self.entries[2]["sha256"]).write_bytes(b"changed")
        with self.assertRaises(ValueError): self.restore()
    def test_no_silent_pin_drop(self):
        changed=copy.deepcopy(self.entries[1:])
        with self.assertRaises(ValueError): self.arc.freeze(project="matter-test",revision=1,parent=self.head,entries=changed)
    def test_new_revision_preserves_pin(self):
        head=self.arc.freeze(project="matter-test",revision=1,parent=self.head,entries=self.entries)
        self.assertNotEqual(head,self.head)
        self.assertEqual(self.arc.manifest(head)["parent"],self.head)
    def test_missing_blob(self):
        (Path(self.tmp.name)/self.entries[2]["sha256"]).unlink()
        with self.assertRaises(ValueError): self.restore()
    def test_pointer_traversal(self):
        with self.assertRaises(ValueError): self.arc.read("../bad")
    def test_position_and_false_control(self):
        good=evaluate(exact_lookup); bad=evaluate(flawed_recency)
        self.assertEqual(good["total"],81)
        self.assertEqual(good["pass"],81)
        self.assertEqual(good["worst_group"],1)
        self.assertEqual(bad["pass"],0)
        self.assertEqual(evaluate(flawed_edges)["pass"],54)
        self.assertEqual(evaluate(flawed_edges)["worst_group"],0)

class Release(unittest.TestCase):
    def test_detect_merge_with_failed_ci(self):
        p={"head_sha":"a"*40,"merged":True,"user":{"login":"builder"}}
        self.assertEqual(inspect_release(p,[{"status":"completed","conclusion":"failure"}],[])["status"],"INCIDENT")
    def test_missing_and_self_approval(self):
        p={"head_sha":"a"*40,"merged":False,"user":{"login":"builder"}}
        self.assertEqual(inspect_release(p,[],[{"user":{"login":"BUILDER"},"state":"APPROVED","commit_id":"a"*40}])["status"],"HOLD")
    def test_green_never_authorizes_release(self):
        p={"head_sha":"a"*40,"merged":True,"user":{"login":"builder"}}
        r=inspect_release(p,[{"status":"completed","conclusion":"success"}],[{"user":{"login":"auditor"},"state":"APPROVED","commit_id":"a"*40}])
        self.assertEqual(r["status"],"EVIDENCE PRESENT")
        self.assertFalse(r["release_authorized"])

if __name__=="__main__":
    unittest.main()
