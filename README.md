<div align="center">

**[English](README.md)　·　[Português do Brasil](README.pt-BR.md)**

# BigBangBuilder

**Turn an architectural brief into editable Minecraft Java builds.**

Local MCP server for Codex, Claude Code and compatible clients<br>
`1.0.0-rc1`　 `Linux x86-64`　 `Fabric 1.21.1`　 `Paper 26.3`

[**Get the builds**](docs/en/gallery.md)　·　[**Start here**](docs/en/setup.md)　·　[**Browse 78 tools**](docs/en/mcp.md)

</div>

![P03 · The finished Pokémon Center in the Paper test world](docs/images/center-front.png)

*Pokémon Center, revision 5. In-game capture on Paper. The red roofs came from the concept. The reception, circulation and rear elevation were designed to make it playable.*

Start from a drawing, a written brief or a surveyed plot. Your AI client interprets the reference and proposes a design. BigBangBuilder compiles it into blocks, keeps revisions and generates schematics. Inspect an interior by slicing through the roof, ask which component owns a block, then change just that component.

| Design reference and first build | Inside the finished build |
| --- | --- |
| ![Concept and early version](docs/images/reference-comparison.png) | ![Reception in Fabric](docs/images/center-desk.png) |
| Original artwork on the left, version 0.2 on the right. | Actual Fabric capture after the layout revision. |

> **Open source · Apache 2.0** — [Build on Linux](docs/en/setup.md), [read the Center generator](showcase/generators/center.py) or [contribute](CONTRIBUTING.md).

## Choose your starting point

| I want to… | Open |
| --- | --- |
| Try a finished build in a test world | [**Gallery and schematics**](docs/en/gallery.md) |
| Connect my AI client on Linux | [**Installation and profiles**](docs/en/setup.md) |
| Design from a picture or a written brief | [**Hands-on workshop**](docs/en/workshop.md) |
| Edit a district and keep its neighbors | [**Valdória, 512 × 512**](docs/en/city.md) |
| Fit a slope, control writes and recover changes | [**Server operations**](docs/en/servers.md) |
| Build an integration | [**MCP reference**](docs/en/mcp.md) · [JSON](docs/mcp-tools.json) |
| See what was tested | [**Evidence and limitations**](docs/en/checks.md) |

## From a single room to a city

| [ Castle ](docs/en/gallery.md#castle) | [ Garden village ](docs/en/gallery.md#village) |
| --- | --- |
| ![Bridge and towers](docs/images/castle-exterior.png) | ![Gate and pools](docs/images/village-exterior.png) |
| [**Modern house**](docs/en/gallery.md#house) | [**Mountain chalets**](docs/en/gallery.md#ridge) |
| ![Pool terrace](docs/images/house-exterior.png) | ![Terraced chalets](docs/images/ridge-exterior.png) |

[![Valdória central district, early Paper deployment](docs/images/city-overview.png)](docs/en/city.md)

The in-game view above shows the initial city in Paper. The revision 3 downloads contain **64 regions, 172 rooms and 1,090,517 placed blocks**. Eight previously sealed corners are accessible in the revised towers.

> Offline is the default workflow. A manual WorldEdit paste bypasses the Builder’s review and preservation rules. Use an empty test world first.

Original documentation · [Apache-2.0](LICENSE) · Media and credits · [NOTICE](NOTICE)<br>
Independent community project. Minecraft, Pokémon and related marks belong to their respective owners.

## Live timelapse

See the [AutoDoc timelapse guide](TIMELAPSE.md).
