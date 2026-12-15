[Home](../../README.md) · [Português](../pt-BR/setup.md)

# Getting started on Linux

This repository includes the engine, Java adapters and build generators. Visit the [**gallery**](gallery.md) for ready-to-use downloads. Supply your own local game installation to compile the examples.

## Requirements by task

| Task | What you need |
| --- | --- |
| Inspect the images and plans | Any browser |
| Place a schematic | Compatible Java world and schematic editor |
| Rebuild via MCP | Tested on Ubuntu 24.04.5 LTS x86-64, Python 3.12, venv, bubblewrap with user namespaces and a local 1.21.1 client JAR |
| Build the native core from source | C++17, OpenMP, Make |
| Test in game | Fabric 1.21.1 with Java 21 and Fabric API, or Paper 26.3 with Java 25. The lab also needs a compatible client. |

## 1 · Build from source

Install Git, Python 3.12 with venv, Make, g++, OpenMP, bubblewrap and libseccomp. Procedural generation uses system Python and requires user namespaces. Set `BBB_JAR` to your absolute vanilla 1.21.1 client path before testing. Run the commands in the same shell.

```bash
git clone https://github.com/BigBangcraft-server/BigBangBuilder.git
cd BigBangBuilder
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -c constraints.txt pytest
export BBB_JAR="$HOME/Documents/curseforge/minecraft/Install/versions/1.21.1/1.21.1.jar"
test -r "$BBB_JAR" && make test test-contract
```

Make builds `build/voxel` and `build/view`, runs pytest and exercises three local MCP clients. Look for the test summary and a JSON report with 78 tools. If isolation fails, check the host namespace policy before running generators.

## 2 · Generate local profiles

Use a fresh output directory. This writes files under `local/profiles` and leaves client settings alone. Regenerate the profiles if you move your checkout.

```bash
mkdir -p local/profiles
for client in codex claude generic
do
  ext=json
  if [ "$client" = codex ]; then ext=toml; fi
  .venv/bin/python bbbctl.py --prefix "$PWD/local" setup "$client" --jar "$BBB_JAR" --output "$PWD/local/profiles/$client.$ext"
done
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

## 4 · Rebuild the Pokémon Center

The [reproduction script](../../showcase/rebuild.py) starts the process named in the profile. Use only the local JSON you just inspected. It opens a new project, checks paths, compiles the build, reads back the schematic and renders two views. It runs without connecting to a world.

```bash
.venv/bin/python -I showcase/rebuild.py "$PWD/local/profiles/generic.json" center
```

Look for `9791` blocks and `"matches": true` for the Center. Replace `center` with `castle`, `village`, `house` or `ridge` to exercise the other generators. The output includes the file path. The SHA-256 comparison uses the Base column in the gallery. A server-specific conversion can have a different hash.

## 5 · Build the optional adapters

- `make fabric` uses JDK 21 at `BBB_JAVA21` and writes the mod under `bridge/build/libs/`.
- `make paper` uses JDK 25 at `BBB_JAVA25` and writes the plugin under `paper/build/libs/`.
- `make studio` builds the test inspector at `studio/build/inspector.jar`. Point `BBB_INSTALL` at a local installation containing `versions/26.3`, `assets` and `libraries`.
- `make dist` runs the tests and all three builds, then writes the candidate ZIP and checksums under `dist/`.

Gradle may download dependencies on first use. Read the [server guide](servers.md) before connecting a world. The repository also includes research and acceptance scripts that require private test worlds and historical RC artifacts. Their recorded hashes correspond to the original packages. Use section 4 to reproduce gallery builds from a fresh checkout.

---

[Setup](setup.md) · [Workshop](workshop.md) · [Gallery](gallery.md) · [Valdória](city.md) · [Servers](servers.md) · [MCP](mcp.md) · [Verification](checks.md)
