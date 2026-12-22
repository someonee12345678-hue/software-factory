import hashlib
import subprocess

class VerifyLane:
    def __init__(self, ledger):
        self._ledger = ledger

    @staticmethod
    def sha256(path):
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()

    def verify_release_asset(self, repo, tag, asset_name, expected_sha, dest):
        url = "https://github.com/%s/releases/download/%s/%s" % (repo, tag, asset_name)
        subprocess.run(["curl", "-sL", "-o", dest, url], timeout=60)
        actual = self.sha256(dest)
        ok = actual == expected_sha
        self._ledger.record("verify-" + tag, "verified" if ok else "hash-mismatch", actual[:16])
        return {"ok": ok, "sha256": actual, "file": dest}
