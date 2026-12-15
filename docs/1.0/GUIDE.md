# BigBangBuilder 1.0.0-rc1

Local architecture engine for Minecraft Java. MCP clients write procedural designs and review images. The engine stores immutable revisions, renders geometry and generates Sponge v2 schematics. Only explicitly paired local labs support test walks. Public servers and gameplay automation are outside this workflow.

## Install

Use Python 3.12 and a local Minecraft 1.21.1 installation for the base catalogue. Set BBB_JAR to the vanilla client JAR if it is elsewhere. On Linux, script generation also needs bubblewrap, user namespaces, system Python 3, and libseccomp. It fails closed without them. For a source checkout use [the build instructions](../../LOCAL.md). The following commands use the management script next to the extracted package. Keep that script in a stable location. Bootstrap and profiles leave existing editor settings untouched.

```bash
python3.12 bbbctl.py install /path/to/release.zip --sha256 EXPECTED_DIGEST
python3.12 bbbctl.py doctor
python3.12 bbbctl.py setup codex
python3.12 bbbctl.py setup claude
python3.12 bbbctl.py setup generic
```

Obtain the expected digest independently. For a custom install, use the same `--prefix PATH` before each subcommand. The package manager installs Python dependencies from the configured pip source. Use `PIP_NO_INDEX=1` with `PIP_FIND_LINKS` for a prepared offline wheel directory. Merge the generated settings with the desired MCP client and start a fresh session. All clients should point to the same projects folder and use different BBB_CLIENT values. For a source install, use the bigbangbuilder launcher. On Linux, keep the control spool private and local.

Use `update ARCHIVE --sha256 DIGEST` to install a new release in a sibling directory. Use `rollback` to switch back. Stop old sessions before switching versions. `uninstall` deactivates the installation, preserving files for recovery. Remove the client registration separately. Releases never overwrite existing projects. Confirm access to projects and backups before removing any retained files.

## Build a project through MCP

1. Query `builder_capabilities`, then `project_open`. In an existing project call `project_resume`. Read the current parent before writing. Choose distinct operation keys.
2. Register authorized images. Inspect them and record observations separately from assumptions. Do not claim visual review from a text-only client.
3. Submit the contents of `examples/centro.py` to `script_register` with params `{"tower":22,"courtyard":true}` and seed 0. The isolated process supplies scene, params, math and rng. Use `design_validate`, then `proposal_select` with parent 0 for a new project. The script returns operations through the SDK. Do not run examples directly as normal Python.
4. Use `build_compile`, `check_geometry`, then `render_views` with level 1 and 2. Use eye, az, el, fov and night for a perspective render. `inspect_pixel` uses the original view coordinates. `parameter_edit` regenerates the source with new parameters and preserves compatible block patches. Direct edits detach the generator to avoid accidental overwrite.
5. To use a real plot, select corners in the Overworld with `/bbb pos1`, `/bbb pos2` and `/bbb terreno salvar plot` with operator permissions. Copy the returned selection key into `selection_get`. Alternatively pass inclusive XYZ corners directly. Capture with `terrain_capture`, inspect `terrain_page`, compare `site_compare`, then use `site_adapt` with explicit support and earthwork limits. A site-bound revision must be regenerated from its source to change geometry. Recompile before any delivery.
6. For a city, create a separate master with `district_plan` and submit `job_submit` with action `districts`, the master revision, an empty args object and a stable key. Use `job_status` to check, cancel or resume. Use `district_page` to find individual projects. A city archive uses local tile coordinates plus the translations in its manifest. Use `region_compile` to access isolated regions even for much larger plans.
7. Use `package_export` for a bounded base design, `schem_export` for a tested variant. Read the intervention mask before manual paste. A conventional schematic editor does not apply Builder policies. Confirm target, registry, exact variant, paths and approval before using world_preview or world_apply. Reversal is a new preview. Follow [local policy](../../EXTERNAL.md).

## Compatibility

The RC targets Linux x86-64. Validate other platforms independently. CMake builds both native executables. The local game bridge still requires a verified Linux boot identifier and filesystem. The default script sandbox uses Linux isolation. A local Docker backend is optional. Night rendering and materials are approximations, especially chains, lamps, transparent models and custom packs. The game capture is authoritative for that destination. A level 2 view uses the local base assets. Set BBB_RESOURCE_PACKS to a path-separated list of trusted local ZIP packs for optional model and texture overrides. Reopen the client after changing resources.

Use `make test test-contract` to check contracts, `make paper fabric studio` for Java artifacts and `make dist` to package the RC locally. Keep Minecraft content and private worlds out of release archives.

## Revising districts and running the studies

Call `region_compile` to retrieve a child project. Edit and check that child. On the master, use `region_update` with the parent revision, tile indices i and j, the new child revision and a unique request key. Required roads, openings and dimensions are checked. Submit the districts job on the new master. The old package remains intact. For plans larger than 128 tiles per axis use individual regional exports instead of a single map or ZIP.

Use `examples/studies.py` with seed 42 and set the `style` parameter to `castle`, `village`, `house` or `ridge`. The castle also accepts tower `height`. Record path estimates, real game walks and human reviews separately.

## Package and feature matrix

| Package | Exercised locally | Outstanding |
|---|---|---|
| Main Linux x86-64 ZIP | Installer, stdio, SDK, renderer and local games | Only authorized local bridges can access a game |
| linux-arm64 | Geometry and both cameras under QEMU | Native installation and game |
| windows-x64 | Geometry, installation, three MCP profiles and two views under Wine 11 | Native Windows verification pending |
| macos-arm64 and macos-x64 | Cross-compiled and checked Mach-O format | Native execution |
| Linux x86-64 container | Declarative stdio MCP, rendering and export | Game bridge and scripts disabled |

Prefer the matching ZIP. On Windows use `py -3.12`. A platform mismatch requires a working local compiler and CMake. Check `builder_capabilities.runtime` after restarting the client. The uninstall command deactivates the installation and keeps releases and projects.

### Optional container profiles

For a local Linux Docker engine run `python tools/container.py sdk`. Set `BBB_SDK_IMAGE` in the MCP process to the complete trusted local sha256 image ID. Rebuild on SDK changes. The runtime rejects TCP endpoints, floating tags and mismatched SDK fingerprints. Execution does not pull images. Building may need the pinned base image from the Dockerfile.

On Linux prepare private wheels using `python -m pip wheel -r requirements.txt -c constraints.txt -w local/wheels`. Run `python tools/container.py service --wheels local/wheels` followed by `python tools/headless_contract.py FULL_ID`. This uses temporary storage and a read-only client JAR without network access. Keep Docker sockets outside the service.

### Delivery and review

- Inspect the geometry field in `build_compile` for reused and regenerated components and invalidated sectors. Ordered writes include air. Imports, components with over 100,000 writes and invalid caches are rebuilt. Compare the tower edit to a clean build with `PYTHONPATH=. python tools/geometry_contract.py`.
- Use `district_page` after compilation. Call `palette_resolve` on each pinned child revision, then `district_export` on the parent with the same destination. This offline step requires exactly one complete variant per child and a common catalog. The ZIP includes tile translations, source design, owner maps, substitutions and checksums. Honor keep masks and check site permissions before pasting.
- For the private studies2 and studies3 sets run `python tools/blind_study.py key.json --form survey.html`. Keep the key private. Evaluate real responses with `python tools/blind_study.py key.json --answers answers.json`. The optional `--estimates file.json` maps image SHA-256 to previously recorded estimates. Agreement stays unset when estimates are absent.

### Revalidate previews

New previews bind the local folder, dimension, project mode, regions and any previous receipt. Request another preview after a scope change or if the original was generated before this binding existed. Adding an operator approval can authorize the same preview. Changes to region rules require a fresh one. The engine also reads matching positions again before it starts writing. On a mismatch preserve the edit, use `region_reconcile` and continue with independent work. Edits during execution can still interrupt a later batch. Inspect the journal before resuming.

## Verify a local package

From a trusted unpacked copy, supply a matching host ZIP and a previously verified checksum.

```sh
python tools/install_contract.py --archive PACKAGE.zip --sha256 HASH --jar PATH/1.21.1.jar
```

This runs in a temporary directory. It installs the same RC twice, rejects an invalid checksum, rolls back and runs three MCP stdio profiles. It checks queue privacy, stale edits, schematic readback and two 128 × 128 renders. Finally it deactivates the service and verifies project retention. Omitting `--jar` selects a synthetic catalog and only the level 1 preview. No game or editor settings are needed. For offline pip installs set `PIP_NO_INDEX=1` and point `PIP_FIND_LINKS` at the local wheels for this host.

## Picking a block in a view

Use the ID from `render_views` and top-left pixel coordinates with `inspect_pixel`. For a cropped image, supply `crop=[left, top, width, height]` in source pixels. For a resized crop, also pass `display=[width,height]` excluding margins. Pixel (16,16) in the unscaled crop [48,48,32,32] maps to (64,64).

The centre ray reports an outward face, state, owning component, declared rooms and hierarchy. Level 2 keeps glass selectable. `behind` reports the next opaque surface, the background or the four-layer transparency limit. Level 1 treats volumes as opaque. Picking applies to the clipped base scene and checks the revision, assets, schematic, image, mask and depth map. Render again after updating the engine or assets. In-game screenshots lack the offline depth map.

## Resuming work in a second client

Run `python bbbctl.py setup codex --jar "/path/to/1.21.1.jar"` or substitute `claude` or `generic`. The profile pins the absolute path to the local catalogue. If you set `BBB_JAR` when generating the profile you can omit the flag. With neither, the process uses its default location. Keep profiles private because they contain machine paths. Regenerate after moving the JAR. Setup checks for block states and does not detect the game version.

1. Use `project_open` and `project_resume`. Confirm `revision` before editing. The `winner` field retains the release review selection, if any.
2. Treat `next_action` as guidance. It identifies a tool and may suggest a focus or reason. Read the tool schema, include project and revision, and provide a fresh operation key where needed. Checking your own active job takes priority. A suggestion never authorizes deployment.
3. For a building, use `coverage_page` to inspect all blockers. Suggested inspections skip dependencies of blocked parts that cannot proceed. For a city, `regions` reports compiled, pending and total areas. The current `blocked_count` includes all blockers. Up to 12 are shown. Page over the rest with `district_page`.
4. Compilation visits the remaining regions even after 32 failures. The last build progress retains the first 32 messages. Changes to a recorded regional schematic cause `REGION_CONFLICT`. Save the edit separately and reconcile the child revision before retrying. Once the cause is fixed, call `region_compile` for the affected tile and repeat district compilation to finish the ZIP. The `packaging` phase still indicates work in progress.

### Local application test

On Linux, use a Python environment with the project dependencies, bubblewrap and the Codex and Claude Code executables installed. Select a prefix installed from the same source revision.

```bash
python tools/host_contract.py --prefix "/path/to/install" --jar "/path/to/1.21.1.jar"
```

The test uses disposable directories, disables networking and sends no model prompts. Codex creates the design, records a blocker and tests a stale edit. Claude Code uses session-local configuration events to call `project_open` and `project_resume` over MCP. The test reads the hook responses on both revisions and compares the first with the SDK. A text client edits the independent part. This exercises the applications without judging a model's decisions. See the [Claude Code MCP hook reference](https://code.claude.com/docs/en/hooks#mcp-tool-hook-fields).

An empty project returns revision 0 and prompts you to create the initial design. Blocking reports on unchanged components, rooms or lots can carry an `inherited_from` field after an independent edit. The source revision retains the original views. Modified components and their dependents require inspection again. Successful inspections, scores and permissions are never transferred.

The installation test checks the ZIP digest, inventory, verifier files, architecture and installed binaries after rollback. The `execution` field records the operator label from `BBB_TEST_HOST`, or `unclassified` when omitted. The label cannot prove native execution. A `fixture` build uses a synthetic version. A test catalogue supplies block names and cannot verify real game textures. The five CI environments build from source. To verify the actual distribution repeat the test with the corresponding ZIP.

### Resuming without replacing edits

Published revision artifacts are immutable. Keep `districts/.receipts` when moving projects. Each record binds the regional manifest to the schematic, design, graph and ownership map. Legacy regions are compared to their existing published ZIP before recording the baseline. Without a prior ZIP or receipt only the schematic has a historical checksum. Review other files before migrating these unfinished legacy regions. If only `tile.json` is missing, the engine can recover it from the receipt once all four files match.

Project storage must support local hard links. Publishing never replaces a racing writer. An existing archive with equivalent entries is reused regardless of ZIP timestamps or compression. On `REGION_CONFLICT`, preserve external edits, compare against the last verified delivery and incorporate intended changes in a new revision. Keep the original receipts intact.
