"""Offline integration controls for uv. Synthetic wheels only; no live installs."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

UV = shutil.which("uv")


def wheel(folder, name, version, requirement=None):
    dist = f"{name}-{version}.dist-info"
    file = folder / f"{name}-{version}-py3-none-any.whl"
    metadata = f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n"
    if requirement:
        metadata += f"Requires-Dist: {requirement}\n"
    with zipfile.ZipFile(file, "w") as archive:
        archive.writestr(f"{name}/__init__.py", f"VERSION = {version!r}\n")
        archive.writestr(f"{dist}/METADATA", metadata)
        archive.writestr(f"{dist}/WHEEL", "Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n")
        archive.writestr(f"{dist}/RECORD", "\n".join(
            f"{p},," for p in archive.namelist() + [f"{dist}/RECORD"]))
    return file


@unittest.skipUnless(UV, "uv not available; integration NOT CHECKED")
class UVIsolation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = {"PATH": os.defpath, "HOME": str(self.root), "TMPDIR": str(self.root)}
        self.wheels = self.root / "wheels"
        self.wheels.mkdir()
        self.old = wheel(self.wheels, "factorydemo", "1.0")
        self.new = wheel(self.wheels, "factorydemo", "2.0")
        self.app = wheel(self.wheels, "factoryclient", "1.0", "factorydemo==2.0")
        self.a = self.venv("existing")
        self.b = self.venv("candidate")
        self.install(self.a, self.lock(self.old))
        self.baseline = self.snapshot(self.a)

    def run_uv(self, *args):
        return subprocess.run([UV, "--offline", "--no-config", "--no-cache",
                               "--no-python-downloads", *map(str, args)],
                              cwd=self.root, env=self.env, text=True,
                              capture_output=True, timeout=30)

    def venv(self, name):
        path = self.root / name
        result = self.run_uv("venv", "--python", sys.executable, path)
        self.assertEqual(result.returncode, 0, result.stderr)
        return path / "bin/python"

    def lock(self, *files):
        path = self.root / "requirements.txt"
        rows = []
        for file in files:
            name, version, *_ = file.name.split("-")
            rows.append(f"{name}=={version} --hash=sha256:{hashlib.sha256(file.read_bytes()).hexdigest()}")
        path.write_text("\n".join(rows) + "\n")
        return path

    def install(self, interpreter, lock, *extra, expected=0):
        result = self.run_uv("pip", "install", "--python", interpreter, "--no-index",
                             "--find-links", self.wheels, "--no-build", "--require-hashes",
                             "-r", lock, *extra)
        if expected == 0:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stderr)
        return result

    def snapshot(self, interpreter):
        result = self.run_uv("pip", "list", "--python", interpreter, "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def tearDown(self):
        self.assertEqual(self.snapshot(self.a), self.baseline)

    def test_dry_run_changes_neither_environment(self):
        before = self.snapshot(self.b)
        self.install(self.b, self.lock(self.new, self.app), "--dry-run")
        self.assertEqual(self.snapshot(self.b), before)

    def test_incompatible_versions_coexist_with_reverse_tree(self):
        self.install(self.b, self.lock(self.new, self.app))
        self.assertIn("2.0", self.snapshot(self.b))
        self.assertIn("1.0", self.snapshot(self.a))
        result = self.run_uv("pip", "tree", "--python", self.b, "--invert",
                             "--package", "factorydemo", "--strict")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("factoryclient", result.stdout)
        self.assertEqual(self.run_uv("pip", "check", "--python", self.b).returncode, 0)

    def test_conflicting_lock_refused(self):
        before = self.snapshot(self.b)
        self.install(self.b, self.lock(self.old, self.app), expected=1)
        self.assertEqual(self.snapshot(self.b), before)

    def test_bad_hash_refused(self):
        before = self.snapshot(self.b)
        lock = self.lock(self.new)
        lock.write_text("factorydemo==2.0 --hash=sha256:" + "0"*64 + "\n")
        self.install(self.b, lock, expected=1)
        self.assertEqual(self.snapshot(self.b), before)

    def test_missing_wheel_refused(self):
        before = self.snapshot(self.b)
        lock = self.lock(self.new, self.app)
        self.new.unlink()
        self.install(self.b, lock, expected=1)
        self.assertEqual(self.snapshot(self.b), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
