import unittest
from factory.quality.mcp_tool_snapshot import snapshot, compare_pin
from factory.quality.stream_replay import canonical

class ToolPinTests(unittest.TestCase):
    def setUp(self):
        self.tool = {"name":"read","description":"read test","inputSchema":{"type":"object","additionalProperties":False}}
        self.raw = canonical([self.tool])
        self.pin = snapshot("local:test",self.raw)

    def check(self, raw, origin="local:test", name="read"):
        return compare_pin("local:test",self.pin,origin,raw,name)

    def test_match_is_not_permission(self):
        self.assertEqual(self.check(self.raw),"PIN_MATCH_NOT_AUTHORIZED")
        self.assertEqual(self.check(self.raw,name="delete"),"BLOCK_UNKNOWN_TOOL")

    def test_shadow_origin(self):
        self.assertEqual(self.check(self.raw,"web:untrusted"),"BLOCK_ORIGIN")

    def test_changed_schema_description_list(self):
        for tools in [[self.tool | {"description":"new"}], [self.tool | {"inputSchema":{"type":"object"}}], [], [self.tool, self.tool | {"name":"other"}]]:
            self.assertEqual(self.check(canonical(tools)),"BLOCK_CHANGED_LIST")

    def test_invalid(self):
        for raw in [b"{}",b'[{"name":"x"}]',canonical([self.tool,self.tool]),b'[{"name":"x","name":"y","inputSchema":{}}]']:
            self.assertEqual(self.check(raw),"BLOCK_INVALID")

    def test_order_independent(self):
        second = self.tool | {"name":"other"}
        self.assertEqual(snapshot("local:test",canonical([self.tool,second])),snapshot("local:test",canonical([second,self.tool])))
