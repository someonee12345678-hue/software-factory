import copy
import unittest
from factory.quality.document_read_receipts import assess, sha, exact_quote


class DocumentReceipts(unittest.TestCase):
    def setUp(self):
        self.original = b"synthetic original only"
        self.renders = [b"synthetic render 1", b"synthetic render 2"]
        self.truth = ["Case A-123: do not pay 42.01.", "Case A-128: pay 42.10 unless exempt.\n"]
        self.a = self.make("reader-a", "run-a", self.truth)
        self.b = self.make("reader-b", "run-b", self.truth)

    def make(self, engine, run, texts):
        return {"version":1,"run":run,"engine":engine,"engine_version":"1.0",
                "original_sha256":sha(self.original),
                "pages":[{"number":i,"page_sha256":sha(render),"text":text,
                          "text_sha256":sha(text.encode()),"status":"EXTRACTED"}
                         for i,(render,text) in enumerate(zip(self.renders,texts),1)]}

    def check(self, a=None, b=None, reference=None, renders=None, original=None):
        result=assess(self.original if original is None else original,
                      self.renders if renders is None else renders,
                      self.a if a is None else a, self.b if b is None else b,reference)
        self.assertFalse(result["release_authorized"])
        self.assertEqual(result["meaning"],"NOT CHECKED")
        return result

    def test_consensus_is_not_certification(self):
        self.assertEqual(self.check()["status"],"AGREEMENT ONLY")
        self.assertEqual(self.check(reference=self.truth)["status"],"MATCHES SUPPLIED REFERENCE")

    def test_two_readers_same_wrong_output(self):
        wrong=["Case A-123: do pay 42.01.",self.truth[1]]
        a,b=self.make("a","a",wrong),self.make("b","b",wrong)
        self.assertEqual(self.check(a=a,b=b)["status"],"AGREEMENT ONLY")
        self.assertEqual(self.check(a=a,b=b,reference=self.truth)["held_pages"],[1])

    def test_critical_mutations(self):
        for altered in ("Case A-128: do not pay 42.01.","Case A-123: do pay 42.01.",
                        "Case A-123: do not pay 42.0l.","Case A-123: do not pay 42.10.",
                        "Case A-123: do not pay 42.01. "):
            with self.subTest(altered=altered):
                b=self.make("b","b",[altered,self.truth[1]])
                self.assertEqual(self.check(b=b)["held_pages"],[1])

    def test_missing_reordered_duplicate_pages(self):
        for pages in (self.b["pages"][:1], self.b["pages"][::-1],
                      [self.b["pages"][0]]*2, self.b["pages"]+[self.b["pages"][1]]):
            self.assertEqual(self.check(b={**self.b,"pages":pages})["status"],"BLOCK")

    def test_wrong_source_or_render(self):
        self.assertEqual(self.check(original=b"similar original")["status"],"BLOCK")
        self.assertEqual(self.check(renders=self.renders[::-1])["status"],"BLOCK")

    def test_same_engine_or_run(self):
        for key in ("run","engine"):
            self.assertEqual(self.check(b={**self.b,key:self.a[key]})["status"],"BLOCK")

    def test_empty_truncated_failed_and_tampered_receipts(self):
        b=self.make("b","b",["",self.truth[1]])
        self.assertEqual(self.check(b=b)["status"],"BLOCK")
        for key,value in (("status","TRUNCATED"),("text","tampered"),
                          ("number",True),("text_sha256","bad")):
            b=copy.deepcopy(self.b);b["pages"][0][key]=value
            self.assertEqual(self.check(b=b)["status"],"BLOCK")

    def test_malformed_and_reference_length(self):
        for bad in ([], {}, {**self.b,"pages":None}, {**self.b,"version":True}):
            self.assertEqual(self.check(b=bad)["status"],"BLOCK")
        self.assertEqual(self.check(reference=self.truth[:1])["status"],"BLOCK")
        self.assertEqual(self.check(renders=[b"x"]*1001)["status"],"BLOCK")

    def test_exact_quotation_not_fuzzy(self):
        text="A é\nnot 42.01."
        self.assertTrue(exact_quote(text,2,3,"é"))
        self.assertFalse(exact_quote(text,2,3,"e\u0301"))
        self.assertFalse(exact_quote(text,4,7,"now"))
        self.assertFalse(exact_quote(text,4,7,"not "))
        self.assertFalse(exact_quote(text,True,3," é"))


if __name__=="__main__": unittest.main()
