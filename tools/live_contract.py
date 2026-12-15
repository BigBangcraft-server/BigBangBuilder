"""Exercise real adapters via stdio with test-only enrollments in a temporary directory."""

import asyncio
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run(fabric, paper, project):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        configs = {}
        for name, path in [("studio", fabric), ("paper-lab", paper)]:
            configs[name] = dict(
                folder=str(Path(path).resolve()), server=name, mode="lab"
            )
        (root / "destinations.json").write_text(json.dumps(configs))
        shutil.copytree(project, root / "projects" / "CentroP03")
        async with stdio_client(
            StdioServerParameters(
                command=str(Path("bigbangbuilder").resolve()),
                env={**os.environ, "BBB_HOME": str(root / "projects")},
            )
        ) as (rd, wr):
            async with ClientSession(rd, wr) as client:
                await client.initialize()

                async def call(name, **args):
                    res = await client.call_tool(name, args)
                    assert not res.isError, res.content
                    return json.loads(res.content[0].text)

                report = {}
                for name in configs:
                    center = dict(project="CentroP03", revision=5)
                    x = 30 if name == "studio" else 0
                    section = await call(
                        "spatial_section", **center, low=[-4, 0, 4], high=[4, 2, 4]
                    )
                    assert section["items"][0]["map"] == "##.....##"
                    info = await call("palette_resolve", **center, destination=name)
                    assert not info["pending"]
                    dims = await call(
                        "schem_readback", **center, variant=info["variant"]
                    )
                    assert dims["blocks"] == 2133
                    changes = await call(
                        "variant_changes", project="CentroP03", variant=info["variant"]
                    )
                    result = await call(
                        "lab_walk",
                        destination=name,
                        points=[
                            [x + 0.5, 70, 0.5],
                            [x + 0.5, 70, 1.5],
                            [x + 0.5, 70, 2.5],
                        ],
                    )
                    assert result["passed"]
                    report[name] = dict(
                        map=section["items"][0]["map"],
                        version=info["version"],
                        changes=len(changes["items"]),
                        walk=result,
                        readback=dims,
                    )
                print(json.dumps(report))


if __name__ == "__main__":
    asyncio.run(run(*sys.argv[1:]))
