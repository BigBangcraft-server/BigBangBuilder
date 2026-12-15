[Home](../../README.md) · [Português](../pt-BR/city.md)

# Valdória · 512 × 512

The [district generator](../../showcase/generators/district.py) uses tile positions to align streets. For the finished revision with the tower changes, use the revision 3 downloads below.

[**Fabric 1.21.1 · ZIP**](../../showcase/fabric/valdoria-r3.zip) · [**Paper 26.3 · ZIP**](../../showcase/paper/valdoria-r3.zip) · [Fabric JSON](../../showcase/fabric/manifest.json) · [Paper JSON](../../showcase/paper/manifest.json)

A city this size is easier to edit as 64 projects. The master tracks which revision of each region belongs in the city. The two archives contain the final 64 schematic files and their placement manifests. They omit project databases, owner records and live-world permissions.

| Plan · north up | Sector 3,3 at night · engine |
| --- | --- |
| ![Valdória](../images/city-map.png) | ![3,3](../images/city-night.png) |

![Central district by daylight · revision 3 render](../images/city-day.png)

## Place a tile

Each file covers 64 × 48 × 64 blocks. Choose a common city anchor `(X,Y,Z)`. The file `valdoria_i_j.schem` uses the position `(X + 64i, Y, Z + 64j)`. The first number grows east, the second south. If the importer honors the stored offset `(0,-4,0)`, the lowest layer is four blocks below that anchor. Never add the offset twice.

| File | Translation | Example with origin `(100,80,200)` |
| --- | --- | --- |
| `valdoria_0_0.schem` | `0, 0, 0` | `100, 80, 200` |
| `valdoria_3_3.schem` | `192, 0, 192` | `292, 80, 392` |
| `valdoria_4_3.schem` | `256, 0, 192` | `356, 80, 392` |
| `valdoria_7_7.schem` | `448, 0, 448` | `548, 80, 648` |

Try the two central tiles first in an empty test world. Match street levels and cross the seam in both directions. Inspect underground clearance before continuing row by row. Use one catalog throughout. See the [**paste guide**](gallery.md).

## An access problem the skyline hid

In the earlier revision, two fortresses had eight sealed corners. The floor existed and the ceiling was high enough, yet 40 standing positions were unreachable. Revision 3 opened the passages and installed lit floors in tiles 3,3 and 4,3. The remaining 62 tiles were retained.

| Before · enclosed corners | After · lit passages |
| --- | --- |
| ![A](../images/city-before.png) | ![B](../images/city-after.png) |
| **Paper · starting hall** | **Fabric · destination** |
| ![Paper](../images/city-hall.png) | ![Fabric](../images/city-corner.png) |

After a restart, the saved-world audit checked 1,090,517 placed blocks, 112 shared boundaries, 172 rooms and 309 routes per platform. The flat-floor test connected 235,615 positions with two blocks of headroom. A Minecraft character also walked to each of the eight repaired corners on both servers.

## Create your own districts

1. Open a new project with `project_open`. Call `district_plan` with `parent=0`, a unique key, seed 42 and a side that is a multiple of 64. Try 128 first. Omit `source` to use the built-in generator.
2. Use `job_submit` with the returned revision, `action="districts"`, `args={}` and a stable key. Poll `job_status` with that same key. Inspect `district_page` and `district_map`.
3. Call `region_compile` to get a child project. Edit the child, compile it and pin the new child revision via `region_update` on the master. Compile the districts again.
4. Resolve exactly one palette variant for each pinned child with the same target catalog. Use `district_export` on the master. If `REGION_CONFLICT` appears, preserve the edited files and reconcile before retrying.

The generator is a starting point. The ZIPs also include the subsequent manual tower edits.

---

[Setup](setup.md) · [Workshop](workshop.md) · [Gallery](gallery.md) · [Valdória](city.md) · [Servers](servers.md) · [MCP](mcp.md) · [Verification](checks.md)
