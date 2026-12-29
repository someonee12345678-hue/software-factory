"""Atomic immutable local artifact packaging. Never confers production release approval."""
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path
from ..quality.candidate_preflight import candidate_manifest
from .durable_queue import sync_dir

class PublishRefused(Exception):
    pass

class AtomicPublisher:
    RULE = "no bot may publish unless the rules pass"
    def __init__(self, artifact_root):
        self._root=Path(artifact_root).resolve()
        self._root.mkdir(parents=True,exist_ok=True)

    def _same(self,out,receipt):
        if out.is_symlink() or not out.is_dir(): return False
        try:
            names=set(p.name for p in out.iterdir())
            if names!=set(receipt["files"])|{".factory-manifest.json"}: return False
            marker=out/".factory-manifest.json"
            if marker.is_symlink() or json.loads(marker.read_text())!=receipt: return False
            for name, expected in receipt["files"].items():
                p=out/name
                if p.is_symlink() or not p.is_file() or p.stat().st_size!=expected["bytes"]: return False
                if hashlib.sha256(p.read_bytes()).hexdigest()!=expected["sha256"]: return False
            return True
        except (OSError,ValueError):
            return False

    def publish(self,job,result):
        try:
            receipt=candidate_manifest(job,result)
            if result.get("id",job["id"])!=job["id"]: raise ValueError("candidate job mismatch")
        except (ValueError,TypeError,UnicodeError) as e:
            raise PublishRefused(str(e)) from e
        out=self._root/job["id"]
        if os.path.lexists(out):
            if not self._same(out,receipt):
                raise PublishRefused("existing artifact differs or is unverified; never overwrite")
        else:
            stage=Path(tempfile.mkdtemp(prefix=".stage-",dir=self._root))
            try:
                for name,content in result["artifact"].items():
                    with open(stage/name,"xb") as f:
                        f.write(content.encode("utf-8")); f.flush(); os.fsync(f.fileno())
                with open(stage/".factory-manifest.json","x",encoding="utf-8") as f:
                    json.dump(receipt,f,sort_keys=True); f.flush(); os.fsync(f.fileno())
                sync_dir(stage)
                # Atomic visibility; competing nonempty destination refuses rename.
                try:
                    os.rename(stage,out)
                except OSError:
                    if not self._same(out,receipt): raise
                sync_dir(self._root)
            finally:
                if stage.exists(): shutil.rmtree(stage)
        result["published"]={"files":[str(out/name) for name in receipt["files"]],
                             "rule":self.RULE,"manifest_sha256":receipt["manifest_sha256"],
                             "scope":"local-candidate-only","release_authorized":False}
        return result
