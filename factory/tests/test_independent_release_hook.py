"""Actual synthetic Git transactions. No live repository/credentials."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

HOOK = Path(__file__).resolve().parents[1] / "quality/independent_release_hook.py"


class GitGate(unittest.TestCase):
    def test_protected_transactions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bare, work = root / "bare", root / "work"
            def run(*args, ok=True, cwd=root):
                p = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
                self.assertEqual(p.returncode == 0, ok, p.stdout + p.stderr)
                return p.stdout.strip()
            run("git", "init", "--bare", str(bare))
            run("git", "init", "-b", "main", str(work))
            def git(*args, ok=True):
                return run("git", *args, ok=ok, cwd=work)
            git("config", "user.email", "fixture@example.invalid")
            git("config", "user.name", "Synthetic fixture")
            git("commit", "--allow-empty", "-m", "initial")
            first = git("rev-parse", "HEAD")
            git("remote", "add", "origin", str(bare))
            git("push", "origin", "main")
            git("push", "origin", "main:release")
            ticket = root / "authority.json"
            hook = bare / "hooks/pre-receive"
            import shlex
            hook.write_text("#!/bin/sh\nexec " + " ".join(map(shlex.quote, (sys.executable, str(HOOK), str(ticket)))) + "\n")
            hook.chmod(0o700)
            git("commit", "--allow-empty", "-m", "candidate")
            second = git("rev-parse", "HEAD")
            def approve(old=first, new=second, ref="refs/heads/main", expiry=None, checks="PASS", double=False):
                item = dict(ref=ref, old=old, new=new, expires=int(time.time())+120 if expiry is None else expiry, review="synthetic-reviewer", checks=checks)
                ticket.write_text(json.dumps({"version":1,"approvals":[item] * (2 if double else 1)}))
                ticket.chmod(0o600)
            def head(ref="main"):
                return run("git", "--git-dir", str(bare), "rev-parse", "refs/heads/"+ref)
            git("push", "origin", "main:refs/heads/candidate/demo")
            git("push", "origin", "main", ok=False)
            approve(checks="FAIL"); git("push", "origin", "main", ok=False)
            approve(expiry=int(time.time())-1); git("push", "origin", "main", ok=False)
            approve(double=True); git("push", "origin", "main", ok=False)
            approve(ref="refs/heads/release"); git("push", "origin", "main", ok=False)
            approve(); ticket.chmod(0o666); git("push", "origin", "main", ok=False)
            ticket.chmod(0o600); ticket.rename(root/"real.json"); ticket.symlink_to(root/"real.json")
            git("push", "origin", "main", ok=False); ticket.unlink()
            approve(); self.assertEqual(head(), first)
            git("push", "origin", "main"); self.assertEqual(head(), second)
            git("commit", "--allow-empty", "-m", "unapproved")
            third = git("rev-parse", "HEAD")
            git("push", "origin", "main", ok=False)
            approve(old=second, new=first)
            git("push", "--force", "origin", first+":refs/heads/main", ok=False)
            git("push", "origin", ":main", ok=False)
            self.assertEqual(head(), second)
            approve(old=second, new=third)
            git("push", "--atomic", "origin", "main", "main:release", ok=False)
            self.assertEqual(head(), second); self.assertEqual(head("release"), first)
            git("push", "origin", "main"); self.assertEqual(head(), third)


if __name__ == "__main__":
    unittest.main()
