"""Require nonempty, successful pytest output and an actual successful demo."""
import json
import sys
import xml.etree.ElementTree as ET

MANDATORY = {"test_reproducible", "test_catches_false_green", "test_no_ci",
             "test_stale_fake_skipped_failed", "test_review_missing_stale_self_dismissed",
             "test_protected"}
def validate_tests(path):
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    if not suites:
        raise ValueError("missing suite")
    cases = []
    for suite in suites:
        rows = suite.findall("testcase")
        if int(suite.attrib["tests"]) != len(rows) or not rows:
            raise ValueError("empty/inconsistent suite")
        if any(int(suite.attrib[k]) != 0 for k in ("errors","failures","skipped")):
            raise ValueError("failed, errored, or skipped tests")
        for row in rows:
            if any(row.find(k) is not None for k in ("error","failure","skipped")):
                raise ValueError("nonpassing test")
            cases.append((row.attrib["classname"],row.attrib["name"]))
    if len(cases) != len(set(cases)) or not MANDATORY.issubset({n for _,n in cases}):
        raise ValueError("duplicate or missing regression cases")
    return len(cases)

def validate_demo(path):
    states = {"demo-a": [], "demo-the": []}
    with open(path) as f:
        for line in f:
            row = json.loads(line)
            states[row["job"]].append(row["state"])
    for events in states.values():
        if not events or events[-1] != "packaged" or "proof-green" not in events or "failed" in events:
            raise ValueError("demo did not package")
    retry = states["demo-the"]
    if "attempt-failed" not in retry or retry.index("attempt-failed") > retry.index("proof-green"):
        raise ValueError("retry not demonstrated")

if __name__ == "__main__":
    try:
        count = validate_tests(sys.argv[1])
        validate_demo(sys.argv[2])
        print(f"PASS: {count} pytest cases; two mock demo jobs and retry")
    except (OSError, ValueError, KeyError, IndexError, ET.ParseError):
        print("FAIL: missing or unsuccessful CI evidence")
        sys.exit(1)
