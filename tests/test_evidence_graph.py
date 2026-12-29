import copy
import hashlib
import random
import unittest
from factory.quality.evidence_graph import checkpoint,compare


def node(n,k,deps=(),scope="case-test",payload=None):
    return dict(scope=scope,id=n,kind=k,
                payload_sha256=hashlib.sha256((payload or n).encode()).hexdigest(),
                depends_on=list(deps))


def fixture():
    return [node("law","SOURCE"),node("law-old","SOURCE"),node("p","PASSAGE",["law"]),
            node("p-old","PASSAGE",["law-old"]),node("c","CLAIM",["p"]),
            node("c-old","CLAIM",["p-old"]),node("report","WORK",["c"]),
            node("unrelated","WORK",["c-old"])]


class EvidenceGraphTests(unittest.TestCase):
    def setUp(self):
        self.old=fixture()
        self.pin=checkpoint("case-test",self.old)

    def check(self,new,old=None,pin=None):
        result=compare("case-test",self.old if old is None else old,
                       self.pin if pin is None else pin,new)
        self.assertFalse(result["release_authorized"])
        self.assertEqual(result["meaning"],"NOT CHECKED")
        return result

    def test_exact_same(self):
        r=self.check(copy.deepcopy(self.old))
        self.assertEqual(r["status"],"CHECKPOINT MATCH ONLY")
        self.assertEqual(r["new_root"],self.pin)
        self.assertEqual(r["stale_previous_ids"],[])

    def test_change_propagates_not_lookalike(self):
        new=copy.deepcopy(self.old)
        new[0]=node("law","SOURCE",payload="amended")
        r=self.check(new)
        self.assertEqual(r["stale_previous_ids"],["c","law","p","report"])
        self.assertEqual(r["rebuild_order"],["law","p","c","report"])

    def test_removed_descendants_stale(self):
        new=[v for v in self.old if v["id"] not in {"law","p","c","report"}]
        r=self.check(new)
        self.assertEqual(r["stale_previous_ids"],["c","law","p","report"])
        self.assertEqual(r["rebuild_order"],[])

    def test_addition_not_approved(self):
        r=self.check(self.old+[node("new-report","WORK",["c"])])
        self.assertEqual(r["new_ids"],["new-report"])
        self.assertEqual(r["rebuild_order"],["new-report"])

    def test_wrong_scope(self):
        new=copy.deepcopy(self.old)
        new[0]["scope"]="other"
        self.assertEqual(self.check(new)["status"],"BLOCK")

    def test_missing_dependency(self):
        self.assertEqual(self.check(self.old[1:])["status"],"BLOCK")

    def test_duplicate_id(self):
        self.assertEqual(self.check(self.old+[self.old[0]])["status"],"BLOCK")

    def test_old_history_rewrite(self):
        old=copy.deepcopy(self.old)
        old[0]["payload_sha256"]="f"*64
        self.assertEqual(self.check(self.old,old=old)["status"],"BLOCK")

    def test_bad_checkpoint(self):
        self.assertEqual(self.check(self.old,pin="a"*64)["status"],"BLOCK")

    def test_cycle(self):
        new=copy.deepcopy(self.old)
        new[4]["depends_on"]=["c-old"]
        new[5]["depends_on"]=["c"]
        self.assertEqual(self.check(new)["status"],"BLOCK")

    def test_reverse_authority_edge(self):
        new=copy.deepcopy(self.old)
        new[2]["depends_on"]=["report"]
        self.assertEqual(self.check(new)["status"],"BLOCK")

    def test_non_source_unbound(self):
        new=copy.deepcopy(self.old)
        new[4]["depends_on"]=[]
        self.assertEqual(self.check(new)["status"],"BLOCK")

    def test_independent_order_permutations(self):
        # Deterministic metamorphic test: order changes only, not the facts.
        old=self.old+[node("combined","WORK",["c","c-old"])]
        root=checkpoint("case-test",old)
        rng=random.Random(1407)
        for _ in range(100):
            new=copy.deepcopy(old)
            rng.shuffle(new)
            for n in new: rng.shuffle(n["depends_on"])
            r=self.check(new,old=old,pin=root)
            self.assertEqual(r["new_root"],root)
            self.assertEqual(r["stale_previous_ids"],[])

    def test_bounded_nodes(self):
        new=[node("src-"+str(i),"SOURCE") for i in range(1025)]
        self.assertEqual(self.check(new)["status"],"BLOCK")
