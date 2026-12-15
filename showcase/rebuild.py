"""Build a bundled design via a local MCP profile. Never connect to a world."""

import argparse
import asyncio
import hashlib
import json
import secrets
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent


async def run(profile, building):
    cfg = json.loads(profile.read_bytes())["mcpServers"]["bigbangbuilder"]
    project = "Demo" + secrets.token_hex(6)
    center = building == "center"
    source = HERE / "generators" / ("center.py" if center else "interiors.py")
    params = {"tower": 22, "courtyard": True} if center else {"style": building}
    reference = json.loads((HERE / "index.json").read_bytes())["base"]["builds"][
        building
    ]
    async with (
        stdio_client(StdioServerParameters(**cfg)) as (r, w),
        ClientSession(r, w) as client,
    ):
        await client.initialize()

        async def invoke(name, **args):
            result = await client.call_tool(name, {"project": project, **args})
            if result.isError:
                raise RuntimeError(result.content[0].text)
            return result.content[0].text

        async def call(name, **args):
            return json.loads(await invoke(name, **args))

        if (await call("project_open"))["latest"]:
            raise RuntimeError("Expected a new project")
        idea = await call(
            "script_register",
            source=source.read_text(encoding="utf-8"),
            params=params,
            seed=0 if center else 42,
        )
        model = await call("design_validate", proposal=idea["id"])
        if not all(model["paths"].values()):
            raise RuntimeError(model["paths"])
        rev = await call("proposal_select", parent=0, key="first", proposal=idea["id"])
        await call("build_compile", revision=rev)
        check = await call("check_geometry", revision=rev)
        if not check["passed"]:
            raise RuntimeError(check["issues"])
        report = await call("schem_readback", revision=rev)
        for level in [1, 2]:
            await invoke(
                "render_views", revision=rev, az=29, el=12, res=640, level=level
            )
        path = Path(await invoke("schem_export", revision=rev)).resolve(strict=True)
        if not path.is_relative_to(Path(cfg["env"]["BBB_HOME"]).resolve() / project):
            raise RuntimeError("Unexpected project path")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        print(
            json.dumps(
                {
                    "project": project,
                    "revision": rev,
                    "file": str(path),
                    "sha256": digest,
                    "routes": check["routes"],
                    "blocks": report["blocks"],
                    "matches": reference["sha256"] == digest,
                },
                indent=2,
            )
        )
        if report["blocks"] != reference["blocks"] or reference["sha256"] != digest:
            raise SystemExit("The reference differs. Inspect the exported file.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("profile", type=Path, help="Trusted local generic JSON profile")
    cli.add_argument(
        "building", choices=["center", "castle", "house", "village", "ridge"]
    )
    args = cli.parse_args()
    asyncio.run(run(args.profile, args.building))
