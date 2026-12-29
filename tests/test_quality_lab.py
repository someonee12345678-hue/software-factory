import unittest
from unittest.mock import patch
from factory.core.quality_lab import fuzz, pr_evidence, native_smoke

class QualityLab(unittest.TestCase):
    def test_reproducible(self):
        result = fuzz()
        self.assertEqual(result, fuzz())
        self.assertEqual((result["status"], result["cases"]), ("PASS", 3072))
    def test_catches_false_green(self):
        r = fuzz(inspect=lambda head, names, rows, total: {
            "checks": {names[0]: "PASS"}, "merge_authorized": True})
        self.assertEqual(r["status"], "FAIL")
        self.assertTrue(r["sha256"])
    def test_bad_input(self):
        for h in ("x", None):
            with self.assertRaises(ValueError):
                pr_evidence(h, ["build"], [], 0)
        with self.assertRaises(ValueError):
            pr_evidence("a"*40, [], [], 0)
    def test_missing_compiler_not_green(self):
        with patch("factory.core.quality_lab.shutil.which", return_value=None):
            self.assertEqual(native_smoke()["status"], "NOT CHECKED")
