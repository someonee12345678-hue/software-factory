import copy
import hashlib
import json
import unittest
from factory.quality.tool_policy import assess


class ToolPolicyTests(unittest.TestCase):
    def setUp(self):
        self.rule = dict(project="test", origin="local-mcp", tool="read",
                         descriptor_sha256="a"*64, resource="doc-17",
                         classification="SYNTHETIC", capability="READ_ONLY")
        self.policy = {"version": 1, "rules": [self.rule]}
        self.req = {**self.rule, "run": "run-1", "arguments": {"id":"doc-17"}}

    def check(self, *, policy=None, request=None, raw=None, digest=None,
              scope=("test","run-1"), desc="a"*64, cls="SYNTHETIC"):
        p = json.dumps(self.policy if policy is None else policy).encode()
        q = json.dumps(self.req if request is None else request).encode() if raw is None else raw
        r = assess(p, hashlib.sha256(p).hexdigest() if digest is None else digest,
                   q, scope, desc, cls)
        self.assertIs(r["execute_authorized"], False)
        self.assertIs(r["release_authorized"], False)
        return r["status"]

    def test_exact_match(self):
        self.assertEqual(self.check(), "POLICY MATCH ONLY")

    def test_cross_project_and_run(self):
        for field in ("project","run"):
            with self.subTest(field=field):
                self.assertEqual(self.check(request={**self.req, field:"other"}),"BLOCK")

    def test_shadowed_tool_origin_and_schema(self):
        for field, value in (("origin","webmcp"),("descriptor_sha256","b"*64),("tool","read2")):
            self.assertEqual(self.check(request={**self.req,field:value}),"BLOCK")

    def test_resource_confusion(self):
        self.assertEqual(self.check(request={**self.req,"resource":"doc-17-old"}),"BLOCK")

    def test_effects_denied_even_when_listed(self):
        for effect in ("NETWORK_EGRESS","STATE_MUTATING"):
            rule={**self.rule,"capability":effect}
            self.assertEqual(self.check(policy={"version":1,"rules":[rule]},
                request={**self.req,"capability":effect}),"BLOCK")

    def test_non_synthetic_denied_even_when_listed(self):
        for cls in ("LEGAL","PRIVATE","PROJECT"):
            rule={**self.rule,"classification":cls}
            self.assertEqual(self.check(policy={"version":1,"rules":[rule]},
                request={**self.req,"classification":cls},cls=cls),"BLOCK")

    def test_policy_pin_and_duplicate(self):
        self.assertEqual(self.check(digest="b"*64),"BLOCK")
        self.assertEqual(self.check(policy={"version":1,"rules":[self.rule,self.rule]}),"BLOCK")

    def test_default_deny(self):
        self.assertEqual(self.check(policy={"version":1,"rules":[]}),"BLOCK")

    def test_forged_classification(self):
        self.assertEqual(self.check(cls="LEGAL"),"BLOCK")

    def test_malformed_json(self):
        q=json.dumps(self.req).encode()
        for raw in (q[:-1]+b',"run":"run-1"}', b'[]', b'{"x":NaN}',
                    q.replace(b'"doc-17"}',b'1e999}'), b'x'*65537):
            self.assertEqual(self.check(raw=raw),"BLOCK")

    def test_unknown_fields_and_types(self):
        for request in ({**self.req,"extra":True}, {**self.req,"capability":[]},
                        {**self.req,"arguments":[]}, {**self.req,"resource":None}):
            self.assertEqual(self.check(request=request),"BLOCK")

    def test_caller_bindings_are_not_inferred(self):
        self.assertEqual(self.check(scope=None),"BLOCK")
        self.assertEqual(self.check(desc=None),"BLOCK")
        self.assertEqual(self.check(cls=None),"BLOCK")


if __name__ == "__main__":
    unittest.main()
