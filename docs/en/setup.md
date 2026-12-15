[Home](../../README.md) · [Português](../pt-BR/setup.md)

# Getting started on Linux

If you only want the builds, go straight to the [**gallery**](gallery.md). The files here include guides, reference images and schematics. Rebuilding from a design requires a separate BigBangBuilder 1.0.0-rc1 installation. This documentation repository does not ship the engine, Minecraft client, server or private test worlds.

## Requirements by task

| Task | What you need |
| --- | --- |
| Inspect the images and plans | Any browser |
| Place a schematic | Compatible Java world and schematic editor |
| Rebuild via MCP | Tested on Ubuntu 24.04.5 LTS x86-64, Python 3.12, venv, bubblewrap with user namespaces and a local 1.21.1 client JAR |
| Build the native core from source | C++17, OpenMP, Make |
| Test in game | Fabric 1.21.1 with Java 21 and Fabric API, or Paper 26.3 with Java 25. The lab also needs a compatible client. |

## 1 · Install the local candidate

If BigBangBuilder is already installed, skip to step 2. The following commands use the Linux offline installer prepared alongside the RC. Run them in the directory containing the trusted installer and its checksum. Replace the catalog path with your own.

```bash
app=BigBangBuilder-1.0.0-rc1-linux-x64-offline.pyz
prefix="$HOME/BigBangBuilder-Linux"
jar="$HOME/Documents/curseforge/minecraft/Install/versions/1.21.1/1.21.1.jar"
sha256sum -c BigBangBuilder-1.0.0-rc1-linux-x64-offline.sha256
python3.12 -I "$app" verificar
python3.12 -I "$app" instalar --prefix "$prefix" --jar "$jar"
python3.12 -I "$app" diagnostico --prefix "$prefix" --jar "$jar"
```

The offline installer carries 32 Python packages. Keep the client JAR accessible for block names and render textures. The separate Paper palette is resolved against the destination. Confirm that the environment, voxel engine, renderer and Minecraft catalog are detected. A reported sandbox candidate still needs an execution test.

## 2 · Generate profiles

```bash
profiles="$prefix/profiles"
python3.12 -I "$app" perfis --prefix "$prefix" --jar "$jar" --saida "$profiles"
```

Use a new output folder. On an existing installation with only `bbbctl.py` available, the equivalent command for one profile is

```bash
python3.12 /path/to/bbbctl.py --prefix "$prefix" setup generic --jar "$jar" --output /path/to/new-generic.json
```

| Client | Profile | How to connect |
| --- | --- | --- |
| Codex | `codex.toml` | Merge the `mcp_servers.bigbangbuilder` table and its environment into your active config. Check with `codex mcp get bigbangbuilder`. |
| Claude Code | `claude.json` | Register the `mcpServers.bigbangbuilder` entry for the intended project. Check with `claude mcp get bigbangbuilder`. |
| Other MCP clients | `generic.json` | Use stdio with the exact `command`, `args` and `env`. |

Preserve other entries and restart your client session. Keep `BBB_HOME` identical if the clients share a project. Give each client a different stable `BBB_CLIENT`. Use absolute paths. Profiles can start processes, so inspect them before import. Keep personal profiles out of version control.

## 3 · Verify the installation

Open a fresh session and ask your client to run this test.

> Use BigBangBuilder. Open an empty project called GateDemo. Read builder_capabilities and report the version, catalog and SDK availability. Follow the declarative gate example in the workshop, compile its revision and read the resulting file. Work offline.

Follow the [workshop](workshop.md) for the full exercise. The Center used during validation is available as a [base schematic](../../showcase/base/center.schem). You can download the finished builds without installing the RC.

If you do not have the RC, start with the gallery. The installer above is a local test artifact and is not included in this public repository.

---

[Setup](setup.md) · [Workshop](workshop.md) · [Gallery](gallery.md) · [Valdória](city.md) · [Servers](servers.md) · [MCP](mcp.md) · [Verification](checks.md)
