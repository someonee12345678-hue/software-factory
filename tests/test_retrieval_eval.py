import copy
import random
import unittest
from factory.quality.retrieval_eval import compare,gold_digest,bound


def e(name="doc-17",version="a",passage="b"):
    return {"source_id":name,"original_sha256":version*64,"passage_sha256":passage*64}


class RetrievalEvalTests(unittest.TestCase):
    def setUp(self):
        self.gold=[
            dict(id="one",scope="practice",group="similar",evidence=[e()]),
            dict(id="two",scope="practice",group="no-source",evidence=[]),
            dict(id="three",scope="practice",group="similar",evidence=[e(),e("doc-18")])]
        self.answers=[dict(id=x["id"],scope=x["scope"],status="ANSWERED" if x["evidence"] else "ABSTAIN",
                           evidence=copy.deepcopy(x["evidence"])) for x in self.gold]
        self.pin=gold_digest(self.gold)

    def check(self,candidate=None,baseline=None,gold=None,pin=None):
        r=compare(self.gold if gold is None else gold,self.pin if pin is None else pin,
                  self.answers if baseline is None else baseline,self.answers if candidate is None else candidate)
        self.assertFalse(r["certified"])
        self.assertFalse(r["release_authorized"])
        return r

    def test_perfect_only_measured(self):
        self.assertEqual(self.check()["candidate"]["passes"],3)

    def test_close_identity_wrong(self):
        a=copy.deepcopy(self.answers)
        a[0]["evidence"]=[e("doc-17-old")]
        r=self.check(candidate=a)
        self.assertEqual(r["candidate"]["outcomes"]["WRONG_OR_EXTRA_EVIDENCE"],1)
        self.assertEqual(r["regressions"],["one"])

    def test_wrong_version(self):
        a=copy.deepcopy(self.answers)
        a[0]["evidence"]=[e(version="c")]
        self.assertEqual(self.check(candidate=a)["candidate"]["passes"],2)

    def test_false_answer_and_worst_group(self):
        a=copy.deepcopy(self.answers)
        a[1].update(status="ANSWERED",evidence=[e()])
        r=self.check(candidate=a)
        self.assertEqual(r["candidate"]["outcomes"]["FALSE_ANSWER"],1)
        self.assertEqual(r["worst_candidate_group_rate"],0)

    def test_false_abstain(self):
        a=copy.deepcopy(self.answers)
        a[0].update(status="ABSTAIN",evidence=[])
        self.assertEqual(self.check(candidate=a)["candidate"]["outcomes"]["FALSE_ABSTAIN"],1)

    def test_incomplete_evidence(self):
        a=copy.deepcopy(self.answers)
        a[2]["evidence"]=[e()]
        self.assertEqual(self.check(candidate=a)["candidate"]["outcomes"]["INCOMPLETE_EVIDENCE"],1)

    def test_missing_not_ignored(self):
        r=self.check(candidate=self.answers[:-1])
        self.assertEqual(r["candidate"]["outcomes"]["MISSING"],1)
        self.assertEqual(r["candidate"]["trials"],3)

    def test_cross_scope(self):
        a=copy.deepcopy(self.answers)
        a[0]["scope"]="other"
        self.assertEqual(self.check(candidate=a)["candidate"]["outcomes"]["WRONG_SCOPE"],1)

    def test_duplicate_or_extra_case(self):
        self.assertEqual(self.check(candidate=self.answers+[self.answers[0]])["status"],"BLOCK")
        self.assertEqual(self.check(candidate=self.answers+[{**self.answers[0],"id":"unknown"}])["status"],"BLOCK")

    def test_duplicate_evidence(self):
        a=copy.deepcopy(self.answers)
        a[0]["evidence"]=[e(),e()]
        self.assertEqual(self.check(candidate=a)["status"],"BLOCK")

    def test_gold_rewrite_blocks(self):
        g=copy.deepcopy(self.gold)
        g[0]["evidence"]=[e("old")]
        self.assertEqual(self.check(gold=g)["status"],"BLOCK")

    def test_paired_repair(self):
        prior=copy.deepcopy(self.answers)
        prior[0]["evidence"]=[e("old")]
        self.assertEqual(self.check(baseline=prior)["repairs"],["one"])

    def test_permutations(self):
        rng=random.Random(17)
        for _ in range(30):
            g=copy.deepcopy(self.gold)
            a=copy.deepcopy(self.answers)
            rng.shuffle(g);rng.shuffle(a)
            for x in g+a:rng.shuffle(x["evidence"])
            self.assertEqual(self.check(candidate=a,gold=g)["candidate"]["passes"],3)

    def test_zero_failure_planning(self):
        self.assertEqual(bound(.999,.95),2995)
        self.assertEqual(bound(.99,.95),299)
        self.assertLess(self.check()["candidate"]["zero_failure_lower_95"],.5)
