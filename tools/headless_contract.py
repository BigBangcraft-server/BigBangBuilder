"""Real stdio session in an isolated headless container using declarative components only."""

import asyncio, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bbb import codec, runtime
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check(image):
    cli = runtime.docker_local()
    command = StdioServerParameters(
        command=cli[0],
        args=[
            *cli[1:],
            "run",
            "--rm",
            "-i",
            "--read-only",
            "--network=none",
            "--pull=never",
            "--security-opt=no-new-privileges",
            "--cap-drop=ALL",
            "--user=65534:65534",
            "--tmpfs=/tmp:rw,nosuid,nodev,noexec,size=256m,mode=1777",
            "--tmpfs=/data:rw,nosuid,nodev,noexec,size=128m,mode=1777",
            "--mount",
            f"type=bind,source={codec.JAR.resolve(strict=True)},target=/assets/client.jar,readonly",
            image,
        ],
    )
    async with stdio_client(command) as (rd, wr), ClientSession(rd, wr) as s:
        await s.initialize()

        async def call(name, **kw):
            res = await s.call_tool(name, kw)
            assert not res.isError, res.content[:1]
            return json.loads(res.content[0].text)

        tools = await s.list_tools()
        caps = await call("builder_capabilities")
        assert not caps["runtime"]["local_bridge"]
        assert caps["runtime"]["sdk_backend"] == "unavailable"
        project = "Headless"
        r = await call(
            "brief_set",
            project=project,
            parent=0,
            key="base",
            design=dict(
                origin=[0, 0, 0],
                size=[7, 6, 7],
                parts=[
                    dict(
                        id="room",
                        kind="native",
                        ops=[
                            [0, 0, 0, 0, 6, 0, 6, "stone", 0],
                            [1, 3, 1, 3, 2, 4, 2, "bricks", 1],
                        ],
                    )
                ],
            ),
        )
        build = await call("build_compile", project=project, revision=r)
        assert build["blocks"] > 49
        view = await s.call_tool(
            "render_views", dict(project=project, revision=r, res=150, level=2)
        )
        assert not view.isError and any(x.type == "image" for x in view.content), (
            view.content[:1]
        )
        package = await call("package_export", project=project, revision=r)
        assert package["blocks"] == build["blocks"]
        denied = await s.call_tool(
            "script_register", dict(project=project, source="raise ValueError()")
        )
        assert denied.isError
        return dict(
            tools=len(tools.tools),
            blocks=build["blocks"],
            render=True,
            regions=package["regions"],
            scripts_denied=True,
            local_bridge=caps["runtime"]["local_bridge"],
            protocol=caps["protocol"],
        )


if __name__ == "__main__":
    print(json.dumps(asyncio.run(check(sys.argv[1]))))
