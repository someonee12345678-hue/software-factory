"""Synthetic real MCP stdio round trip using the already installed SDK.

No network, real documents, user tools, or external hosts. Child is fixed code
with a temporary HOME; a successful probe is not a sandbox or gateway approval.
"""
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path


def server():
    from mcp.server.fastmcp import FastMCP
    mcp = FastMCP("synthetic-factory")
    @mcp.tool()
    def fixture_echo(value: str) -> str:
        """Return a single synthetic fixture."""
        if value != "fixture-17":
            raise ValueError("fixture only")
        return value
    mcp.run(transport="stdio")


async def probe():
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from factory.quality.mcp_tool_snapshot import snapshot
    from factory.quality.stream_replay import canonical

    result={"status":"FAIL","release_authorized":False,"scope":"local synthetic stdio"}
    with tempfile.TemporaryDirectory() as root:
        params=StdioServerParameters(
            command=sys.executable,args=["-I","-B",str(Path(__file__).resolve()),"--fixture-server"],
            env={"HOME":root,"PATH":os.defpath,"TMPDIR":root,"PYTHONNOUSERSITE":"1"},
            cwd=root)
        async with stdio_client(params) as (read,write):
            async with ClientSession(read,write) as session:
                init=await session.initialize()
                result["protocol"]=init.protocolVersion
                listed=await session.list_tools()
                tools=[t.model_dump(mode="json",by_alias=True,exclude_none=True) for t in listed.tools]
                pins=snapshot("synthetic-stdio",canonical(tools))
                if len(pins)!=1 or "fixture_echo" not in pins:
                    return result
                a=await session.call_tool("fixture_echo",{"value":"fixture-17"})
                b=await session.call_tool("fixture_echo",{"value":"wrong"})
                again=await session.list_tools()
                pins2=snapshot("synthetic-stdio",canonical(
                    [t.model_dump(mode="json",by_alias=True,exclude_none=True) for t in again.tools]))
                ok=(not a.isError and len(a.content)==1
                    and getattr(a.content[0],"text",None)=="fixture-17"
                    and bool(b.isError) and pins==pins2)
                result.update(status="PASS" if ok else "FAIL",
                              exact_response=not a.isError and len(a.content)==1 and
                              getattr(a.content[0],"text",None)=="fixture-17",
                              invalid_argument_rejected=bool(b.isError),
                              schema_pin_unchanged=pins==pins2)
    return result


def run():
    try:
        return asyncio.run(asyncio.wait_for(probe(),timeout=15))
    except ImportError:
        return {"status":"NOT CHECKED","reason":"MCP SDK unavailable","release_authorized":False}
    except Exception:
        return {"status":"FAIL","reason":"MCP stdio probe failed","release_authorized":False}


if __name__=="__main__":
    if sys.argv[1:]==["--fixture-server"]:
        server()
    elif not sys.argv[1:]:
        r=run()
        print(json.dumps(r,indent=2))
        raise SystemExit(0 if r["status"]=="PASS" else 1)
    else:
        raise SystemExit(2)
