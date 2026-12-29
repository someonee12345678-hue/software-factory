"""Compare local trusted tool pins; never execute or authorize a tool."""
import hashlib
from factory.quality.stream_replay import canonical, decode, _require, _identifier

MAX_TOOLS = 128


def snapshot(origin, raw):
    _require(_identifier(origin), "invalid trusted origin identifier")
    tools = decode(raw)
    _require(isinstance(tools, list) and len(tools) <= MAX_TOOLS, "tool list")
    result = {}
    for tool in tools:
        _require(isinstance(tool, dict) and {"name", "inputSchema"} <= tool.keys(), "tool descriptor")
        name = tool["name"]
        _require(_identifier(name) and name not in result and isinstance(tool["inputSchema"], dict), "tool name/schema")
        # Include *all* fields, e.g. descriptions, annotations and output schema.
        result[name] = hashlib.sha256(canonical({"origin": origin, "descriptor": tool})).hexdigest()
    return result


def compare_pin(trusted_origin, trusted_pins, current_origin, current_raw, tool_name):
    """Pin data must come from separately trusted local storage, not the server."""
    if current_origin != trusted_origin:
        return "BLOCK_ORIGIN"
    try:
        current = snapshot(current_origin, current_raw)
        if current != trusted_pins:
            return "BLOCK_CHANGED_LIST"
        if tool_name not in current:
            return "BLOCK_UNKNOWN_TOOL"
    except (ValueError, TypeError, RecursionError):
        return "BLOCK_INVALID"
    return "PIN_MATCH_NOT_AUTHORIZED"
