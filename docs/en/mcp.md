[Home](../../README.md) · [Português](../pt-BR/mcp.md)

# MCP reference · 78

Exported from the local 1.0.0-rc1 service. Names match the tools exposed over stdio. A question mark identifies an optional argument. Omit the question mark in a request. See the JSON contract for accepted types, defaults and enumerations.

[**Complete input schemas**](../mcp-tools.json)

Begin with `project_open`. Use `project_resume` to obtain the current revision. A `key` identifies one operation. Reuse it for an identical retry and choose a new key for a different edit. A `parent` is the current revision before a change, while `revision` selects the version to inspect. Tool availability does not grant permission to change a world.

## Project and jobs

| Tool | Inputs | Purpose |
| --- | --- | --- |
| `builder_capabilities` | — | Find the available workflows. |
| `project_open` | `project` | Open or initialize a persistent project and report its current status. |
| `project_status` | `project` · `revision?` | Read a valid design summary and shared checks. |
| `project_resume` | `project` | Return the head, review winner, blocked areas and next suggested action. |
| `project_page` | `project` · `revision` · `group` · `component?` · `cursor?` · `limit?` | Browse the shared design. |
| `job_submit` | `project` · `revision` · `action` · `args` · `key` | Persist and launch a task. |
| `job_status` | `project` · `key` · `operation?` | Read or resume a persistent task. |

## Reference library

| Tool | Inputs | Purpose |
| --- | --- | --- |
| `reference_add` | `project` · `path` · `label` | Copy a user-provided local reference image or Sponge v2 file. |
| `reference_view` | `project` · `asset` | Look at one saved reference without loading its original size into the conversation. |
| `reference_region` | `project` · `asset` · `box` | Inspect an authorized reference at [left,top,right,bottom]. |
| `reference_annotate` | `project` · `parent` · `key` · `asset` · `observed` · `inferred` · `constraints` | Version the connected client's observations, assumptions and fixed design choices. |
| `library_measure` | `project` · `asset` | Read proportions and dominant materials from an authorized imported schematic. |
| `library_save` | `project` · `revision` · `name` · `author` · `license` · `origin` · `notes` | Catalogue a user-approved original technique locally, with provenance. |
| `library_page` | `project` · `cursor?` | Browse stored local script provenance without running the generators. |
| `library_candidate` | `project` · `entry` · `params` | Reuse a chosen generator as an isolated candidate. |

## Design and revisions

| Tool | Inputs | Purpose |
| --- | --- | --- |
| `brief_set` | `project` · `parent` · `design` · `key` | Commit a design. |
| `city_plan` | `project` · `parent` · `lots` · `roads` · `origin` · `size` · `key` · `routes?` | Place named lots and connecting paths supplied by Codex. |
| `script_register` | `project` · `source` · `params?` · `seed?` | Run SDK Python in isolation. |
| `proposal_generate` | `project` · `source` · `options` · `seed?` | Compare up to ten candidates off-branch. |
| `design_validate` | `project` · `proposal` | Validate the candidate's geometry and connectivity without publishing a revision. |
| `proposal_select` | `project` · `parent` · `proposal` · `key` | Promote one candidate and reconcile the parent's manual corrections. |
| `parameter_edit` | `project` · `parent` · `changes` · `key` | Regenerate the linked script with changed parameters. |
| `component_edit` | `project` · `parent` · `part` · `key` | Insert or partially update a procedural component by id. |
| `block_patch` | `project` · `parent` · `rows` · `key` | Overlay manual changes. |
| `revision_restore` | `project` · `parent` · `source` · `key` | Create a new revision from an old one. |
| `revision_compare` | `project` · `before` · `after` | Count changed blocks by named component and give sample coordinates and exact diff path. |

## Compilation and export

| Tool | Inputs | Purpose |
| --- | --- | --- |
| `build_compile` | `project` · `revision` | Generate components, export and verify the actual schematic. |
| `schem_readback` | `project` · `revision` · `variant?` | Check artifact integrity and report its actual bounds and palette size. |
| `schem_export` | `project` · `revision` · `variant?` | Return path to a verified local schematic. |
| `worldedit_package` | `project` · `revision` | Export assembled schematic and surviving pieces separately with placement metadata. |
| `package_export` | `project` · `revision` · `edge?` · `vertical?` | Export base schematics, component maps, offsets and intervention masks. |
| `block_registry` | `destination` · `search?` · `cursor?` · `limit?` | Search the exact block catalog and local permission list. |
| `palette_resolve` | `project` · `revision` · `destination` | Compile and read back a destination variant. |
| `variant_changes` | `project` · `variant` · `cursor?` · `limit?` | List every substituted or unresolved position and reason for a variant. |

## Inspection and quality

| Tool | Inputs | Purpose |
| --- | --- | --- |
| `render_views` | `project` · `revision` · `az?` · `el?` · `res?` · `clip?` · `mask?` · `level?` · `eye?` · `fov?` · `night?` | Render a schematic. |
| `section_view` | `project` · `revision` · `axis` · `level` | Cut through an interior in block coordinates and look perpendicular to the cut. |
| `inspect_pixel` | `project` · `revision` · `view_id` · `x` · `y` · `crop?` · `display?` | Pick the centre ray of a verified offline view. |
| `component_view` | `project` · `revision` · `component` · `margin?` · `az?` · `el?` | Look closely at one component plus immediate surroundings for inspection. |
| `spatial_section` | `project` · `revision` · `low` · `high` · `axis?` · `cursor?` · `limit?` | Text plan or elevation. |
| `spatial_conflicts` | `project` · `revision` · `cursor?` · `limit?` | Locate blocked clearance volumes by position, component and obstructed routes. |
| `check_geometry` | `project` · `revision` | Check clear zones and walking headroom offline. |
| `inspection_plan` | `project` · `revision` | List all lots, rooms, parts and routes in this revision, including unanswered checks. |
| `inspection_record` | `project` · `revision` · `items` · `status` · `reason` · `views` | Attach observed findings to specific items. |
| `review_record` | `project` · `revision` · `scope` · `improved` · `passed` · `reason` · `key` | Record evidence-based decision, passed requires Studio. |
| `render_compare` | `project` · `before` · `after` · `az?` · `el?` | Render two revisions with matching camera angles and retain independent pick maps. |
| `quality_report` | `project` · `revision` | Separate technical tests, inspection coverage, AI opinions and human ratings. |
| `aesthetic_review` | `project` · `revision` · `scores` · `views` · `notes` | Record a model estimate only. |
| `coverage_page` | `project` · `revision` · `cursor?` | Page through actual inspection coverage for an individual building. |

## Terrain and cities

| Tool | Inputs | Purpose |
| --- | --- | --- |
| `terrain_inspect` | `destination` · `low` · `high` | Height and surface block in each loaded column of an authorized world box. |
| `selection_get` | `destination` · `selection` | Read an operator/name selection registered with /bbb terreno salvar. |
| `terrain_capture` | `project` · `destination` · `low` · `high` | Capture and double-check authorized columns. |
| `terrain_page` | `project` · `snapshot` · `cursor?` · `limit?` | Read slopes, soil, canopy, fluids, support and cavities. |
| `site_compare` | `project` · `snapshot` · `footprint` · `positions` · `limits` | Rank [x,z,rotation] candidates with cut/fill, support, vegetation and protected rectangles. |
| `site_adapt` | `project` · `parent` · `key` · `snapshot` · `anchor` · `limits` | Fit the selected design to the capture. |
| `district_plan` | `project` · `parent` · `key` · `side?` · `seed?` · `source?` | Create a city manifest. |
| `region_compile` | `project` · `revision` · `i` · `j` | Build or retrieve a 64x64 region as its own editable project. |
| `region_update` | `project` · `parent` · `key` · `i` · `j` · `child_revision` | Pin an edited child project into a new city revision. |
| `district_page` | `project` · `revision` · `cursor?` · `limit?` | Page over the master plan without loading any voxel data. |
| `district_export` | `project` · `revision` · `destination` | Export an offline target ZIP after resolving each tile against one catalog. |
| `district_map` | `project` · `revision` | Orthographic material map of compiled city tiles. |

## Studio and lab

| Tool | Inputs | Purpose |
| --- | --- | --- |
| `studio_start` | — | Start the dedicated isolated local client, or report its existing session. |
| `studio_capture` | `at?` · `yaw?` · `pitch?` · `time_of_day?` | Capture the Minecraft client. |
| `studio_walk` | `points` | Test a route with normal player movement. |
| `studio_stop` | — | Close the dedicated BigBangBuilder Studio instance only. |
| `studio_worldedit_test` | `project` · `revision` · `anchor` · `angle?` | Paste only in the local Studio with WorldEdit and compare states of filled blocks. |
| `studio_result` | `project` · `revision` · `route?` | Inspect the latest Studio overview or the actual endpoint of a route. |
| `lab_validate` | `project` · `revision` · `destination` · `anchor` · `trial?` · `verify?` | Apply only in a paired test Studio. |
| `lab_walk` | `destination` · `points` | Walk ordered foot positions in a paired private Studio. |
| `lab_capture` | `destination` · `at?` · `yaw?` · `pitch?` | Capture the paired private client at a chosen camera pose. |
| `lab_result` | `project` · `revision` · `trial` · `route?` | Read a textual test result, or a route with the recorded positions. |

## World operations

| Tool | Inputs | Purpose |
| --- | --- | --- |
| `world_capabilities` | `destination` | Show connection type and supported operations for an enrolled external world. |
| `world_snapshot` | `destination` · `positions` | Inspect a bounded list of world positions. |
| `world_observe` | `destination` | Request a screenshot from an enrolled, read-only Fabric observer. |
| `world_preview` | `project` · `revision` · `destination` · `anchor` · `baseline?` | Plan publication of a reviewed revision. |
| `world_apply` | `project` · `preview` | Apply exact approved preview only on explicit authorization. |
| `deployment_status` | `project` · `preview` | Return confirmed batches, publication and outstanding conflicts for a preview. |
| `region_reconcile` | `project` · `revision` · `destination` · `anchor` · `baseline` | Re-evaluate one child lot against its last receipt, preserving conflicting changes. |
| `world_revert` | `project` · `receipt` | Preview a partial undo preserving others' later changes. |

---

[Setup](setup.md) · [Workshop](workshop.md) · [Gallery](gallery.md) · [Valdória](city.md) · [Servers](servers.md) · [MCP](mcp.md) · [Verification](checks.md)
