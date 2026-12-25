"""Architecture tools. All scene edits are local; only world_apply can publish."""

import json, io
from PIL import Image as PIL
from mcp.server.fastmcp import Image
from . import library, continuation
from . import (
    city,
    regions,
    graph,
    procedural,
    terrain,
    spatial,
    operations,
    world,
    inspection,
)
from .store import Project, pack, valid

WEIGHTS = {
    "composition": 20,
    "silhouette": 15,
    "detail": 15,
    "materials": 10,
    "interior": 10,
    "site": 10,
    "originality": 10,
    "light": 5,
    "reference": 5,
}


def assessment(p, r):
    r, s = p.revision(r)
    history = [
        json.loads(row["data"])
        for row in p.all(
            "select data from evidence where rev=? and kind='aesthetic' order by rowid",
            r,
        )
    ]
    votes = [row["value"] for row in history if row["type"] == "human"]
    coverage = inspection.coverage(p, r)
    test = p.latest_test(r)
    return dict(
        revision=r,
        technical=test.get("kind", "untested"),
        human=votes,
        history=history[-5:],
        coverage=dict(total=len(coverage["items"]), pending=len(coverage["pending"])),
        target=9,
        needs_human_calibration=not votes,
    )


def register(app):
    @app.tool()
    def project_resume(project: str) -> dict:
        """Return the head, review winner, blocked areas and next suggested action. Jobs are private to this client."""
        return continuation.resume(Project(project))

    @app.tool()
    def reference_region(project: str, asset: str, box: list[int]) -> Image:
        """Inspect an authorized reference at [left,top,right,bottom]. Pixel limits are exclusive."""
        with PIL.open(Project(project).asset(asset)) as img:
            l, t, r, b = box
            if not (
                0 <= l < r <= img.width
                and 0 <= t < b <= img.height
                and (r - l) * (b - t) <= 16000000
            ):
                raise ValueError("Outside image")
            view = img.crop(box)
            view.thumbnail((1200, 1200))
            buf = io.BytesIO()
            view.save(buf, format="PNG")
            return Image(data=buf.getvalue(), format="png")

    @app.tool()
    def reference_annotate(
        project: str,
        parent: int,
        key: str,
        asset: str,
        observed: list[str],
        inferred: list[str],
        constraints: dict,
    ) -> int:
        """Version the connected client's observations, assumptions and fixed design choices."""
        p = Project(project)
        p.asset(asset)
        _, s = p.revision(parent)
        s.setdefault("intent", {}).setdefault("annotations", []).append(
            dict(
                asset=asset, observed=observed, inferred=inferred, required=constraints
            )
        )
        return p.save(parent, s, key)

    @app.tool()
    def script_register(
        project: str, source: str, params: dict | None = None, seed: int = 0
    ) -> dict:
        """Run SDK Python in isolation. scene, params, rng, math are prebound. Returns a candidate without committing it."""
        return procedural.register(Project(project), source, params, seed)

    @app.tool()
    def proposal_generate(
        project: str, source: str, options: list[dict], seed: int = 0
    ) -> dict:
        """Compare up to ten candidates off-branch. Retain stable identifiers, shapes and warnings."""
        if not 1 <= len(options) <= 10:
            raise ValueError("1..10 proposals")
        p = Project(project)
        out = []
        for params in options:
            try:
                info = procedural.register(p, source, params, seed)
                out.append(info)
            except (RuntimeError, ValueError) as exc:
                out.append(dict(blocked=str(exc)[:300]))
        return dict(proposals=out)

    @app.tool()
    def design_validate(project: str, proposal: str) -> dict:
        """Validate the candidate's geometry and connectivity without publishing a revision."""
        from . import design

        p = Project(project)
        spec = json.loads((p.dir / "proposals" / valid(proposal)).read_bytes())
        if graph.digest(spec) != proposal:
            raise ValueError("Damaged proposal")
        model = design.compile_model(spec, p.asset)
        return dict(
            nodes=len(spec["parts"]),
            blocks=len(model.blocks),
            paths={
                name: bool(design.route(model.blocks, a, b))
                for name, (a, b) in spec["routes"].items()
            },
        )

    @app.tool()
    def proposal_select(project: str, parent: int, proposal: str, key: str) -> int:
        """Promote one candidate and reconcile the parent's manual corrections."""
        return procedural.select(Project(project), parent, key, proposal)

    @app.tool()
    def parameter_edit(project: str, parent: int, changes: dict, key: str) -> dict:
        """Regenerate the linked script with changed parameters. Reject unresolved manual edits."""
        p = Project(project)
        _, old = p.revision(parent)
        recipe = old["script"]
        if recipe.get("detached"):
            raise ValueError(
                "Direct component edits must be reconciled with the script first"
            )
        src = (p.dir / "scripts" / valid(recipe["source"])).read_text()
        if world.digest(src.encode()) != recipe["source"]:
            raise ValueError("Script mismatch")
        item = procedural.register(p, src, {**recipe["params"], **changes}, old["seed"])
        r = procedural.select(p, parent, key, item["id"])
        return dict(
            revision=r,
            dirty=json.loads((p.path(r) / "graph.json").read_bytes())["dirty"],
        )

    @app.tool()
    def selection_get(destination: str, selection: str) -> dict:
        """Read an operator/name selection registered with /bbb terreno salvar."""
        w = operations.target(destination)
        return world.rpc(
            w.channel, "selection", w.spool, server=w.id, dimension=w.cap["dimension"], selection=selection
        )

    @app.tool()
    def terrain_capture(
        project: str, destination: str, low: list[int], high: list[int]
    ) -> dict:
        """Capture and double-check authorized columns. Inclusive XYZ corners, up to 1,048,576 cells."""
        return terrain.capture(
            Project(project), operations.target(destination), low, high
        )

    @app.tool()
    def terrain_page(
        project: str, snapshot: str, cursor: str | None = None, limit: int = 64
    ) -> dict:
        """Read slopes, soil, canopy, fluids, support and cavities. Unknown is not air."""
        data = terrain.load(Project(project), snapshot)
        return spatial.page(
            terrain.analyze(data["columns"]).values(),
            [project, snapshot],
            cursor,
            limit,
        )

    @app.tool()
    def site_compare(
        project: str,
        snapshot: str,
        footprint: list[int],
        positions: list[list[int]],
        limits: dict,
    ) -> dict:
        """Rank [x,z,rotation] candidates with cut/fill, support, vegetation and protected rectangles."""
        return dict(
            sites=terrain.sites(
                terrain.load(Project(project), snapshot), footprint, positions, limits
            )[:64]
        )

    @app.tool()
    def site_adapt(
        project: str,
        parent: int,
        key: str,
        snapshot: str,
        anchor: list[int],
        limits: dict,
    ) -> int:
        """Fit the selected design to the capture. Defaults prohibit cutting and filling."""
        return terrain.adapt(Project(project), parent, key, snapshot, anchor, limits)

    @app.tool()
    def package_export(
        project: str, revision: int, edge: int = 64, vertical: int = 96
    ) -> dict:
        """Export base schematics, component maps, offsets and intervention masks."""
        return regions.split(Project(project), revision, edge, vertical)

    @app.tool()
    def district_plan(
        project: str,
        parent: int,
        key: str,
        side: int = 512,
        seed: int = 42,
        source: str | None = None,
    ) -> int:
        """Create a city manifest. Use job_submit(action='districts') or compile single regions."""
        return city.create(Project(project), parent, key, side, seed, source)

    @app.tool()
    def region_compile(project: str, revision: int, i: int, j: int) -> dict:
        """Build or retrieve a 64x64 region as its own editable project."""
        return city.region(Project(project), revision, i, j)

    @app.tool()
    def region_update(
        project: str, parent: int, key: str, i: int, j: int, child_revision: int
    ) -> int:
        """Pin an edited child project into a new city revision. Recompile districts to export."""
        return city.update(Project(project), parent, key, i, j, child_revision)

    @app.tool()
    def district_page(
        project: str, revision: int, cursor: str | None = None, limit: int = 32
    ) -> dict:
        """Page over the master plan without loading any voxel data."""
        p = Project(project)
        revision, _ = p.revision(revision)
        folder, plan = city.city_root(p, revision)
        n = plan["side"] // 64

        def tiles():
            for j in range(n):
                for i in range(n):
                    yield city.tile_status(folder, i, j)

        return spatial.page(tiles(), [project, revision, plan], cursor, limit)

    @app.tool()
    def district_export(project: str, revision: int, destination: str) -> dict:
        """Export an offline target ZIP after resolving each tile against one catalog. No server writes."""
        return city.export_variant(Project(project), revision, destination)

    @app.tool()
    def district_map(project: str, revision: int) -> Image:
        """Orthographic material map of compiled city tiles."""
        folder, _ = city.city_root(Project(project), revision)
        return Image(path=str(folder / "map.png"))

    @app.tool()
    def render_compare(
        project: str, before: int, after: int, az: float = 30, el: float = 16
    ) -> list:
        """Render two revisions with matching camera angles and retain independent pick maps."""
        p = Project(project)
        views = [p.view(r, az=az, el=el, res=640) for r in [before, after]]
        return [pack([v["id"] for v in views]), *[Image(path=v["view"]) for v in views]]

    @app.tool()
    def quality_report(project: str, revision: int) -> dict:
        """Separate technical tests, inspection coverage, AI opinions and human ratings."""
        return assessment(Project(project), revision)

    @app.tool()
    def aesthetic_review(
        project: str, revision: int, scores: dict, views: list[str], notes: str
    ) -> dict:
        """Record a model estimate only. Operator ratings cannot be assigned by this tool."""
        p = Project(project)
        p.file(revision)
        if not views or not notes.strip():
            raise ValueError("Views and rationale required")
        for name in views:
            if not (p.path(revision) / (valid(name) + ".png")).is_file():
                raise ValueError("Missing view")
        weights = WEIGHTS.copy()
        if not p.revision(revision)[1].get("references") and "reference" not in scores:
            weights.pop("reference")
        if set(scores) != set(weights) or any(
            type(x) not in (int, float) or not 0 <= x <= 10 for x in scores.values()
        ):
            raise ValueError(str(weights))
        value = sum(scores[k] * w for k, w in weights.items()) / sum(weights.values())
        return p.record(
            revision,
            "aesthetic",
            dict(
                type="estimate",
                scores=scores,
                value=round(value, 2),
                views=views,
                notes=notes[:2000],
            ),
        )

    @app.tool()
    def deployment_status(project: str, preview: str) -> dict:
        """Return confirmed batches, publication and outstanding conflicts for a preview."""
        p = Project(project)
        info = json.loads(operations.plan_path(p, preview).read_bytes())
        batches = p.dir / "history" / (valid(preview) + ".json.batches")
        return dict(
            published=(p.dir / "applied" / (preview + ".json")).exists(),
            total=len(info["plan"]["approval"]),
            confirmed=len(list(batches.glob("*.json"))),
            conflicts=info["plan"]["conflicts"][:32],
            uncertain=len(list(batches.glob("*.uncertain"))),
        )

    @app.tool()
    def library_measure(project: str, asset: str) -> dict:
        """Read proportions and dominant materials from an authorized imported schematic."""
        return library.measure(Project(project), asset)

    @app.tool()
    def library_save(
        project: str,
        revision: int,
        name: str,
        author: str,
        license: str,
        origin: str,
        notes: str,
    ) -> dict:
        """Catalogue a user-approved original technique locally, with provenance. Does not publish."""
        return library.learn(
            Project(project), revision, name, author, license, origin, notes
        )

    @app.tool()
    def library_page(project: str, cursor: str | None = None) -> dict:
        """Browse stored local script provenance without running the generators."""
        return library.browse(Project(project), cursor)

    @app.tool()
    def library_candidate(project: str, entry: str, params: dict) -> dict:
        """Reuse a chosen generator as an isolated candidate. Does not copy manual overlays."""
        return library.reuse(Project(project), entry, params)

    @app.tool()
    def region_reconcile(
        project: str, revision: int, destination: str, anchor: list[int], baseline: str
    ) -> dict:
        """Re-evaluate one child lot against its last receipt, preserving conflicting changes."""
        return operations.preview(
            Project(project), revision, destination, anchor, baseline
        )

    @app.tool()
    def coverage_page(project: str, revision: int, cursor: str | None = None) -> dict:
        """Page through actual inspection coverage for an individual building."""
        p = Project(project)
        r = p.revision(revision)[0]
        data = inspection.coverage(p, r)
        return spatial.page(
            (dict(key=k, **v) for k, v in data["items"].items()),
            [project, r, graph.digest(data)],
            cursor,
        )
