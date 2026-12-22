"""Drive lane: reads a Drive folder through a fallback ladder."""
import subprocess

class DriveLane:
    def __init__(self, remote="gdrive", folder="", fallback_url=""):
        self._remote, self._folder, self._url = remote, folder, fallback_url

    def _try(self, args):
        out = subprocess.run(args, capture_output=True, text=True, timeout=25)
        return out.returncode == 0, out.stdout

    def list(self):
        attempts = [
            ["rclone", "lsf", self._remote + ":" + self._folder, "--max-depth", "1"],
            ["rclone", "lsf", self._remote + ":" + self._folder, "--contimeout", "5s", "--timeout", "10s"],
        ]
        for i, args in enumerate(attempts):
            ok, out = self._try(args)
            if ok:
                names = [l for l in out.splitlines() if l.strip()]
                if names:
                    return names, "rclone-rung-%d" % (i + 1)
        if self._url:
            ok, out = self._try(["curl", "-sL", self._url])
            if ok and "flip-entry" in out:
                import re
                names = re.findall(r"flip-entry-title..([^<]+)<", out)
                if names:
                    return names, "public-link"
        return [], "failed-all-rungs"
