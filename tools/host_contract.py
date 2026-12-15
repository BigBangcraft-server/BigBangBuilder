"""Linux-only offline host test. No model requests, game processes or user profiles."""

import argparse
import asyncio
import hashlib
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = "bigbangbuilder"
PROJECT = "Atelier"
BASE = Path(__file__).resolve().parents[1]


def run(*cmd, **kw):
    return subprocess.run(
        cmd, text=True, capture_output=True, check=True, timeout=30, **kw
    ).stdout.strip()


@contextmanager
def codex_client(exe):
    p = subprocess.Popen(
        [exe, "app-server", "--listen", "stdio://"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    ids = itertools.count()

    def rpc(method, params=None, notify=False):
        msg = {"method": method}
        if params is not None:
            msg["params"] = params
        if not notify:
            msg["id"] = next(ids)
        p.stdin.write(json.dumps(msg) + "\n")
        p.stdin.flush()
        if notify:
            return
        for line in p.stdout:
            obj = json.loads(line)
            if "method" in obj:
                if "id" in obj:
                    raise RuntimeError("Unexpected server request: " + obj["method"])
                continue
            if obj["id"] != msg["id"] or "error" in obj:
                raise RuntimeError(str(obj)[:350])
            return obj["result"]
        raise EOFError(method)

    try:
        rpc(
            "initialize",
            {
                "clientInfo": {"name": "bbb_contract", "version": "1.0.0"},
                "capabilities": {"experimentalApi": True},
            },
        )
        rpc("initialized", notify=True)
        # The tool API needs a session ID. Never send a turn or a prompt.
        tid = rpc(
            "thread/start",
            {
                "ephemeral": True,
                "cwd": os.getcwd(),
                "approvalPolicy": "never",
                "sandbox": "read-only",
            },
        )["thread"]["id"]
        ls = rpc("mcpServerStatus/list", {"threadId": tid, "serverName": SERVER})
        tools = next(s["tools"] for s in ls["data"] if s["name"] == SERVER)

        def call(tool, *, failure=None, **kw):
            result = rpc(
                "mcpServer/tool/call",
                {
                    "threadId": tid,
                    "server": SERVER,
                    "tool": tool,
                    "arguments": dict(project=PROJECT, **kw),
                },
            )
            text = result["content"][0]["text"]
            if failure:
                assert result.get("isError") and failure in text, text[:240]
                return
            assert not result.get("isError"), text[:240]
            return json.loads(text)

        yield call, tools
    finally:
        p.stdin.close()
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            p.terminate()
            p.wait(timeout=3)


@asynccontextmanager
async def session(command, args, env=None):
    cfg = StdioServerParameters(
        command=command, args=args, env={**os.environ, **(env or {})}
    )
    async with stdio_client(cfg) as streams, ClientSession(*streams) as client:
        await client.initialize()
        yield client


async def tool(session, name, **params):
    res = await session.call_tool(name, dict(project=PROJECT, **params))
    assert not res.isError, res.content[:1]
    return json.loads(res.content[0].text)


async def claude_handoff(exe, profile, version):
    """Use only CLI control frames. Two ordered lifecycle hooks call MCP directly."""
    events = {"PreModelSwitch": "project_open", "PostModelSwitch": "project_resume"}
    hooks = {
        event: [
            {
                "hooks": [
                    {
                        "type": "mcp_tool",
                        "server": SERVER,
                        "tool": name,
                        "input": {"project": PROJECT},
                    }
                ]
            }
        ]
        for event, name in events.items()
    }
    cli = await asyncio.create_subprocess_exec(
        exe,
        "-p",
        "--no-session-persistence",
        "--verbose",
        "--include-hook-events",
        "--input-format",
        "stream-json",
        "--output-format",
        "stream-json",
        "--settings",
        json.dumps({"hooks": hooks}),
        "--strict-mcp-config",
        "--mcp-config",
        json.dumps({"mcpServers": {SERVER: profile}}),
        "--tools",
        "",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        limit=4 * 1024 * 1024,
    )
    received = {}
    sequence = itertools.count()

    async def request(subtype, **args):
        rid = str(next(sequence))
        frame = {
            "type": "control_request",
            "request_id": rid,
            "request": {"subtype": subtype, **args},
        }
        cli.stdin.write(json.dumps(frame).encode() + b"\n")
        await cli.stdin.drain()
        while line := await cli.stdout.readline():
            message = json.loads(line)
            if message["type"] == "control_response":
                response = message["response"]
                assert (
                    response["request_id"] == rid and response["subtype"] == "success"
                )
                return response.get("response", {})
            assert message["type"] == "system", message["type"]
            if (
                message.get("subtype") == "hook_response"
                and message["hook_event"] in events
            ):
                assert message["outcome"] == "success" and message["exit_code"] == 0
                tool_name = events[message["hook_event"]]
                assert tool_name not in received
                received[tool_name] = json.loads(message["stdout"])
        raise EOFError(subtype)

    try:
        async with asyncio.timeout(35):
            await request("initialize")
            while True:
                servers = (await request("mcp_status"))["mcpServers"]
                host = next((s for s in servers if s["name"] == SERVER), None)
                if host and host["status"] == "connected":
                    assert host["serverInfo"]["version"] == version
                    break
                await asyncio.sleep(0.1)
            # A session-local settings event exercises the host without sending a prompt.
            await request("set_model", model="sonnet")
            # PostModelSwitch can finish after the control response. Poll only
            # status so the original tool invocation is never repeated.
            while len(received) < len(events):
                await asyncio.sleep(0.1)
                await request("mcp_status")
            assert list(received) == list(events.values()), list(received)
            cli.stdin.close()
            assert await cli.wait() == 0
    finally:
        if cli.returncode is None:
            cli.kill()
            await cli.wait()
    opened = received["project_open"]
    handoff = received["project_resume"]
    assert (
        opened["project"] == PROJECT and opened["latest"]["id"] == handoff["revision"]
    )
    assert not handoff["jobs"]
    return handoff


async def exercise(prefix, codex, claude):
    def profile(kind):
        raw = run(
            sys.executable, str(BASE / "bbbctl.py"), "--prefix", prefix, "setup", kind
        )
        # The CLI emits literal Unicode in TOML and escaped Unicode in JSON.
        source = json.dumps(
            str(Path(prefix) / "projects"), ensure_ascii=kind != "codex"
        )
        assert raw.count(source) == 1
        # Use an ephemeral project store even if the candidate holds user projects.
        return raw.replace(
            source, json.dumps(str(Path.cwd() / "projects"), ensure_ascii=False)
        )

    Path(os.environ["CODEX_HOME"], "config.toml").write_text(profile("codex"))
    other = json.loads(profile("claude"))["mcpServers"][SERVER]
    generic = json.loads(profile("generic"))["mcpServers"][SERVER]
    os.environ.pop("BBB_JAR")  # Clients must use the catalogue in their profiles.
    assert other["env"]["BBB_CLIENT"] != generic["env"]["BBB_CLIENT"]
    run(claude, "mcp", "add-json", "-s", "local", SERVER, "-", input=json.dumps(other))
    health = run(claude, "mcp", "get", SERVER)
    assert "Connected" in health and "BBB_CLIENT=claude" in health, health[:200]
    design = {
        "origin": [0, 0, 0],
        "size": [9, 5, 9],
        "parts": [
            {"id": "arch", "kind": "box", "to": [1, 0, 1], "block": "stone"},
            {
                "id": "roof",
                "kind": "box",
                "at": [0, 1, 0],
                "to": [1, 0, 1],
                "block": "bricks",
                "uses": ["arch"],
            },
            {
                "id": "well",
                "kind": "box",
                "at": [4, 0, 4],
                "to": [0, 0, 0],
                "block": "stone",
            },
        ],
    }
    with codex_client(codex) as (call, tools):
        assert not call("project_open")["latest"]
        assert call("project_resume")["revision"] == 0
        assert call("brief_set", parent=0, key="create", design=design) == 1
        call("job_submit", revision=1, key="private", action="build", args={})
        for _ in range(150):
            state = call("job_status", key="private")["state"]
            if state not in ("queued", "running"):
                break
            await asyncio.sleep(0.1)
        assert state == "done", call("job_status", key="private")
        assert call("check_geometry", revision=1)["passed"]
        call(
            "inspection_record",
            revision=1,
            items=["part/arch"],
            status="blocked",
            reason="fixture",
            views=[],
        )
        # Claude Code's own local reader must load the exact source created by Codex.
        path = Path(call("project_status", revision=1)["path"])
        assert path.resolve().is_relative_to(Path.cwd() / "projects")
        async with session(claude, ["mcp", "serve"]) as reader:
            result = await reader.call_tool("Read", {"file_path": str(path)})
            assert not result.isError
            content = json.loads(result.content[0].text)["file"]["content"]
            assert json.loads(content) == design
        # Verify the CLI's result against independent native and SDK sessions.
        async with session(**other) as peer:
            caps = await peer.call_tool("builder_capabilities", {})
            version = json.loads(caps.content[0].text)["version"]
        resumed = await claude_handoff(claude, other, version)
        async with session(**other) as peer, session(**generic) as text:
            for client in (peer, text):
                assert {t.name for t in (await client.list_tools()).tools} == set(tools)
                assert (await tool(client, "project_open"))["latest"]["id"] == 1
            info = await tool(peer, "project_resume")
            assert info == resumed
            assert info["jobs"] == [] and info["revision"] == 1
            assert (
                info["blocked_count"] == 1
                and info["next_action"]["focus"] == "part/well"
            )
            denial = await peer.call_tool(
                "job_status", {"project": PROJECT, "key": "private"}
            )
            assert denial.isError and "Unknown private job" in denial.content[0].text
            page = await tool(
                text, "project_page", revision=1, group="components", limit=2
            )
            assert page["next"]
            last = await tool(
                text,
                "project_page",
                revision=1,
                group="components",
                cursor=page["next"],
            )
            assert last["items"][0]["id"] == "well"
            assert (
                await tool(
                    text,
                    "component_edit",
                    parent=1,
                    key="edit",
                    part={"id": "well", "block": "granite"},
                )
                == 2
            )
            await tool(text, "build_compile", revision=2)
            section = await tool(
                text, "spatial_section", revision=2, low=[4, 0, 4], high=[4, 1, 4]
            )
            assert section["items"][0]["first_hit"][0][3] == "minecraft:granite"
        call(
            "component_edit",
            parent=1,
            key="late",
            part={"id": "well", "block": "stone"},
            failure="REVISION_CONFLICT",
        )
        info = call("project_resume")
        assert info["revision"] == 2 and info["blocked_count"] == 1
        assert call("schem_readback", revision=2)["blocks"] == 9
        latest = await claude_handoff(claude, other, version)
        assert latest["revision"] == 2 and latest["blocked_count"] == 1
        assert (
            latest["blocked"]
            == info["blocked"]
            == [{"item": "part/arch", "reason": "fixture", "inherited_from": 1}]
        )
        assert latest["changed"] == ["well"]
    return {
        "codex": run(codex, "--version"),
        "claude": run(claude, "--version"),
        "tools": len(tools),
        "native_codex": [
            "create",
            "build",
            "geometry",
            "inspection",
            "stale_rejected",
            "resume",
            "readback",
        ],
        "server_version": version,
        "native_claude": [
            "stdio_connected",
            "read_codex_design",
            "project_open",
            "project_resume",
        ],
        "claude_handoffs": [resumed, latest],
        "source_sha256": hashlib.sha256(content.encode()).hexdigest(),
        "claude_profile_sdk": ["resume", "queue_private", "independent_focus"],
        "text_sdk": ["pagination", "edit", "granite_section"],
        "revision": 2,
        "blocks": 9,
        "network": False,
        "model_turns": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", required=True, type=Path)
    parser.add_argument("--jar", required=True, type=Path)
    parser.add_argument("--codex", default="codex")
    parser.add_argument("--claude", default="claude")
    args = parser.parse_args()
    prefix = args.prefix.resolve(strict=True)
    if not (prefix / "active").is_file() or not __debug__:
        parser.error("Provide an installed candidate and use Python without -O")
    binaries = [shutil.which(name) for name in ("bwrap", args.codex, args.claude)]
    if not all(binaries):
        parser.error("Requires bwrap, Codex CLI and Claude Code")
    with tempfile.TemporaryDirectory(prefix="bbb-host-") as root:
        lab = Path(root)
        for name in ("home", "codex", "work", "claude"):
            (lab / name).mkdir()
        env = {
            "PATH": os.defpath,
            "BBB_JAR": str(args.jar.expanduser().resolve(strict=True)),
            "HOME": str(lab / "home"),
            "CODEX_HOME": str(lab / "codex"),
            "CLAUDE_CONFIG_DIR": str(lab / "claude"),
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "DISABLE_AUTOUPDATER": "1",
            "LC_ALL": "C.UTF-8",
        }
        # The inner routine is never executed by this entry point outside bwrap.
        cmd = [
            binaries[0],
            "--unshare-net",
            "--unshare-pid",
            "--die-with-parent",
            "--ro-bind",
            "/",
            "/",
            "--dev",
            "/dev",
            "--proc",
            "/proc",
            "--tmpfs",
            "/tmp",
            "--bind",
            root,
            root,
            "--chdir",
            str(lab / "work"),
            sys.executable,
            "-B",
            "-c",
            "import sys;sys.path.insert(0,sys.argv[1]);from host_contract import asyncio,exercise,json;print(json.dumps(asyncio.run(exercise(*sys.argv[2:]))))",
            str(Path(__file__).resolve().parent),
            str(prefix),
            *map(os.path.abspath, binaries[1:]),
        ]
        subprocess.run(cmd, env=env, check=True, timeout=120)


if __name__ == "__main__":
    main()
