[Home](../../README.md) · [Português](../pt-BR/gallery.md)

# Build gallery

Choose **Fabric 1.21.1** for a 3955 catalog or **Paper 26.3** for the tested 5023 catalog. The base export is the exact output used for the reproduction test. All three are Sponge v2 schematics. Open a file on GitHub and choose **Download raw file** to avoid saving the HTML page.

The figures count non-air blocks, including foundations. Dimensions are bounding volumes in X × Y × Z. A route is a named geometry test. The number of in-game walks is recorded separately.

[**Pokémon Center**](#center)<br>
39 × 38 × 37 · 9,791 blocks · 6 routes<br>
[Base](../../showcase/base/center.schem) · [Fabric](../../showcase/fabric/center.schem) · [Paper](../../showcase/paper/center.schem) · [Generator](../../showcase/generators/center.py)

[**Castle by the moat**](#castle)<br>
65 × 55 × 65 · 28,920 blocks · 4 routes<br>
[Base](../../showcase/base/castle.schem) · [Fabric](../../showcase/fabric/castle.schem) · [Paper](../../showcase/paper/castle.schem) · [Generator](../../showcase/generators/interiors.py)

[**Japanese garden village**](#village)<br>
65 × 55 × 65 · 23,412 blocks · 8 routes<br>
[Base](../../showcase/base/village.schem) · [Fabric](../../showcase/fabric/village.schem) · [Paper](../../showcase/paper/village.schem) · [Generator](../../showcase/generators/interiors.py)

[**Modern pool house**](#house)<br>
65 × 55 × 65 · 21,208 blocks · 4 routes<br>
[Base](../../showcase/base/house.schem) · [Fabric](../../showcase/fabric/house.schem) · [Paper](../../showcase/paper/house.schem) · [Generator](../../showcase/generators/interiors.py)

[**Mountain chalets**](#ridge)<br>
65 × 55 × 65 · 50,629 blocks · 9 routes<br>
[Base](../../showcase/base/ridge.schem) · [Fabric](../../showcase/fabric/ridge.schem) · [Paper](../../showcase/paper/ridge.schem) · [Generator](../../showcase/generators/interiors.py)

[**Valdória r3**](city.md)<br>
512 × 48 × 512 · 1,090,517 blocks · 309 routes<br>
[Fabric ZIP](../../showcase/fabric/valdoria-r3.zip) · [Paper ZIP](../../showcase/paper/valdoria-r3.zip)

## First paste in a disposable world

1. Check that the installed WorldEdit version can read the target catalog. Start with one small file. Place it in the schematics directory configured for your installation.
2. Allow space around the anchor. The Center starts at offset `(-19, -2, -10)`. The other four start at `(-32, -5, -32)`. The front of the Center faces north, toward negative Z.
3. For a file named `center.schem`, use the following from a clear position in your test world. The air-skipping paste leaves existing terrain inside rooms. Check clearance first.

```text
//schem load center
//paste -a
```

Walk from the entrance to the back, inspect the foundations and check the anchor. If your version supports history, `//undo` can revert the last edit. Keep a world backup. For a protected or occupied plot, use the separate [**server workflow**](servers.md).

<a id="center"></a>

## Pokémon Center

Follow the carpet from the canopy to the reception desk. The side windows bring daylight into the waiting room. The rear wing contains the infirmary. In the cutaway, trace each route before judging the roof from outside.

![center · Paper 26.3](../images/center-front.png)

| Interior in Fabric | Horizontal cut in the renderer |
| --- | --- |
| ![Fabric · center](../images/center-desk.png) | ![center · cutaway](../images/center-cut.png) |

[**Base**](../../showcase/base/center.schem) · [**Fabric**](../../showcase/fabric/center.schem) · [**Paper**](../../showcase/paper/center.schem)

<a id="castle"></a>

## Castle by the moat

A narrow bridge frames the red gate. The four towers mark the perimeter while the central carpet leads to the throne. Check the approach, the two wall routes and the passage inside the keep.

![castle · Paper 26.3](../images/castle-exterior.png)

| Interior in Fabric | Horizontal cut in the renderer |
| --- | --- |
| ![Fabric · castle](../images/castle-inside.png) | ![castle · cutaway](../images/castle-plan.png) |

[**Base**](../../showcase/base/castle.schem) · [**Fabric**](../../showcase/fabric/castle.schem) · [**Paper**](../../showcase/paper/castle.schem)

<a id="village"></a>

## Japanese garden village

The gate defines the main axis. Pools and cherry trees separate four pavilions. Each has a path through the garden and a second route inside. Check the low eaves where they meet the foliage.

![village · Paper 26.3](../images/village-exterior.png)

| Interior in Fabric | Horizontal cut in the renderer |
| --- | --- |
| ![Fabric · village](../images/village-inside.png) | ![village · cutaway](../images/village-plan.png) |

[**Base**](../../showcase/base/village.schem) · [**Fabric**](../../showcase/fabric/village.schem) · [**Paper**](../../showcase/paper/village.schem)

<a id="house"></a>

## Modern pool house

The terrace extends the living room toward the pool. A contrasting timber frame makes the entrance legible through glass. The plan shows the studio and lounge on either side of the shared circulation.

![house · Paper 26.3](../images/house-exterior.png)

| Interior in Fabric | Horizontal cut in the renderer |
| --- | --- |
| ![Fabric · house](../images/house-inside.png) | ![house · cutaway](../images/house-plan.png) |

[**Base**](../../showcase/base/house.schem) · [**Fabric**](../../showcase/fabric/house.schem) · [**Paper**](../../showcase/paper/house.schem)

<a id="ridge"></a>

## Mountain chalets

Four cabins step up the hillside. The central staircase serves the ridge. The horizontal slice cuts through the upper cabins and over the lower roofs, which explains the difference between the two rows.

![ridge · Paper 26.3](../images/ridge-exterior.png)

| Interior in Fabric | Horizontal cut in the renderer |
| --- | --- |
| ![Fabric · ridge](../images/ridge-inside.png) | ![ridge · cutaway](../images/ridge-plan.png) |

[**Base**](../../showcase/base/ridge.schem) · [**Fabric**](../../showcase/fabric/ridge.schem) · [**Paper**](../../showcase/paper/ridge.schem)

The labels on the illustrations distinguish actual Minecraft captures from engine views. Buildings contain architecture and decoration. Add your own NPCs, shops and gameplay separately.

---

[Setup](setup.md) · [Workshop](workshop.md) · [Gallery](gallery.md) · [Valdória](city.md) · [Servers](servers.md) · [MCP](mcp.md) · [Verification](checks.md)

## Centro P03

Demo package with the build, screenshots, route checks, and WorldEdit files.

[Full package](../../showcase/centro-p03/CentroP03.zip) · [Schematic](../../showcase/centro-p03/CentroP03/P03-Centro-Pokemon.schem) · [WorldEdit package](../../showcase/centro-p03/CentroP03/P03-WorldEdit.zip)
