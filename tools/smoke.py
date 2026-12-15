"""Exercise the installed CLI transport from a real MCP session."""

import asyncio
import os
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run(folder):
    async with stdio_client(
        StdioServerParameters(
            command=str(Path("bigbangbuilder").resolve()),
            env={**os.environ, "BBB_HOME": folder},
        )
    ) as (rd, wr):
        async with ClientSession(rd, wr) as c:
            await c.initialize()
            listed = (await c.list_tools()).tools
            print("tools", len(listed))

            async def call(k, **args):
                response = await c.call_tool(k, dict(project="porto", **args))
                assert not response.isError, str(response.content)[:300]
                return response.content

            await call("project_open")
            asset = (
                await call(
                    "reference_add",
                    path=str(Path("evidence/aurora-minecraft.png").resolve()),
                    label="Studio",
                )
            )[0].text
            ref = await call("reference_view", asset=asset)
            assert ref[0].type == "image"
            print("reference", asset)
            await call(
                "brief_set",
                parent=0,
                key="sample",
                design={
                    "size": [15, 15, 15],
                    "origin": [-7, 0, -7],
                    "parts": [
                        {"kind": "house", "id": "mercado", "block": "smooth_sandstone"}
                    ],
                },
            )
            await call("build_compile", revision=1)
            v = await call("render_views", revision=1, res=320)
            print(
                [
                    (x.type, len(x.data) if x.type == "image" else x.text[:230])
                    for x in v
                ]
            )
            assert v[1].type == "image"
            import json

            pix = await call(
                "inspect_pixel",
                revision=1,
                view_id=json.loads(v[0].text)["id"],
                x=160,
                y=160,
            )
            print(pix)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        asyncio.run(run(folder))
