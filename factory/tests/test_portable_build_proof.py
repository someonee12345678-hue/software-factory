"""Synthetic, real Git objects and artifact bytes; no live repo or service."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from factory.quality import portable_build_proof as proof


class BuildProof(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-b", "main")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "user.name", "Fixture")
        (self.repo / "example.txt").write_text("base\n")
        self.git("add", ".")
        self.git("commit", "-m", "base")
        base = self.git("rev-parse", "HEAD")
        self.git("checkout", "-b", "candidate")
        (self.repo / "example.txt").write_text("candidate\n")
        self.git("commit", "-am", "candidate")
        sha = self.git("rev-parse", "HEAD")
        tree = self.git("rev-parse", "HEAD^{tree}")
        self.policy = {"version":1, "project":"fixture", "ref":"refs/heads/main",
                       "base":base,"candidate":sha,"tree":tree,"recipe_sha256":"a"*64,
                       "checks":["unit","integration","negative","security"],
                       "runners":{"runner-a":"local","runner-b":"woodpecker"}}
        self.a, self.b = self.root/"a.tar", self.root/"b.tar"
        # Two independent invocations of the same deterministic packaging recipe,
        # NOT evidence of two real remote workers.
        for path in (self.a,self.b):
            self.git("archive","--format=tar","--output="+str(path),sha)
        self.now = 10000
        self.ra, self.rb = self.receipt("runner-a","local","a"), self.receipt("runner-b","woodpecker","b")

    def git(self,*args):
        return subprocess.run(["git","-C",str(self.repo),*args],check=True,
                              capture_output=True,text=True).stdout.strip()

    def receipt(self,runner,adapter,run):
        data=self.a.read_bytes()
        return {"version":1,"policy_sha256":proof.policy_digest(self.policy),
                "runner":runner,"adapter":adapter,"run":run,"started":self.now-20,
                "finished":self.now-10,"exit_code":0,"checks":{k:"PASS" for k in self.policy["checks"]},
                "artifact_sha256":hashlib.sha256(data).hexdigest(),"artifact_bytes":len(data)}

    def assess(self,policy=None,ra=None,rb=None,a=None,b=None):
        return proof.assess(self.repo,self.policy if policy is None else policy,
                            self.ra if ra is None else ra,self.rb if rb is None else rb,
                            self.a if a is None else a,self.b if b is None else b,now=self.now)

    def block(self,**kwargs):
        result=self.assess(**kwargs)
        self.assertEqual(result["status"],"BLOCK",result)
        self.assertIs(result["release_authorized"],False)

    def test_exact_tree_and_reproducible_artifact(self):
        result=self.assess()
        self.assertEqual(result["status"],"EVIDENCE MATCH")
        self.assertIs(result["release_authorized"],False)
        self.assertEqual(result["identity_authentication"],"NOT CHECKED")

    def test_missing_skipped_failed_checks_and_false_exit(self):
        for mutation in ("missing","SKIP","FAIL","UNKNOWN","extra","boolean"):
            r=copy.deepcopy(self.rb)
            if mutation=="missing": del r["checks"]["negative"]
            elif mutation=="extra": r["checks"]["unexpected"]="PASS"
            elif mutation=="boolean": r["exit_code"]=False
            else: r["checks"]["negative"]=mutation
            with self.subTest(mutation=mutation): self.block(rb=r)

    def test_policy_and_runner_binding(self):
        for key,value in (("policy_sha256","1"*64),("runner","unknown"),("adapter","local"),
                          ("run","a"),("version",True)):
            r={**self.rb,key:value}
            with self.subTest(key=key): self.block(rb=r)
        self.block(rb=self.ra)
        p=copy.deepcopy(self.policy);p["checks"].remove("security")
        self.block(policy=p)
        p=copy.deepcopy(self.policy);p["runners"]["runner-b"]="local"
        self.block(policy=p)

    def test_expired_future_and_reversed_timing(self):
        for key,value in (("started",self.now-3601),("finished",self.now+1),
                          ("started",self.now-1),("finished",True)):
            with self.subTest(key=key): self.block(rb={**self.rb,key:value})

    def test_byte_mutation_and_nonreproducibility(self):
        self.b.write_bytes(b"other artifact")
        self.block()
        # Even a receipt that exactly describes altered bytes must not match
        # the other independent copy.
        self.block(rb={**self.rb,"artifact_sha256":hashlib.sha256(b"other artifact").hexdigest(),
                       "artifact_bytes":14})

    def test_same_inode_symlink_and_empty(self):
        self.block(b=self.a)
        alias=self.root/"alias";alias.hardlink_to(self.a)
        self.block(b=alias)
        link=self.root/"link";link.symlink_to(self.b)
        self.block(b=link)
        self.b.write_bytes(b"");self.block()

    def test_stale_base(self):
        self.git("branch","-f","main",self.policy["candidate"])
        self.block()

    def test_wrong_tree_and_wrong_first_parent_even_with_matching_receipts(self):
        for tree_case in (True,False):
            p=copy.deepcopy(self.policy)
            if tree_case: p["tree"]="1"*40
            else:
                self.git("commit","--allow-empty","-m","child of candidate")
                p["candidate"]=self.git("rev-parse","HEAD")
                p["tree"]=self.git("rev-parse","HEAD^{tree}")
            digest=proof.policy_digest(p)
            self.block(policy=p,ra={**self.ra,"policy_sha256":digest},
                       rb={**self.rb,"policy_sha256":digest})

    def test_malformed_json(self):
        path=self.root/"receipt.json"
        for raw in ('{"runner":"a","runner":"b"}','{"value":NaN}',"["*1000," "*(proof.MAX_JSON+1)):
            path.write_text(raw)
            with self.subTest(size=len(raw)), self.assertRaises((ValueError,RecursionError)):
                proof.load_json(path)
        path.write_text(json.dumps(self.rb))
        self.assertEqual(proof.load_json(path),self.rb)

    def test_malformed_inputs_fail_closed(self):
        for policy in ([], {}, {**self.policy,"ref":[]}, {**self.policy,"checks":[[]]}):
            self.block(policy=policy)
        self.block(ra=[])
        self.block(rb={**self.rb,"checks":None})


if __name__ == "__main__":
    unittest.main()
