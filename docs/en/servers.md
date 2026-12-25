[Home](../../README.md) · [Português](../pt-BR/servers.md)

# Local servers and terrain

Only the operator can enroll a destination. The RC uses a private, same-host directory for messages between the Builder and the bridge. Keep it separate from policies, worlds and project storage. Run the first deployment on an isolated copy with a backup.

| Target | Runtime | Bridge and server policy |
| --- | --- | --- |
| Fabric 1.21.1 | Java 21 + Fabric API | `mods/bigbangbuilder-1.0.0-rc1.dim1.jar` · `config/bigbangbuilder.json` |
| Paper 26.3 | Java 25 · tested build 277 | `plugins/bigbangbuilder-paper-1.0.0-rc1.jar` · `plugins/BigBangBuilder/policy.json` |

Ordinary players do not need the Builder inspector. Studio and laboratory clients belong in dedicated test installations. Never enable Studio privileges on a shared server. The example below is configuration documentation for operators who have the appropriate bridge.

## Connect a test plot

Give the server process and the Builder access to a private directory with mode `0700` on a supported local filesystem. Pass `-Dbbb.dir=/srv/bbb/plot` to the server JVM. In the parent directory of `BBB_HOME`, create `destinations.json`. The alias is `plot`. The server identity must match both files.

```json
{
  "plot": {"mode":"paper","server":"test-plot","folder":"/srv/bbb/plot"}
}
```

These examples use Paper. For dedicated Fabric, set the destination mode to `fabric` and add `"dimension":"minecraft:overworld"` to the destination and **each** region. Use `minecraft:the_nether` or `minecraft:the_end` for the other worlds, with one destination per dimension. Use absolute coordinates. Fabric checks regions in order of priority from `deny` through read-only `inspect`, `review`, then `auto`. Upgrade the client and bridge together and regenerate previews and batch approvals.

A minimal server policy for the gate example follows. It deliberately allows only a few materials. The full Center would need its own reviewed palette.

```json
{
  "server": "test-plot",
  "regions": [
    {"min":[0,60,0],"max":[63,130,63],"mode":"review"},
    {"min":[40,60,40],"max":[49,130,49],"mode":"deny"}
  ],
  "allowBlocks":["minecraft:stone","minecraft:bricks","minecraft:dark_oak_planks","minecraft:dirt","minecraft:grass_block"],
  "approved":[]
}
```

Regions include their endpoints. A denied region wins over review, and review wins over automatic placement. Outside the configured regions the bridge refuses edits. Leave a margin for all six neighboring blocks. Check the existing material as well as the replacement. Normal writes protect fluids and block entities. Keep chunks loaded.

## Fit the building to the slope

1. On an authorized Overworld plot, stand at one corner and run `/bbb pos1`. Move to the opposite corner and run `/bbb pos2` followed by `/bbb terreno salvar plot`. Include the foundation and the full roof height.
2. Use the returned key in `selection_get`. Pass the inclusive corners to `terrain_capture`. Each capture accepts up to 1,048,576 cells. Examine `terrain_page` for water, vegetation, protected columns and voids. Unknown cells are not air.
3. Use `site_compare` with the footprint size in X and Z. Try several `(x,z,rotation)` values in 90° steps. These positions describe the minimum footprint corner. Convert to a design anchor using its offset and check the actual orientation before adapting.
4. Adapt a compiled, unadapted revision with `site_adapt`. Set `cut`, `fill`, `support` and `budget` explicitly. The defaults allow no cut or fill. Recompile, inspect the foundations, and run geometry checks again.

![Valdória · floor access](../images/city-corner.png)

## Review, apply and recover

| Stage | Action and evidence |
| --- | --- |
| Read | Confirm `world_capabilities`, inspect `world_snapshot` and search `block_registry`. An observer can never apply a build. |
| Materials | Call `palette_resolve` and page through `variant_changes`. Fix unresolved states before exporting. |
| Lab | Use `lab_validate` only in an enrolled lab. Inspect `lab_result`, `lab_walk` and `lab_capture`. Check the same artifact that will be applied. |
| Preview | Use `world_preview` with the exact destination and anchor. For updates include the prior receipt as `baseline`. Review each conflict. |
| Apply | Only after authorization, pass that exact preview to `world_apply`. Batches contain up to 1,024 positions. The whole operation can stop between batches. |
| Resume | Read `deployment_status` before any retry. Reconcile partial differences and preserve manual edits. Retry an unchanged preview only when appropriate. |
| Undo | Pass a receipt to `world_revert`. Inspect and authorize the resulting preview separately. Only matching positions can be safely restored. |

Project review and server review are separate. In project review mode the operator approves the preview ID in `policies/PROJECT.json` beside `destinations.json`. For server regions in review mode the operator approves exact batch hashes in the server policy. Remove them after use. Changes to the scope require a new preview. The system compares states and cannot identify who replaced a block with an identical block.

---

[Setup](setup.md) · [Workshop](workshop.md) · [Gallery](gallery.md) · [Valdória](city.md) · [Servers](servers.md) · [MCP](mcp.md) · [Verification](checks.md)
