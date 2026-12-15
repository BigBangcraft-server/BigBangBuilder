"""No image tools or reference files. Generate, diagnose, repair and check via MCP."""

import asyncio
import json
import os
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    if "BBB_HOME" not in os.environ:
        raise RuntimeError("Use an isolated BBB_HOME")
    name = "Prefeitura"
    async with stdio_client(
        StdioServerParameters(
            command=str(Path("bigbangbuilder").resolve()),
            env={**os.environ, "BBB_CLIENT": "text-test"},
        )
    ) as (rd, wr):
        async with ClientSession(rd, wr) as client:
            await client.initialize()

            async def call(tool, **kw):
                res = await client.call_tool(tool, dict(project=name, **kw))
                assert not res.isError and all(x.type == "text" for x in res.content), (
                    res.content[:1]
                )
                return json.loads(res.content[0].text)

            await call("project_open")
            spec = dict(
                origin=[-11, 0, -10],
                size=[23, 21, 20],
                parts=[
                    dict(id="sede", kind="hall"),
                    dict(
                        id="banco",
                        kind="box",
                        block="spruce_planks",
                        at=[-1, 1, -4],
                        to=[2, 0, 0],
                    ),
                ],
                rooms=[
                    dict(id=x, part="sede")
                    for x in ("protocolo", "conselho", "arquivo")
                ],
                routes=dict(
                    protocolo=[[0, 0, -10], [-4, 0, -2]],
                    conselho=[[0, 0, -10], [0, 6, 6]],
                    arquivo=[[0, 6, 6], [7, 6, 3]],
                ),
                clear=[[[-1, 1, -9], [1, 3, -1]]],
            )
            rev = await call("brief_set", parent=0, key="hall", design=spec)
            await call("build_compile", revision=rev)
            problems = await call("spatial_conflicts", revision=rev)
            blocked = [v for v in problems["items"] if v["code"] == "CLEARANCE"]
            assert len(blocked) == 3, blocked
            part = blocked[0]["component"]
            view = await call(
                "spatial_section", revision=rev, low=[-8, 1, -5], high=[8, 3, -4]
            )
            row = view["items"][0]["map"]
            x = next(
                i - 8
                for i in range(len(row) - 2)
                if row[i : i + 3] == "..." and i + 2 < 7
            )
            print("Before", blocked, view["items"][1]["map"])
            rev = await call(
                "component_edit",
                parent=rev,
                part=dict(id=part, at=[x, 1, -5]),
                key="movebench",
            )
            await call("build_compile", revision=rev)
            report = await call("check_geometry", revision=rev)
            print("After", report)
            assert report["passed"]


if __name__ == "__main__":
    asyncio.run(main())
