import json
from pathlib import Path
import tempfile
import unittest
from factory.quality.offline_stage import stage, digest


class OfflineStageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.source = self.root / "src"
        self.source.mkdir()
        (self.source / "factory/quality").mkdir(parents=True)
        (self.source / "tests").mkdir()
        self.target = self.root / "candidate"
        self.rows = []
        for source, dest, raw in [
            ("__init__.py","__init__.py",b""),
            ("tests/__init__.py","tests/__init__.py",b""),
            ("factory/quality/tool.py","quality/tool.py",b"raise RuntimeError('never run')\n")
        ]:
            (self.source/source).write_bytes(raw)
            self.rows.append(dict(source=source,destination=dest,sha256=digest(raw)))
        self.m = {"version":1,"source_commit":"f"*40,"files":self.rows}

    def run_stage(self, digest_override=None, raw=None):
        raw = json.dumps(self.m).encode() if raw is None else raw
        return stage(self.source,self.target,raw,digest(raw) if digest_override is None else digest_override)

    def assert_block(self, *args, **kwargs):
        with self.assertRaises((ValueError,OSError)):
            self.run_stage(*args, **kwargs)
        self.assertFalse(self.target.exists())

    def test_exact_stage_never_executes(self):
        result=self.run_stage()
        self.assertEqual(result["status"],"STAGED_NOT_ACTIVATED")
        self.assertFalse(result["release_authorized"])
        self.assertEqual(result["tests"],"NOT CHECKED")
        self.assertEqual((self.target/"factory/quality/tool.py").read_bytes(),
                         (self.source/"factory/quality/tool.py").read_bytes())
        self.assertTrue((self.target/"stage-receipt.json").is_file())

    def test_no_overwrite(self):
        self.target.mkdir()
        marker=self.target/"keep"
        marker.write_text("original")
        with self.assertRaises(FileExistsError): self.run_stage()
        self.assertEqual(marker.read_text(),"original")

    def test_bad_pin(self):
        self.assert_block(digest_override="a"*64)

    def test_changed_bytes(self):
        (self.source/"factory/quality/tool.py").write_text("changed")
        self.assert_block()

    def test_traversal(self):
        self.rows[-1]["source"]="../outside.py"
        self.assert_block()

    def test_duplicate_destination(self):
        self.rows.append(dict(self.rows[-1]))
        self.assert_block()

    def test_source_symlink(self):
        p=self.source/"factory/quality/tool.py"
        p.rename(p.with_name("real.py"))
        p.symlink_to(p.with_name("real.py"))
        self.assert_block()

    def test_parent_symlink(self):
        p=self.source/"factory/quality"
        p.rename(p.with_name("real"))
        p.symlink_to(p.with_name("real"),target_is_directory=True)
        self.assert_block()

    def test_duplicate_json(self):
        raw=json.dumps(self.m).encode()
        self.assert_block(raw=raw[:-1]+b',"version":1}')

    def test_target_symlink(self):
        other=self.root/"other"
        other.mkdir()
        self.target.symlink_to(other,target_is_directory=True)
        with self.assertRaises(FileExistsError): self.run_stage()
        self.assertEqual(list(other.iterdir()),[])

    def test_no_target_under_source(self):
        self.target=self.source/"candidate"
        self.assert_block()
