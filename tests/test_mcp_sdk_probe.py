import unittest
from factory.quality.mcp_sdk_probe import run


class McpSdkProbeTests(unittest.TestCase):
    def test_native_synthetic_stdio(self):
        result=run()
        self.assertFalse(result["release_authorized"])
        if result["status"]=="NOT CHECKED":
            self.skipTest(result["reason"])
        self.assertEqual(result["status"],"PASS")
        self.assertTrue(result["exact_response"])
        self.assertTrue(result["invalid_argument_rejected"])
        self.assertTrue(result["schema_pin_unchanged"])
