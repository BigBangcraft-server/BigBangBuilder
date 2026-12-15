"""Test 3 isolated stdio clients without invoking any language model."""

import asyncio
import base64
import hashlib
import json
import os
import sys
import tempfile
import time
import tomllib
from contextlib import AsyncExitStack
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run(root, configs, mode="sdk"):
    async with AsyncExitStack() as stack:

        async def connect(config):
            rd, wr = await stack.enter_async_context(
                stdio_client(
                    StdioServerParameters(
                        command=config["command"],
                        args=config.get("args", []),
                        env={**os.environ, **config.get("env", {}), "BBB_HOME": root},
                    )
                )
            )
            c = await stack.enter_async_context(ClientSession(rd, wr))
            init = await c.initialize()
            caps = await c.call_tool("builder_capabilities", {})
            assert not caps.isError and init.serverInfo.name == "BigBangBuilder"
            assert init.serverInfo.version == json.loads(caps.content[0].text)["version"]
            return c

        a, b, c = [await connect(cfg) for cfg in configs]
        timings = []

        async def call(client, tool, fail=False, **kw):
            t = time.perf_counter()
            res = await client.call_tool(tool, dict(project="Sharing", **kw))
            assert bool(res.isError) == fail and all(
                x.type == "text" for x in res.content
            ), res.content[:1]
            text = res.content[0].text
            timings.append(
                {
                    "tool": tool,
                    "seconds": time.perf_counter() - t,
                    "size": len(text.encode()),
                }
            )
            if not fail:
                return json.loads(text)

        tools = [t.name for t in (await c.list_tools()).tools]
        assert {
            "builder_capabilities",
            "spatial_section",
            "palette_resolve",
            "lab_validate",
        } <= set(tools)
        await call(a, "project_open")
        empty = await call(a, "project_resume")
        assert empty["revision"] == 0 and empty["next_action"]["tool"] == "brief_set"
        rev = await call(
            a,
            "brief_set",
            parent=0,
            key="init",
            design={
                "origin": [0, 0, 0],
                "size": [9, 5, 9],
                "parts": [
                    {"id": "lot", "kind": "box", "block": "stone", "to": [3, 0, 3]}
                ],
            },
        )
        await call(
            a, "job_submit", revision=rev, key="private", action="build", args={}
        )
        for _ in range(300):
            status = await call(a, "job_status", key="private")
            if status["state"] in ("done", "failed"):
                break
            await asyncio.sleep(0.1)
        assert status["state"] == "done", status
        other = await call(b, "project_open")
        assert "jobs" not in other and other["latest"]["id"] == rev
        await call(b, "job_status", key="private", fail=True)
        r = await call(
            b,
            "component_edit",
            parent=rev,
            part={"id": "lot", "block": "granite"},
            key="edit",
        )
        await call(
            a,
            "component_edit",
            parent=rev,
            part={"id": "lot", "block": "stone"},
            key="stale",
            fail=True,
        )
        assert (await call(a, "project_open"))["latest"]["id"] == r
        await call(c, "build_compile", revision=r)
        section = await call(
            c, "spatial_section", revision=r, low=[0, 0, 0], high=[4, 1, 0]
        )
        assert section["items"][0]["first_hit"][0][3] == "minecraft:granite"
        if mode != "sdk":
            info = await a.call_tool("builder_capabilities", {})
            assert not info.isError
            runtime = json.loads(info.content[0].text)["runtime"]
            assert runtime["voxel"] and runtime["renderer"] and runtime["declarative"]
            isolation_checked = False
            if runtime["sdk_backend"] == "unavailable":
                blocked = await a.call_tool(
                    "script_register",
                    {"project": "Sharing", "source": "scene.bounds([0,0,0],[1,1,1])"},
                )
                assert (
                    blocked.isError
                    and "No verified isolation backend" in blocked.content[0].text
                )
                isolation_checked = True
            check = await call(c, "schem_readback", revision=r)
            assert (
                check["blocks"] == 16
                and check["palette"] == 1
                and check["size"] == [9, 5, 9]
            ), check
            exported = await c.call_tool(
                "schem_export", {"project": "Sharing", "revision": r}
            )
            assert not exported.isError
            path = Path(exported.content[0].text)
            assert (
                path.resolve().is_relative_to(Path(root).resolve()) and path.is_file()
            )
            assert (await call(a, "project_resume"))["revision"] == r
            views = {}
            picks = {}
            for level in [1] if mode == "fixture" else [1, 2]:
                reply = await a.call_tool(
                    "render_views",
                    {"project": "Sharing", "revision": r, "res": 128, "level": level},
                )
                assert not reply.isError, reply.content[:1]
                png = base64.b64decode(
                    next(x.data for x in reply.content if x.type == "image"),
                    validate=True,
                )
                assert png[:8] == bytes.fromhex("89504e470d0a1a0a") and png[
                    16:24
                ] == bytes.fromhex("0000008000000080")
                views[level] = hashlib.sha256(png).hexdigest()
                receipt = json.loads(
                    next(x.text for x in reply.content if x.type == "text")
                )
                assert receipt["hashes"][".png"] == views[level]
                pick = await call(
                    b,
                    "inspect_pixel",
                    revision=r,
                    view_id=receipt["id"],
                    x=16,
                    y=16,
                    crop=[48, 48, 32, 32],
                    display=[32, 32],
                )
                assert (
                    pick["state"] == "minecraft:granite" and pick["component"] == "lot"
                )
                assert pick["face"] == "up" and pick["source_pixel"] == [64, 64]
                picks[level] = [pick["face"], pick["xyz"]]
            assert len(set(views.values())) == len(views)
            print(
                json.dumps(
                    {
                        "tools": len(tools),
                        "revision": r,
                        "queue_private": True,
                        "stale_rejected": True,
                        "text_client": True,
                        "blocks": check["blocks"],
                        "render_sha256": views,
                        "cross_client_pick": picks,
                        "assets": mode,
                        "sdk_refusal_checked": isolation_checked,
                        "bridge_available": runtime["local_bridge"],
                    }
                )
            )
            return
        candidate = await call(
            a,
            "script_register",
            source="""scene.bounds([-3,0,-3],[7,10,7])
scene.part("tower")
scene.revolve(0,0,[(2,0),(1,params["h"])],"bricks",1)""",
            params={"h": 4},
        )
        model = await call(c, "design_validate", proposal=candidate["id"])
        assert model["blocks"] > 0
        r = await call(
            b, "proposal_select", parent=r, proposal=candidate["id"], key="promote"
        )
        await call(c, "build_compile", revision=r)
        assert (await call(a, "project_resume"))["revision"] == r
        export = await call(c, "package_export", revision=r)
        assert Path(export["package"]).is_file() and export["blocks"] == model["blocks"]
        assert (await call(b, "quality_report", revision=r))["needs_human_calibration"]
        image = await a.call_tool(
            "render_views",
            {"project": "Sharing", "revision": r, "res": 128, "level": 1},
        )
        assert not image.isError and any(x.type == "image" for x in image.content), (
            image.content[:1]
        )
        print(
            json.dumps(
                {
                    "tools": len(tools),
                    "revision": r,
                    "queue_private": True,
                    "stale_rejected": True,
                    "text_client": True,
                    "rendered": True,
                    "calls": timings,
                }
            )
        )


if __name__ == "__main__":
    base = {"command": str(Path("bigbangbuilder").resolve())}
    configs = [
        {**base, "env": {"BBB_CLIENT": name}} for name in ["codex", "claude", "generic"]
    ]
    mode = "sdk"
    if len(sys.argv) == 5 and sys.argv[1] in ("fixture", "minecraft"):
        mode = sys.argv[1]
        configs = [
            tomllib.loads(Path(sys.argv[2]).read_text())["mcp_servers"][
                "bigbangbuilder"
            ]
        ]
        configs.extend(
            json.loads(Path(arg).read_text())["mcpServers"]["bigbangbuilder"]
            for arg in sys.argv[3:]
        )
    elif len(sys.argv) == 3:
        configs[0] = tomllib.loads(Path(sys.argv[1]).read_text())["mcp_servers"][
            "bigbangbuilder"
        ]
        claude = json.loads(Path(sys.argv[2]).read_text())
        configs[1] = (
            claude["projects"][os.getcwd()] if "projects" in claude else claude
        )["mcpServers"]["bigbangbuilder"]
        configs[2] = {
            **configs[1],
            "env": {**configs[1].get("env", {}), "BBB_CLIENT": "generic"},
        }
    with tempfile.TemporaryDirectory() as root:
        asyncio.run(run(root, configs, mode))
