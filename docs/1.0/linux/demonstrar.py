"""Exercise the installed MCP against a fresh project, without connecting to a world."""

import argparse
import asyncio
import base64
import hashlib
import json
import secrets
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def demonstrate(profile, example):
    cfg = json.loads(profile.read_bytes())["mcpServers"]["bigbangbuilder"]
    project = "LinuxDemo" + secrets.token_hex(4)
    root = Path(cfg["env"]["BBB_HOME"]).resolve()
    source = example.read_bytes()
    async with (
        stdio_client(StdioServerParameters(**cfg)) as (reader, writer),
        ClientSession(reader, writer) as c,
    ):
        await c.initialize()

        async def invoke(tool, **args):
            r = await c.call_tool(tool, {"project": project, **args})
            if r.isError:
                raise RuntimeError(r.content[0].text)
            return r

        async def call(tool, **args):
            result = await invoke(tool, **args)
            return json.loads(result.content[0].text)

        assert not (await call("project_open"))["latest"]
        idea = await call(
            "script_register",
            source=source.decode(),
            params={"tower": 22, "courtyard": True},
        )
        validation = await call("design_validate", proposal=idea["id"])
        rev = await call("proposal_select", proposal=idea["id"], parent=0, key="select")
        await call("build_compile", revision=rev)
        check = await call("check_geometry", revision=rev)
        readback = await call("schem_readback", revision=rev)
        assert readback["blocks"] == validation["blocks"] > 0
        f = Path((await invoke("schem_export", revision=rev)).content[0].text).resolve(
            strict=True
        )
        assert f.is_relative_to(root / project)
        views = {}
        for level in (1, 2):
            reply = await invoke(
                "render_views", revision=rev, level=level, az=29, el=12, res=640
            )
            info = json.loads(next(t.text for t in reply.content if t.type == "text"))
            img = base64.b64decode(
                next(t.data for t in reply.content if t.type == "image"), validate=True
            )
            digest = hashlib.sha256(img).hexdigest()
            assert info["hashes"][".png"] == digest
            assert (f.parent / (info["id"] + ".png")).read_bytes() == img
            views[level] = {"id": info["id"], "sha256": digest}
        assert views[1]["sha256"] != views[2]["sha256"]
        return {
            "project": project,
            "revision": rev,
            "source": hashlib.sha256(source).hexdigest(),
            "geometry": check,
            "blocks": readback["blocks"],
            "schematic": hashlib.sha256(f.read_bytes()).hexdigest(),
            "views": views,
        }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("profile", type=Path)
    p.add_argument("example", type=Path)
    a = p.parse_args()
    if not __debug__:
        p.error("Execute sem -O")
    print(json.dumps(asyncio.run(demonstrate(a.profile, a.example)), indent=2))
