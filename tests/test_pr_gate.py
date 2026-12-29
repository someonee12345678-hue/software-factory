import unittest
from factory.quality.pr_gate import CHECK, evaluate

class PRGateTests(unittest.TestCase):
    def setUp(self):
        self.head, self.merge = "a"*40, "c"*40
        self.pr = {"head":{"sha": self.head}, "base":{"sha":"b"*40,"ref":"main"},
                   "merge_commit_sha": self.merge, "state":"open", "draft":False,
                   "mergeable":True,"changed_files":1,"user":{"login":"builder"}}
        self.row = {"name":CHECK,"head_sha":self.merge,"status":"completed",
                    "conclusion":"success","app":{"slug":"github-actions"}}
        self.review = {"user":{"login":"auditor"},"state":"APPROVED","commit_id":self.head}
    def verdict(self, rows=None, reviews=None, paths=None, total=None):
        rows = [self.row] if rows is None else rows
        return evaluate(self.pr, {"check_runs":rows,"total_count":len(rows) if total is None else total},
                        [self.review] if reviews is None else reviews,
                        ["core/thing.py"] if paths is None else paths,
                        "owner", {"owner","auditor","builder"})
    def test_positive(self):
        self.assertTrue(self.verdict().startswith("PASS:"))
    def test_no_ci(self):
        self.assertTrue(self.verdict(rows=[]).startswith("BLOCK:"))
    def test_duplicate_and_partial(self):
        self.assertTrue(self.verdict(rows=[self.row,self.row]).startswith("BLOCK:"))
        self.assertTrue(self.verdict(total=2).startswith("BLOCK:"))
    def test_stale_fake_skipped_failed(self):
        for diff in ({"head_sha":self.head},{"app":{"slug":"other"}},
                     {"conclusion":"skipped"},{"conclusion":"neutral"},
                     {"conclusion":"failure"},{"status":"in_progress"}):
            with self.subTest(diff=diff):
                self.assertTrue(self.verdict(rows=[{**self.row,**diff}]).startswith("BLOCK:"))
    def test_review_missing_stale_self_dismissed(self):
        for reviews in ([], [{**self.review,"commit_id":"d"*40}],
                        [{**self.review,"user":{"login":"builder"}}],
                        [self.review,{**self.review,"state":"DISMISSED"}],
                        [self.review,{**self.review,"state":"CHANGES_REQUESTED"}],
                        [{**self.review,"user":{"login":"stranger"}}]):
            self.assertTrue(self.verdict(reviews=reviews).startswith("BLOCK:"))
    def test_protected(self):
        self.assertTrue(self.verdict(paths=[".github/workflows/ci.yml"]).startswith("BLOCK:"))
        self.assertTrue(self.verdict(paths=["quality/pr_gate.py"],reviews=[
            self.review,{**self.review,"user":{"login":"owner"}}]).startswith("PASS:"))
    def test_draft_and_incomplete_paths(self):
        self.assertTrue(self.verdict(paths=[]).startswith("BLOCK:"))
        self.pr["draft"] = True
        self.assertTrue(self.verdict().startswith("BLOCK:"))
