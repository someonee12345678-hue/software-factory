import unittest
from factory.quality.architecture_drift import inventory, assess

class ArchitectureTests(unittest.TestCase):
    def setUp(self):
        self.src={"factory/__init__.py":b"", "factory/core/__init__.py":b"",
                  "factory/core/a.py":b"from . import b\n", "factory/core/b.py":b"import json\n"}
        self.base=inventory(self.src)
    def check(self, changes=None, budget=10000):
        return assess(self.src | (changes or {}),self.base,budget)
    def test_normal(self):
        r=self.check()
        self.assertEqual(r["status"],"NO STATIC DRIFT")
        self.assertFalse(r["release_authorized"])
        self.assertIn(["factory.core.a","factory.core.b"],r["inventory"]["edges"])
    def test_new_cycle(self):
        r=self.check({"factory/core/b.py":b"from . import a\n"})
        self.assertEqual(r["status"],"BLOCK")
        self.assertEqual(len(r["gaps"]["new_cyclic"]),2)
    def test_external_import(self):
        r=self.check({"factory/core/b.py":b"def f():\n import requests\n"})
        self.assertEqual(r["gaps"]["new_external"],[["factory.core.b","requests"]])
    def test_dynamic(self):
        for data in [b"import importlib as x\nx.import_module('abc')", b"from importlib import import_module as load", b"__import__('foo')", b"from . import *"]:
            with self.subTest(data=data):
                self.assertEqual(self.check({"factory/core/b.py":data})["status"],"BLOCK")
    def test_new_and_deleted_files(self):
        self.assertEqual(self.check({"factory/core/c.py":b""})["gaps"]["new_files"],["factory/core/c.py"])
        src=dict(self.src); del src["factory/core/b.py"]
        r=assess(src,self.base,10000)
        self.assertEqual(r["status"],"BLOCK")
        self.assertEqual(r["gaps"]["missing_files"],["factory/core/b.py"])
    def test_budget(self):
        self.assertTrue(self.check(budget=1)["gaps"]["budget_exceeded"])
    def test_invalid(self):
        for data in [{"factory/core/b.py":b"("},{"factory/../x.py":b""},{"factory/core/b.py":b"x"*600000},{"factory/core/b.py":b"from .... import x"}]:
            self.assertEqual(self.check(data)["status"],"BLOCK")
    def test_unresolved(self):
        r=self.check({"factory/core/b.py":b"import factory.ghost"})
        self.assertEqual(r["status"],"BLOCK")
        self.assertTrue(r["gaps"]["new_review"])
    def test_determinism_and_source_hash(self):
        self.assertEqual(inventory(self.src),inventory(dict(reversed(list(self.src.items())))))
        self.assertNotEqual(self.check()["inventory_sha256"],self.check({"factory/core/b.py":b"import json\n# comment"})["inventory_sha256"])
    def test_nonstandard_package_alias(self):
        r=self.check({"factory/core/b.py":b"from strange import x"})
        self.assertEqual(r["gaps"]["new_external"],[["factory.core.b","strange"]])
    def test_malformed_policy(self):
        self.assertEqual(assess(self.src,{},10000)["status"],"BLOCK")
        self.assertEqual(assess(self.src,self.base,True)["status"],"BLOCK")
    def test_shadowed_module_retained_and_flagged(self):
        r=self.check({"factory/core.py":b"import requests"})
        self.assertEqual(r["status"],"BLOCK")
        self.assertIn(["factory.core#shadowed","shadowed-module:factory/core.py"],r["gaps"]["new_review"])
        self.assertIn(["factory.core#shadowed","requests"],r["gaps"]["new_external"])
        self.assertIn("factory/core.py",r["inventory"]["files"])
