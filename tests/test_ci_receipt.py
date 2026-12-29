import json
import tempfile
import unittest
from pathlib import Path
from factory.quality.ci_receipt import MANDATORY, validate_tests, validate_demo

class ReceiptTests(unittest.TestCase):
    def test_missing_skipped_inconsistent(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"report.xml"
            cases = "".join(f'<testcase classname="regression" name="{n}"/>' for n in sorted(MANDATORY))
            suite = f'<testsuite tests="{len(MANDATORY)}" errors="0" failures="0" skipped="0">{cases}</testsuite>'
            p.write_text(suite)
            self.assertEqual(validate_tests(p), len(MANDATORY))
            for bad in ("<testsuites/>", suite.replace('skipped="0"', 'skipped="1"'), suite.replace('tests="6"', 'tests="99"'), suite.replace("test_no_ci", "other")):
                p.write_text(bad)
                with self.assertRaises(ValueError):
                    validate_tests(p)
    def test_demo_incomplete(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"ledger.jsonl"
            rows = [{"job":j,"state":s} for j, events in (
                ("demo-a", ["proof-green","packaged"]),
                ("demo-the",["attempt-failed","proof-green","packaged"])) for s in events]
            p.write_text("\n".join(map(json.dumps, rows)))
            validate_demo(p)
            p.write_text("\n".join(map(json.dumps, rows[:-1])))
            with self.assertRaises(ValueError):
                validate_demo(p)
