import copy
import unittest
from factory.quality.installation_health import compare

A = "a"*64
B = "b"*64
C = "c"*64
D = "d"*64


class InstallationHealthTests(unittest.TestCase):
    def setUp(self):
        self.before = {"platform":"android-aarch64","shared":{"python":"3.14.6"},
                       "programs":{"hermes":{"runtime_sha256":A,"packages_sha256":B,"probe_sha256":C,"health":"PASS"},
                                   "folderwatch":{"runtime_sha256":B,"packages_sha256":C,"probe_sha256":D,"health":"PASS"}}}
        self.expected = {"runtime_sha256":C,"packages_sha256":D,"probe_sha256":A}
        self.after = copy.deepcopy(self.before)
        self.after["programs"]["factory-new"] = dict(self.expected, health="PASS")

    def check(self, protected=None, target="factory-new"):
        result = compare(self.before,self.after,["hermes","folderwatch"] if protected is None else protected,target,self.expected)
        self.assertFalse(result["release_authorized"])
        self.assertFalse(result["execution_authorized"])
        return result["status"]

    def test_unchanged_existing(self): self.assertEqual(self.check(),"CHECKS_MATCH")
    def test_wrong_platform(self):
        self.after["platform"]="linux-x86_64"
        self.assertEqual(self.check(),"BLOCK")
    def test_shared_upgrade(self):
        self.after["shared"]["python"]="3.14.11"
        self.assertEqual(self.check(),"BLOCK")
    def test_shared_add(self):
        self.after["shared"]["uv"]="0.14.0"
        self.assertEqual(self.check(),"BLOCK")
    def test_health_failure(self):
        self.after["programs"]["hermes"]["health"]="FAIL"
        self.assertEqual(self.check(),"BLOCK")
    def test_baseline_unknown(self):
        self.before["programs"]["hermes"]["health"]="NOT_CHECKED"
        self.assertEqual(self.check(),"BLOCK")
    def test_after_unknown(self):
        self.after["programs"]["folderwatch"]["health"]="NOT_CHECKED"
        self.assertEqual(self.check(),"BLOCK")
    def test_changed_dependency(self):
        self.after["programs"]["hermes"]["packages_sha256"]=D
        self.assertEqual(self.check(),"BLOCK")
    def test_changed_probe(self):
        self.after["programs"]["folderwatch"]["probe_sha256"]=A
        self.assertEqual(self.check(),"BLOCK")
    def test_omitted_protected(self): self.assertEqual(self.check(["hermes"]),"BLOCK")
    def test_omitted_after(self):
        del self.after["programs"]["hermes"]
        self.assertEqual(self.check(),"BLOCK")
    def test_target_wrong_artifact(self):
        self.after["programs"]["factory-new"]["packages_sha256"]=A
        self.assertEqual(self.check(),"BLOCK")
    def test_target_replace_existing(self): self.assertEqual(self.check(target="hermes"),"BLOCK")
    def test_unknown_program_added(self):
        self.after["programs"]["unknown"]=copy.deepcopy(self.after["programs"]["hermes"])
        self.assertEqual(self.check(),"BLOCK")
    def test_bad_hash(self):
        self.after["programs"]["hermes"]["runtime_sha256"]="not-a-hash"
        self.assertEqual(self.check(),"BLOCK")
    def test_no_fake_health_value(self):
        self.after["programs"]["factory-new"]["health"]="OK"
        self.assertEqual(self.check(),"BLOCK")
    def test_bad_receipt_type(self):
        self.after = []
        self.assertEqual(self.check(),"BLOCK")
