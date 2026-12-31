import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import catalogue_plan as c


def manifest(name="example-tool", version="1.2.3"):
    return {"schema": 1, "package": name, "version": version,
            "source": f"https://pypi.org/project/{name}/{version}/",
            "module": "example_tool", "probe": "import-only",
            "locks": [{"name": name, "version": version, "sha256": "a"*64}]}


def raw(x):
    return json.dumps(x).encode()


class SchemaTests(unittest.TestCase):
    def test_reviewed_lock_limit(self):
        d = manifest()
        d["locks"] += [{"name": f"dep-{i}", "version": "1.0", "sha256": "b"*64} for i in range(63)]
        self.assertEqual(len(c.parse(raw(d), "example-tool--1.2.3")["locks"]), 64)
        d["locks"].append({"name": "too-many", "version": "1.0", "sha256": "c"*64})
        with self.assertRaises(ValueError): c.parse(raw(d), "example-tool--1.2.3")

    def test_valid(self):
        self.assertEqual(c.parse(raw(manifest()), "example-tool--1.2.3"), manifest())

    def test_dependency_post_release(self):
        d = manifest()
        d["locks"].append({"name": "python-dateutil", "version": "2.9.0.post0", "sha256": "b"*64})
        self.assertEqual(c.parse(raw(d), "example-tool--1.2.3"), d)
        with tempfile.TemporaryDirectory() as p:
            c.write_lock(d, raw(d), Path(p))
            self.assertIn("python-dateutil==2.9.0.post0 --hash=sha256:" + "b"*64,
                          (Path(p)/"runtime.lock").read_text())

    def test_post_release_primary_still_refused(self):
        with self.assertRaises(ValueError):
            c.parse(raw(manifest(version="1.2.3.post0")), "example-tool--1.2.3.post0")

    def test_invalid_dependency_versions_still_refused(self):
        for v in ("2.9.0rc1", "2.9.0.dev1", "2.9.0+local", "1!2.9.0",
                  "2.9.0.post", "2.9.0.post0.post1", "2.9.0.post0\n--index-url",
                  "2.9.0.post0;python_version", "2.9.0.post0/../x", "2.9.0.post０"):
            with self.subTest(v=v):
                d = manifest()
                d["locks"].append({"name": "dep", "version": v, "sha256": "b"*64})
                with self.assertRaises(ValueError):
                    c.parse(raw(d), "example-tool--1.2.3")

    def test_mutations(self):
        cases = [
            ("schema", True), ("schema", 2), ("package", "a;touch-x"),
            ("package", "Example-Tool"), ("version", "1.2\n--index-url"),
            ("version", "latest"), ("source", "https://evil.example/"),
            ("module", "x;echo"), ("module", "../x"), ("probe", "exec"),
            ("probe", "z3-sat-unsat"), ("locks", []), ("locks", None),
        ]
        for k, v in cases:
            with self.subTest(k=k, v=v):
                d = manifest(); d[k] = v
                with self.assertRaises(ValueError):
                    c.parse(raw(d), "example-tool--1.2.3")

    def test_unknown_fields(self):
        d = manifest(); d["command"] = "echo"
        with self.assertRaises(ValueError):
            c.parse(raw(d), "example-tool--1.2.3")

    def test_duplicate_json(self):
        with self.assertRaises(ValueError):
            c.parse(b'{"schema":1,"schema":1}', "example-tool--1.2.3")

    def test_duplicate_dependency(self):
        d = manifest(); d["locks"] += [copy.deepcopy(d["locks"][0])]
        with self.assertRaises(ValueError):
            c.parse(raw(d), "example-tool--1.2.3")

    def test_wrong_hash(self):
        d = manifest(); d["locks"][0]["sha256"] = "a"*63
        with self.assertRaises(ValueError):
            c.parse(raw(d), "example-tool--1.2.3")

    def test_missing_primary(self):
        d = manifest(); d["locks"][0]["name"] = "other"
        with self.assertRaises(ValueError):
            c.parse(raw(d), "example-tool--1.2.3")

    def test_large_manifest(self):
        with self.assertRaises(ValueError):
            c.parse(b" "*32769, "example-tool--1.2.3")

    def test_traversal(self):
        with self.assertRaises(ValueError):
            c.parse(raw(manifest()), "../example-tool--1.2.3")

    def test_lock_file_no_commands(self):
        d = manifest()
        with tempfile.TemporaryDirectory() as p:
            c.write_lock(d, raw(d), Path(p))
            self.assertEqual((Path(p)/"runtime.lock").read_text(),
                             "example-tool==1.2.3 --hash=sha256:" + "a"*64+"\n")

    def test_probe_requires_owned_file(self):
        class Dist:
            version = "1.2.3"
            files = []
        with patch.object(c.importlib.metadata, "distribution", return_value=Dist()), patch.object(c.importlib, "import_module", return_value=os):
            with self.assertRaises(ValueError):
                c.probe(raw(manifest()), "example-tool--1.2.3")


class CommentTests(unittest.TestCase):
    def event(self, entries=None):
        return {"action": "created", "issue": {"number": 7, "state": "open"},
                "sender": {"login": "owner"},
                "comment": {"id": 123, "user": {"login": "owner"},
                            "author_association": "OWNER",
                            "body": c.MARKER + json.dumps(entries if entries is not None else [manifest()])}}

    def test_owner_intake_matrix(self):
        entries = c.comment_plan(self.event(), "owner")
        matrix = c.build_matrix(entries)["include"]
        self.assertEqual([x["copy"] for x in matrix], ["first", "repeat"])
        self.assertEqual(matrix[0]["manifest"], matrix[1]["manifest"])
        self.assertEqual(c.parse(matrix[0]["manifest"].encode(), matrix[0]["id"]), manifest())

    def test_nonowner_sender(self):
        event = self.event(); event["sender"]["login"] = "outside"
        with self.assertRaises(ValueError):
            c.comment_plan(event, "owner")

    def test_nonowner_comment(self):
        event = self.event(); event["comment"]["user"]["login"] = "outside"
        with self.assertRaises(ValueError):
            c.comment_plan(event, "owner")

    def test_not_associated_owner(self):
        event = self.event(); event["comment"]["author_association"] = "MEMBER"
        with self.assertRaises(ValueError):
            c.comment_plan(event, "owner")

    def test_wrong_issue(self):
        event = self.event(); event["issue"]["number"] = 8
        with self.assertRaises(ValueError):
            c.comment_plan(event, "owner")

    def test_closed_issue(self):
        event = self.event(); event["issue"]["state"] = "closed"
        with self.assertRaises(ValueError):
            c.comment_plan(event, "owner")

    def test_edited_comment(self):
        event = self.event(); event["action"] = "edited"
        with self.assertRaises(ValueError):
            c.comment_plan(event, "owner")

    def test_arbitrary_comment(self):
        event = self.event(); event["comment"]["body"] = "install everything"
        with self.assertRaises(ValueError):
            c.comment_plan(event, "owner")

    def test_duplicate_admission(self):
        with self.assertRaises(ValueError):
            c.comment_plan(self.event([manifest(), manifest()]), "owner")

    def test_comment_lock_limit(self):
        d = manifest()
        d["locks"] += [{"name": f"dep-{i}", "version": "1.0", "sha256": "b"*64} for i in range(31)]
        self.assertTrue(c.comment_plan(self.event([d]), "owner"))
        d["locks"].append({"name": "extra", "version": "1.0", "sha256": "c"*64})
        with self.assertRaises(ValueError): c.comment_plan(self.event([d]), "owner")

    def test_over_budget(self):
        with self.assertRaises(ValueError):
            c.comment_plan(self.event([manifest(f"tool-{i}") for i in range(4)]), "owner")

    def test_existing_manual_family(self):
        with self.assertRaises(ValueError):
            c.comment_plan(self.event([manifest("uv", "0.13.15")]), "owner")


class GitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = Path.cwd()
        os.chdir(self.tmp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Synthetic")
        self.base = self.commit("initial")

    def tearDown(self):
        os.chdir(self.old)
        self.tmp.cleanup()

    def git(self, *args):
        return subprocess.check_output(["git", *args], stderr=subprocess.PIPE).decode().strip()

    def commit(self, msg):
        self.git("add", "-A")
        self.git("commit", "--allow-empty", "-qm", msg)
        return self.git("rev-parse", "HEAD")

    def add(self, name="example-tool", version="1.2.3"):
        p = Path(c.PREFIX + name + "--" + version + ".json")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(raw(manifest(name, version)))
        return p

    def test_new_admission(self):
        self.add(); head = self.commit("new")
        self.assertEqual(c.plan(self.base, head), ["example-tool--1.2.3"])
        self.assertEqual(c.read_commit(head, "example-tool--1.2.3")[0]["package"], "example-tool")

    def test_no_replay_for_unrelated_push(self):
        self.add(); first = self.commit("new")
        Path("README").write_text("unrelated")
        self.assertEqual(c.plan(first, self.commit("unrelated")), [])

    def test_modify_refused(self):
        p = self.add(); first = self.commit("new")
        p.write_bytes(p.read_bytes()+b" ")
        with self.assertRaises(ValueError):
            c.plan(first, self.commit("changed"))

    def test_delete_refused(self):
        p = self.add(); first = self.commit("new")
        p.unlink()
        with self.assertRaises(ValueError):
            c.plan(first, self.commit("deleted"))

    def test_four_refused(self):
        for i in range(4):
            self.add(f"tool-{i}")
        with self.assertRaises(ValueError):
            c.plan(self.base, self.commit("too many"))

    def test_symlink_refused(self):
        p = self.add()
        p.unlink(); p.symlink_to("/etc/passwd")
        with self.assertRaises(ValueError):
            c.plan(self.base, self.commit("symlink"))

    def test_wrong_path_refused(self):
        self.add()
        Path(c.PREFIX+"garbage.txt").write_text("bad")
        with self.assertRaises(ValueError):
            c.plan(self.base, self.commit("garbage"))

    def test_nonancestor_refused(self):
        self.add(); first = self.commit("new")
        self.git("reset", "--hard", self.base)
        Path("README").write_text("different")
        with self.assertRaises(ValueError):
            c.plan(first, self.commit("unrelated"))

    def test_manual_family_refused(self):
        self.add("uv", "0.13.15")
        with self.assertRaises(ValueError):
            c.plan(self.base, self.commit("old family"))

    def revision(self, rev=2, version="1.2.3", change=True, root_change=False):
        d = manifest(version=version)
        if change:
            d["locks"].append({"name": "dep", "version": "2.0", "sha256": "b"*64})
        if root_change:
            d["locks"][0]["sha256"] = "c"*64
        p = Path(c.PREFIX + f"example-tool--{version}--r{rev}.json")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(raw(d))
        return p

    def test_revision_is_append_only(self):
        original = self.add(); first = self.commit("original")
        old_bytes = original.read_bytes()
        self.revision(); head = self.commit("revised")
        self.assertEqual(c.plan(first, head), ["example-tool--1.2.3--r2"])
        self.assertEqual(original.read_bytes(), old_bytes)
        data, _ = c.read_commit(head, "example-tool--1.2.3--r2")
        c.validate_revision(head, "example-tool--1.2.3--r2", data)

    def test_next_revision_uses_immediate_predecessor(self):
        self.add(); first = self.commit("original")
        p = self.revision(); second = self.commit("second")
        self.assertEqual(c.plan(first, second), ["example-tool--1.2.3--r2"])
        new = json.loads(p.read_text())
        new["locks"][1]["version"] = "2.1"
        new["locks"][1]["sha256"] = "d"*64
        p.with_name("example-tool--1.2.3--r3.json").write_bytes(raw(new))
        third = self.commit("third")
        self.assertEqual(c.plan(second, third), ["example-tool--1.2.3--r3"])

    def test_revision_metadata_change_refused(self):
        self.add(); first = self.commit("original")
        p = self.revision()
        changed = json.loads(p.read_text()); changed["module"] = "different"
        p.write_bytes(raw(changed)); head = self.commit("changed probe target")
        with self.assertRaises(ValueError): c.plan(first, head)

    def test_revision_reorder_only_refused(self):
        p = self.add()
        d = json.loads(p.read_text())
        d["locks"].append({"name": "dep", "version": "2.0", "sha256": "b"*64})
        p.write_bytes(raw(d)); first = self.commit("original")
        d["locks"].reverse()
        p.with_name("example-tool--1.2.3--r2.json").write_bytes(raw(d))
        head = self.commit("reorder")
        with self.assertRaises(ValueError): c.plan(first, head)

    def test_revision_without_predecessor_refused(self):
        self.revision(); head = self.commit("orphan")
        with self.assertRaises(ValueError): c.plan(self.base, head)

    def test_revision_skip_refused(self):
        self.add(); first = self.commit("original")
        self.revision(rev=3); head = self.commit("skip")
        with self.assertRaises(ValueError): c.plan(first, head)

    def test_identical_revision_refused(self):
        self.add(); first = self.commit("original")
        self.revision(change=False); head = self.commit("identical")
        with self.assertRaises(ValueError): c.plan(first, head)

    def test_revision_primary_hash_change_refused(self):
        self.add(); first = self.commit("original")
        self.revision(root_change=True); head = self.commit("new primary")
        with self.assertRaises(ValueError): c.plan(first, head)

    def test_same_batch_predecessor_refused(self):
        self.add(); self.revision(); head = self.commit("both")
        with self.assertRaises(ValueError): c.plan(self.base, head)

    def test_invalid_revision_suffix_refused(self):
        for suffix in ("--r1", "--r02", "--r1000", "--r2/../x"):
            with self.subTest(suffix=suffix):
                with self.assertRaises(ValueError):
                    c.parse(raw(manifest()), "example-tool--1.2.3" + suffix)

    def test_new_version_separate(self):
        self.add(); first = self.commit("new")
        self.add(version="2.0.0")
        self.assertEqual(c.plan(first, self.commit("new version")), ["example-tool--2.0.0"])


if __name__ == "__main__":
    unittest.main()
