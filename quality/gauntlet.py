"""Offline adversarial checks against real factory modules, not a release authority.

Run from parent of the factory package: python -m factory.quality.gauntlet
Deliberately returns nonzero when the current factory violates a contract.
All artifacts, state and failures are synthetic and isolated in a temp directory.
"""
import copy
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from factory.core.queue import JobQueue
from factory.core.publish import Publisher, PublishRefused
from factory.core.gates import PolicyGate
from factory.core.quality_lab import fuzz
from factory.quality.pr_gate import CHECK, evaluate
from factory.quality.ci_receipt import validate_demo
from factory.quality.candidate_preflight import candidate_manifest

SEEDS = (271828, 314159, 161803, 8675309, 424242)
def campaign():
    rows = []
    def check(name, group, fn):
        try:
            ok = fn()
            state, reason = ("PASS", "contract held") if ok is True else ("FAIL", "contract violated")
        except (ImportError, ModuleNotFoundError) as e:
            state, reason = "NOT CHECKED", type(e).__name__
        except Exception as e:
            state, reason = "FAIL", type(e).__name__
        rows.append({"id": name, "group": group, "status": state, "reason": reason})

    with tempfile.TemporaryDirectory(prefix="factory-gauntlet-") as tmp:
        root = Path(tmp)
        def queue_case(kind):
            path = root / (kind + ".json")
            q = JobQueue(state_path=str(path))
            q.enqueue({"id":"synthetic-a","text":"a"})
            if kind == "restart":
                return JobQueue(state_path=str(path)).pop()["id"] == "synthetic-a"
            if kind == "duplicate":
                q.enqueue({"id":"synthetic-a","text":"a"})
                return q.depth() == 1
            if kind == "corrupt":
                path.write_text("{broken")
                try:
                    JobQueue(state_path=str(path))
                except (ValueError, OSError):
                    return True # explicit stop, not silent empty
                return False
            if kind == "disk":
                with patch("factory.core.queue.os.replace", side_effect=OSError("synthetic disk fault")):
                    try:
                        q.enqueue({"id":"synthetic-b","text":"b"})
                    except OSError:
                        return True
                return JobQueue(state_path=str(path)).depth() == 2
            if kind == "crash-after-pop":
                q.pop() # simulate death before any job result is written
                return JobQueue(state_path=str(path)).depth() == 1
            if kind == "fifo":
                q.enqueue({"id":"synthetic-b","text":"b"})
                return [q.pop()["id"],q.pop()["id"]] == ["synthetic-a","synthetic-b"]
            raise ValueError("unknown case")
        for kind in ("restart","duplicate","corrupt","disk","crash-after-pop","fifo"):
            check("QUEUE-"+kind, "recovery", lambda k=kind:queue_case(k))

        good = {"status":"packaged","proof":{"ok":True,"scope":"mock-static"},
                "rollback_plan":{"restore":"synthetic previous"},"artifact":{"code.py":"print(1)"}}
        def publish_case(name, modify, should_refuse, job="synthetic"):
            folder = root / ("pub-"+name)
            p = Publisher(folder)
            r = copy.deepcopy(good)
            r.update(modify)
            try:
                p.publish({"id":job}, r)
            except PublishRefused:
                # Refusal must be atomic: no partial published files.
                return should_refuse and not any(x.is_file() for x in folder.rglob("*"))
            return not should_refuse and (folder/job/"code.py").is_file()
        variants = (
            ("control",{},False),
            ("red",{"proof":{"ok":False}},True),
            ("missing-proof",{"proof":{}},True),
            ("string-false",{"proof":{"ok":"false"}},True),
            ("empty-rollback",{"rollback_plan":{}},True),
            ("fake-rollback",{"rollback_plan":{"anything":True}},True),
            ("empty-file",{"artifact":{"code.py":""}},True),
            ("null-file",{"artifact":{"code.py":None}},True),
            ("empty-artifacts",{"artifact":{}},True),
            ("partial-write",{"artifact":{"code.py":"x","../escape.txt":"x"}},True),
            ("traversal",{"artifact":{"../escape.txt":"x"}},True),
        )
        for name, mod, bad in variants:
            check("PUB-"+name, "publication", lambda n=name,m=mod,b=bad:publish_case(n,m,b))
        check("PUB-bad-job", "publication", lambda:publish_case("bad-job",{},True,"../escape"))
        def preflight_case(mod, bad, job="synthetic"):
            try:
                receipt=candidate_manifest({"id":job},{**copy.deepcopy(good),**mod})
            except ValueError:
                return bad
            return not bad and receipt["release_authorized"] is False
        for name, mod, bad in variants:
            check("PREFLIGHT-"+name,"candidate-preflight",lambda m=mod,b=bad:preflight_case(m,b))
        check("PREFLIGHT-bad-job","candidate-preflight",lambda:preflight_case({},True,"../escape"))
        gate = PolicyGate({"gates":{"protected_paths":[".github/"],"high_risk_paths":["security/"]}})
        for name,path,proof,expected in (
            ("normal","core/x.py",True,"auto_approve"),
            ("protected",".github/workflows/test.yml",True,"escalate"),
            ("dot-protected","./.github/workflows/test.yml",True,"escalate"),
            ("highrisk","security/x.py",True,"escalate"),
            ("fake-green","core/x.py","false","escalate")):
            check("POL-"+name,"policy",lambda p=path,v=proof,e=expected:
                  gate.decide({"_changed_paths":[p]},{"ok":v},"x",{})["action"]==e)

        head,base,merge = "a"*40,"b"*40,"c"*40
        pr = {"head":{"sha":head},"base":{"sha":base,"ref":"main"},"merge_commit_sha":merge,
              "state":"open","draft":False,"mergeable":True,"changed_files":1,"user":{"login":"builder"}}
        row = {"name":CHECK,"head_sha":merge,"status":"completed","conclusion":"success",
               "app":{"slug":"github-actions"}}
        rev = {"user":{"login":"auditor"},"state":"APPROVED","commit_id":head}
        def verdict(checks, reviews, paths=("core/x.py",)):
            return evaluate(pr,{"check_runs":checks,"total_count":len(checks)},reviews,list(paths),
                            "owner",{"auditor","owner","builder"})
        check("PR-good","authorization",lambda:verdict([row],[rev]).startswith("PASS:"))
        for name,checks,reviews,paths in (
            ("missing",[],[rev],("core/x.py",)),
            ("duplicate",[row,row],[rev],("core/x.py",)),
            ("skipped",[{**row,"conclusion":"skipped"}],[rev],("core/x.py",)),
            ("stale",[{**row,"head_sha":head}],[rev],("core/x.py",)),
            ("self",[row],[{**rev,"user":{"login":"builder"}}],("core/x.py",)),
            ("owner-missing",[row],[rev],(".github/workflows/test.yml",)),
        ):
            check("PR-"+name,"authorization",lambda c=checks,r=reviews,p=paths:verdict(c,r,p).startswith("BLOCK:"))
        # Reuse the actual previous inspector with five fixed independent seeds.
        fuzz_results = [fuzz(seed=s) for s in SEEDS]
        for report in fuzz_results:
            check("FUZZ-"+str(report["seed"]),"receipt-fuzz",
                  lambda r=report:r["status"]=="PASS" and r["cases"]==3072)

        # CI receipts are only structural checks, not authenticated proof.
        ledger = root / "demo.jsonl"
        ledger.write_text("\n".join(json.dumps({"job":job,"state":state})
            for job,states in (("demo-a",["proof-green","packaged"]),
                ("demo-the",["attempt-failed","proof-green","packaged"]))
            for state in states))
        check("CI-demo-control","receipts",lambda:validate_demo(ledger) is None)
        def reject_bad_demo():
            ledger.write_text('{"job":"demo-a","state":"packaged"}')
            try: validate_demo(ledger)
            except ValueError: return True
            return False
        check("CI-demo-partial","receipts",reject_bad_demo)
        # Same event across fresh app instances; no network, no real queue.
        def webhook_restart():
            from factory.server.app import FactoryApp
            import threading
            def app():
                a=object.__new__(FactoryApp)
                a._config={"telephony":{"webhook_secret":"synthetic-test"}}
                a._events=set()
                a._lock=threading.Lock()
                a.queue=JobQueue(state_path=str(root/"webhook.json"))
                return a
            headers={"X-Factory-Signature":"synthetic-test","X-Event-Id":"synthetic-event"}
            first=app().webhook(headers,b'{"text":"synthetic"}')[0]
            second=app().webhook(headers,b'{"text":"synthetic"}')[0]
            return first==202 and second==409
        check("API-restart-idempotency","recovery",webhook_restart)
    counts = {k:sum(r["status"]==k for r in rows) for k in ("PASS","FAIL","NOT CHECKED")}
    return {"schema":1,"scope":"synthetic regression against current source; no deployment or merge authorization",
            "counts":counts,"fuzz_cases":sum(r["cases"] for r in fuzz_results),"seeds":list(SEEDS),
            "release_ready":False,"cases":rows}

def main():
    result=campaign()
    print(json.dumps(result,indent=2))
    return 1 if result["counts"]["FAIL"] or result["counts"]["NOT CHECKED"] else 0

if __name__=="__main__":
    sys.exit(main())
