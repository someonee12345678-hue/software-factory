import hashlib, importlib.util, pathlib, tempfile, unittest
spec = importlib.util.spec_from_file_location("keep", pathlib.Path(__file__).with_name("keep_artifacts.py"))
keep = importlib.util.module_from_spec(spec); spec.loader.exec_module(keep)
D = "sha256:" + "a" * 64

def art(name="catalogue-uv-first-1", **k):
    return {"id": 1, "name": name, "expired": False, "digest": D, "size_in_bytes": 1, "created_at": "1", "expires_at": "9",
            "workflow_run": {"id": 7, "head_branch": "main", "head_sha": "c"}} | k

class Keep(unittest.TestCase):
    def names(self, arts, assets=(), good=(7,)): return [x["file"] for x in keep.pick(arts, assets, set(good))]
    def test_takes_wanted(self):
        self.assertEqual(self.names([art(), art("native-opa-repeat-1"), art("game-factory-godot")]),
                         ["catalogue-uv-first-1.zip", "game-factory-godot.zip", "native-opa-repeat-1.zip"])
    def test_leaves_out(self):
        for a in (art("auto-failed-dspy--3.5.1-first-1"), art("auto-catalogue-x--1.0-first-1"), art("install"), art("catalogue-uv-first-1/../x"),
                  art(expired=True), art(workflow_run={"id": 7, "head_branch": "other", "head_sha": "c"})):
            self.assertEqual(self.names([a]), [])
    def test_failed_run_and_held_copy(self):
        self.assertEqual(self.names([art()], good=()), []); self.assertEqual(self.names([art()], [{"digest": D}]), [])
    def test_newest_wins(self):
        self.assertEqual(keep.pick([art(id=1), art(id=2, created_at="2")], [], {7})[0]["id"], 2)
    def test_no_checksum_stops(self):
        with self.assertRaises(ValueError): self.names([art(digest=None)])
    def test_verify(self):
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / "a.zip"; f.write_bytes(b"x"); p = [{"file": "a.zip", "digest": "sha256:" + hashlib.sha256(b"x").hexdigest()}]
            keep.verify(p, d); f.write_bytes(b"y")
            with self.assertRaises(ValueError): keep.verify(p, d)
            f.unlink()
            with self.assertRaises(ValueError): keep.verify(p, d)

if __name__ == "__main__": unittest.main()
