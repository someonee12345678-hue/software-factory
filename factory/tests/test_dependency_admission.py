import hashlib
import unittest
from factory.quality.dependency_admission import assess

class DependencyTests(unittest.TestCase):
    def setUp(self):
        self.key=("pypi","example","1.0")
        self.blob=b"synthetic package bytes"
        self.record={"ecosystem":"pypi","name":"example","version":"1.0",
                     "sha256":hashlib.sha256(self.blob).hexdigest(),"bytes":len(self.blob),
                     "license":"MIT","source":"https://files.pythonhosted.org/packages/test.whl",
                     "advisory":"PASS","review":"synthetic-review"}
        self.trust={self.key:dict(self.record)}
        self.artifacts={self.key:self.blob}
    def run_check(self, records=None, artifacts=None, trust=None, budget=1024):
        return assess([self.record] if records is None else records,self.artifacts if artifacts is None else artifacts,
                      self.trust if trust is None else trust,{"MIT","Apache-2.0"},budget)
    def test_matching_not_authorized(self):
        r=self.run_check()
        self.assertEqual(r["status"],"EVIDENCE MATCH"); self.assertFalse(r["release_authorized"])
        self.assertEqual(r["dependency_closure"],"NOT CHECKED")
    def test_tampered_bytes(self):
        self.assertEqual(self.run_check(artifacts={self.key:b"x"*len(self.blob)})["status"],"BLOCK")
    def test_unreviewed_version_or_metadata(self):
        for changes in [{"version":"2.0"},{"review":"fake"},{"license":"Apache-2.0"},{"source":"https://files.pythonhosted.org/other.whl"}]:
            self.assertEqual(self.run_check([self.record|changes])["status"],"BLOCK")
    def test_advisory_license_reject_even_reviewed(self):
        for changes in [{"advisory":"UNKNOWN"},{"advisory":"FAIL"},{"license":"UNKNOWN"}]:
            record=self.record|changes
            self.assertEqual(self.run_check([record],trust={self.key:record})["status"],"BLOCK")
    def test_unexpected_origin(self):
        for url in ["https://files.pythonhosted.org.evil/x","https://files.pythonhosted.org/../x","https://files.pythonhosted.org/x?token=abc","http://files.pythonhosted.org/x"]:
            record=self.record|{"source":url}
            self.assertEqual(self.run_check([record],trust={self.key:record})["status"],"BLOCK")
    def test_incomplete_duplicate_extra(self):
        for records, artifacts, trust in [([],self.artifacts,self.trust),([self.record]*2,self.artifacts,self.trust),([self.record],{},self.trust),([self.record],self.artifacts,{})]:
            self.assertEqual(self.run_check(records,artifacts,trust)["status"],"BLOCK")
    def test_size_and_range(self):
        self.assertEqual(self.run_check(budget=1)["status"],"BLOCK")
        self.assertEqual(self.run_check([self.record|{"version":">=1.0"}])["status"],"BLOCK")
    def test_empty_explicit(self):
        self.assertEqual(self.run_check([],{}, {},0)["status"],"EVIDENCE MATCH")
