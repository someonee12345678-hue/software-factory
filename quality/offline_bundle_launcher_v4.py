"""Software Factory offline candidate bundle. No live activation.
Use Python 3.11+ with already installed optional tools. Verify the external
bundle checksum before execution. Never run an untrusted bundle.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

MANIFEST_SHA = "012c8c21995cb39b9d6843a3944257a584aa651640873fec9da5fc91806485db"
RUNNER = """
import json,sys,unittest,pathlib
root=pathlib.Path(sys.argv[1])
sys.path.insert(0,str(root))
import factory
if pathlib.Path(factory.__file__).resolve()!=root/'factory/__init__.py':
    raise SystemExit('wrong package')
suite=unittest.defaultTestLoader.loadTestsFromNames(sys.argv[2:])
result=unittest.TextTestRunner(verbosity=1).run(suite)
print(json.dumps(dict(tests=result.testsRun,failures=len(result.failures),
                      errors=len(result.errors),skips=len(result.skipped),
                      status='PASS' if result.wasSuccessful() and not result.skipped else 'BLOCK',
                      release_authorized=False)))
sys.exit(0 if result.wasSuccessful() and not result.skipped else 1)
"""


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target",type=Path)
    p.add_argument("--stage-only",action="store_true")
    args=p.parse_args()
    try:
        with zipfile.ZipFile(Path(sys.argv[0]).resolve()) as bundle:
            names=bundle.namelist()
            if len(names)!=len(set(names)) or len(names)>128:
                raise ValueError("archive members invalid")
            raw=bundle.read("manifest.json")
            if hashlib.sha256(raw).hexdigest()!=MANIFEST_SHA:
                raise ValueError("manifest pin mismatch")
            m=json.loads(raw)
            expected={"__main__.py","offline_stage.py","manifest.json"}
            expected.update("snapshot/"+row["source"] for row in m["files"])
            if set(names)!=expected or any(i.file_size>512*1024 for i in bundle.infolist()):
                raise ValueError("archive layout invalid")
            stage_row=next(r for r in m["files"] if r["destination"]=="quality/offline_stage.py")
            if hashlib.sha256(bundle.read("offline_stage.py")).hexdigest()!=stage_row["sha256"]:
                raise ValueError("stage helper hash mismatch")
            from offline_stage import stage, parse
            parse(raw,MANIFEST_SHA)
            if args.target is None:
                parent=Path.home().resolve()/"factory-candidates"
                parent.mkdir(mode=0o700,exist_ok=True)
                target=parent/("candidate-"+MANIFEST_SHA[:12])
            else:
                target=args.target
            with tempfile.TemporaryDirectory(prefix="factory-bundle-") as tmp:
                root=Path(tmp).resolve()
                source=root/"snapshot"
                source.mkdir(mode=0o700)
                for row in m["files"]:
                    data=bundle.read("snapshot/"+row["source"])
                    if hashlib.sha256(data).hexdigest()!=row["sha256"]:
                        raise ValueError("source hash mismatch")
                    file=source/row["source"]
                    file.parent.mkdir(parents=True,exist_ok=True)
                    file.write_bytes(data)
                result=stage(source,target,raw,MANIFEST_SHA)
                print(json.dumps(result),flush=True)
                if args.stage_only:
                    return 0
                modules=["factory."+r["destination"].replace("/",".")[:-3]
                         for r in m["files"] if r["destination"].startswith("tests/test_")]
                env={"PATH":os.environ.get("PATH",os.defpath),"HOME":str(root),
                     "TMPDIR":str(root),"LC_ALL":"C","PYTHONNOUSERSITE":"1"}
                try:
                    outcome=subprocess.run([sys.executable,"-I","-B","-c",RUNNER,
                        str(target),*modules],cwd=root,env=env,timeout=180,
                        capture_output=True,text=True)
                    receipt=json.loads(outcome.stdout.strip().splitlines()[-1])
                    receipt["exit_code"]=outcome.returncode
                    receipt["manifest_sha256"]=MANIFEST_SHA
                    if outcome.returncode!=0:
                        receipt["status"]="BLOCK"
                    (target/"test-output.log").open("x",encoding="utf-8").write(outcome.stdout+outcome.stderr)
                except (subprocess.SubprocessError,ValueError,IndexError,OSError):
                    receipt={"status":"BLOCK","reason":"test run unavailable or invalid",
                             "release_authorized":False,"manifest_sha256":MANIFEST_SHA}
                with (target/"test-receipt.json").open("x",encoding="utf-8") as handle:
                    json.dump(receipt,handle,indent=2)
                print(json.dumps(receipt),flush=True)
                return 0 if receipt["status"]=="PASS" else 1
    except (OSError,ValueError,KeyError,TypeError,StopIteration,zipfile.BadZipFile):
        print('{"status":"BLOCK","reason":"archive, manifest, target or source check failed","release_authorized":false}')
        return 1


if __name__=="__main__":
    raise SystemExit(main())
