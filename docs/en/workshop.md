[Home](../../README.md) · [Português](../pt-BR/workshop.md)

# From a reference to a walkable building

This exercise uses the Pokémon Center in the upper-right corner of the concept sheet. Start with its silhouette. The tower is behind the main roof, the sign projects to one side and the entrance has a smaller arch. The rear wall, interior dimensions and staircase are design decisions.

[![P03 · upper right](../images/reference-board.png)](../images/reference-board.png)

## 1 · Brief the architect

Give the image to a client that can see it. The client interprets the image and decides what to build. The MCP server stores references and compiles the design. With a text client, describe the volumes, dimensions, materials and routes explicitly.

> Open a new project named HarborClinic. Use the top-right building as a reference. Face north and keep the build inside 39 × 38 × 37 blocks, in X, Y, Z order. Keep the red curved roof, tower and projecting sign. Design the hidden rear wing as an infirmary. Leave a walkable path from the street to reception and a second path to the waiting area. Show two camera-matched proposals and a horizontal section. Save the preferred revision and export a local schematic. Do not connect to a server.

Open the project with `project_open` and use `project_resume` before editing an existing one. Attach an authorized local file with `reference_add`. Save visible features under `observed` and design assumptions under `inferred` with `reference_annotate`. Use the new revision it returns as the parent of the next change.

## 2 · Start with a small drawing

For an empty project, send the following arguments to `brief_set` after `project_open`. The base is nine blocks wide, and three smaller pieces leave the center open. A declarative brief also works when the isolated SDK is unavailable.

```json
{
  "project": "GateDemo",
  "parent": 0,
  "key": "gate01",
  "design": {
    "origin": [0, 0, 0],
    "size": [9, 6, 5],
    "parts": [
      {"id":"floor","kind":"box","block":"stone","to":[8,0,4]},
      {"id":"left","kind":"box","block":"bricks","at":[1,1,2],"to":[0,3,0]},
      {"id":"right","kind":"box","block":"bricks","at":[7,1,2],"to":[0,3,0]},
      {"id":"lintel","kind":"box","block":"dark_oak_planks","at":[1,5,2],"to":[6,0,0]}
    ]
  }
}
```

Call `build_compile` and `schem_readback` with the returned revision. Coordinates are local to the part, with inclusive endpoints. The example occupies **60 blocks**. To inspect the opening without images, request a slice with `spatial_section` across the Z axis at Z=2.

## 3 · Make it parametric

Use a separate project. The following snippet belongs in the `source` field of `script_register`. The sandbox supplies `scene`, `params`, `math` and a seeded `rng`. No imports are necessary.

```python
height = params.get("height", 4)
scene.bounds([0, 0, 0], [9, height + 2, 5])
scene.part("floor")
scene.box((0, 0, 0), (8, 0, 4), "stone")
scene.part("gate", uses=["floor"])
for x in (1, 7):
    scene.box((x, 1, 2), (x, height, 2), "bricks")
scene.box((1, height + 1, 2), (7, height + 1, 2), "dark_oak_planks")
```

Use `design_validate` with the proposal ID, then `proposal_select` with the current parent and a new operation key. Compile the returned revision. To raise the lintel, call `parameter_edit` with `changes={"height":6}` and a fresh key. Recompile and inspect both revisions using `revision_compare` and `render_compare`.

| SDK | Use it for |
| --- | --- |
| `bounds` · `part` | Envelope and named components with dependencies |
| `box` · `block` · `cut` | Walls, accents and openings. Use `mode="empty"` to fill only free space. |
| `revolve` · `extrude` | Tower profiles and irregular footprints |
| `sweep` · `bezier` | Ridges, paths and curved details |
| `room` · `route` | Named rooms and route endpoints for validation |

## 4 · Inspect from several viewpoints

| Level 1 · volumes | Level 2 · material detail |
| --- | --- |
| ![L1](../images/center-preview.png) | ![L2](../images/center-detail.png) |
| **Night render** | **Level 3 · real client** |
| ![Lighting](../images/center-night.png) | ![Reception](../images/center-desk.png) |

Use `render_views` with `level=1` for massing and `level=2` for material, light and glass. Keep `az=29`, `el=12` and `res=640` to reproduce the comparison. The third level requires an actual game client in the authorized lab. Do not send `level=3` to the renderer.

Use `inspect_pixel` with the original view ID, revision and pixel coordinates. Supply `crop` and `display` if you resized the image. A pixel can reveal which part owns an overhanging block. Use `component_view` to check the surroundings before changing it.

## 5 · Edit and hand off

Prefer `parameter_edit` for a generator. Direct component edits detach its recipe. For a manual change use `block_patch` with rows containing X, Y, Z, expected block state and replacement state. A stale expected state must be reconciled. Use `revision_restore` to recover an earlier design as a new revision. It does not revert a live world.

Compile again, inspect `check_geometry` and `coverage_page`, then use `schem_export` for one file or `package_export` for regions with masks. Share the project name and revision. The next client should call `project_resume` and check the current parent.

---

[Setup](setup.md) · [Workshop](workshop.md) · [Gallery](gallery.md) · [Valdória](city.md) · [Servers](servers.md) · [MCP](mcp.md) · [Verification](checks.md)
