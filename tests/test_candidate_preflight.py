import unittest
from factory.quality.candidate_preflight import candidate_manifest

class CandidatePreflight(unittest.TestCase):
    def setUp(self):
        self.job={"id":"synthetic"}
        self.good={"status":"packaged","proof":{"ok":True,"scope":"mock-static"},
                   "rollback_plan":{"restore":"synthetic previous"},"artifact":{"code.py":"print(1)"}}
    def test_valid_manifest(self):
        a=candidate_manifest(self.job,self.good)
        self.assertFalse(a["release_authorized"])
        self.assertEqual(a,candidate_manifest(self.job,self.good))
        b=candidate_manifest(self.job,{**self.good,"artifact":{"code.py":"print(2)"}})
        self.assertNotEqual(a["manifest_sha256"],b["manifest_sha256"])
    def test_bad_candidates(self):
        for diff in ({"proof":{"ok":"false"}},{"proof":{}},{"proof":True},{"proof":{"ok":False}},
                     {"rollback_plan":{"anything":True}},{"rollback_plan":{"restore":" "}},
                     {"artifact":{}},{"artifact":{"code.py":""}},{"artifact":{"code.py":None}},
                     {"artifact":{"code.py":"x","../escape.txt":"x"}},
                     {"artifact":{"../escape.txt":"x"}},{"artifact":{"code.py":"x","CODE.py":"y"}},
                     {"artifact":{"c:\\escape":"x"}},{"status":"failed"}):
            with self.subTest(diff=diff), self.assertRaises(ValueError):
                candidate_manifest(self.job,{**self.good,**diff})
    def test_bad_ids(self):
        for job in ({"id":"../escape"},{"id":"/absolute"},{"id":"a\\b"},{"id":None}):
            with self.assertRaises(ValueError):
                candidate_manifest(job,self.good)
