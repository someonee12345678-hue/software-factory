"""Offline, deny-by-default decision evidence; never executes or grants a tool.

Policy bytes, expected digest, scope, tool descriptor and resource classification
must be supplied by an independently trusted dispatcher. A match is not a
sandbox, authorization, or proof that the implementation honors its capability.
"""
import hashlib
from factory.quality.stream_replay import decode, canonical, _identifier, _hash

CAPABILITIES = {"READ_ONLY", "NETWORK_EGRESS", "STATE_MUTATING"}
CLASSES = {"SYNTHETIC", "PROJECT", "LEGAL", "PRIVATE"}
RULE_FIELDS = {"project", "origin", "tool", "descriptor_sha256",
               "resource", "classification", "capability"}
REQUEST_FIELDS = RULE_FIELDS | {"run", "arguments"}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok):
    if not ok:
        raise ValueError("malformed or untrusted policy evidence")


def key(record):
    require(isinstance(record, dict))
    require(all(_identifier(record[k]) for k in
                ("project", "origin", "tool", "resource")))
    require(_hash(record["descriptor_sha256"]))
    require(record["classification"] in CLASSES and
            record["capability"] in CAPABILITIES)
    return tuple(record[k] for k in sorted(RULE_FIELDS))


def assess(policy_raw, expected_sha256, request_raw, trusted_scope,
           trusted_descriptor_sha256, trusted_classification):
    """Only an exact local read match is eligible for further review.

    No wildcard, unclassified resource, write, or network operation passes.
    No secrets, argument content, or resource identifiers enter the receipt.
    The caller must enforce OS and network isolation, actual tool identity and
    argument-to-resource binding independently, then recheck immediately before
    dispatch. This offline checker does not consume approval tokens.
    """
    result = {"status": "BLOCK", "execute_authorized": False,
              "release_authorized": False, "sandbox": "NOT CHECKED",
              "resource_binding": "NOT CHECKED"}
    try:
        require(_hash(expected_sha256) and isinstance(policy_raw, bytes)
                and len(policy_raw) <= 65536
                and sha(policy_raw) == expected_sha256)
        policy = decode(policy_raw)
        request = decode(request_raw)
        require(isinstance(policy, dict) and set(policy) == {"version", "rules"}
                and type(policy["version"]) is int and policy["version"] == 1)
        require(isinstance(policy["rules"], list) and len(policy["rules"]) <= 256)
        rules = set()
        for rule in policy["rules"]:
            require(isinstance(rule, dict) and set(rule) == RULE_FIELDS)
            item = key(rule)
            require(item not in rules)
            rules.add(item)
        require(isinstance(request, dict) and set(request) == REQUEST_FIELDS)
        item = key(request)
        require(_identifier(request["run"]) and isinstance(request["arguments"], dict))
        require(isinstance(trusted_scope, tuple) and len(trusted_scope) == 2
                and all(_identifier(x) for x in trusted_scope)
                and (request["project"], request["run"]) == trusted_scope)
        require(_hash(trusted_descriptor_sha256) and
                request["descriptor_sha256"] == trusted_descriptor_sha256)
        require(trusted_classification in CLASSES and
                request["classification"] == trusted_classification)
        # Canonicalization catches nonfinite floats not rejected by JSON parsing
        # (e.g. 1e999), invalid Unicode, and excessive nesting.
        request_sha = sha(canonical(request))
        result.update(policy_sha256=expected_sha256, request_sha256=request_sha)
        if request["capability"] != "READ_ONLY":
            return {**result, "reason": "effect requires separate enforcement"}
        if request["classification"] != "SYNTHETIC":
            return {**result, "reason": "candidate accepts synthetic data only"}
        if item not in rules:
            return {**result, "reason": "no exact policy rule"}
        return {**result, "status": "POLICY MATCH ONLY"}
    except (ValueError, TypeError, KeyError, RecursionError, UnicodeError, OverflowError):
        return {**result, "reason": "invalid or changed evidence"}
