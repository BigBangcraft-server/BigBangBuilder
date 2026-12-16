"""Codex stdio entrypoint. External writes require an enrolled destination and an exact preview."""

import json
import os
import uuid
from typing import Literal

from mcp.server.fastmcp import FastMCP, Image
from PIL import Image as PIL

from . import __version__, api, codec, design, palette, render, timelapse, world
from . import operations as ops
from .store import Project, pack, valid

os.environ.setdefault("BBB_CLIENT", uuid.uuid4().hex)
app = FastMCP(
    "BigBangBuilder",
    instructions="Use project_open first. Inspect text sections or views and real test evidence. Never claim visual inspection from text alone. Only explicitly authorized targets may be modified.",
)
# FastMCP 1.30 otherwise advertises the SDK release as the application's version.
app._mcp_server.version = __version__
tool = app.tool


@tool()
def project_open(project: str) -> dict:
    """Open or initialize a persistent project and report its current status."""
    return Project(project).status()


@tool()
def project_status(project: str, revision: int = 0) -> dict:
    """Read a valid design summary and shared checks. Page through large designs with project_page."""
    p = Project(project)
    r, s = p.revision(revision)
    return dict(
        **p.status(),
        revision=r,
        design=pack(s)
        if len(pack(s)) <= 5000
        else pack(
            dict(size=s["size"], origin=s["origin"], parts=len(s["parts"]), paged=True)
        ),
        path=str(p.path(r) / "design.json"),
        checks=p.all(
            "select kind,case when length(data)<=1000 then data else json_object('summary','See lab_result or inspection_plan','size',length(data)) end as summary from evidence where rev=? order by at desc limit 12",
            r,
        ),
    )


@tool()
def reference_add(project: str, path: str, label: str) -> str:
    """Copy a user-provided local reference image or Sponge v2 file. Returns asset SHA-256."""
    return Project(project).add(path, label)


@tool()
def reference_view(project: str, asset: str) -> Image:
    """Look at one saved reference without loading its original size into the conversation."""
    with PIL.open(Project(project).asset(asset)) as img:
        img.thumbnail((1200, 1200))
        buf = render.io.BytesIO()
        img.save(buf, format="PNG")
    return Image(data=buf.getvalue(), format="png")


@tool()
def brief_set(project: str, parent: int, design: dict, key: str) -> int:
    """Commit a design. Required origin, size in XYZ, and parts with unique id and kind. Parent 0 for new."""
    if 'terrain' in design or 'district_plan' in design or 'script' in design:
        raise ValueError('Use site_adapt, district_plan or script_register')
    return Project(project).save(parent, design, key)


@tool()
def city_plan(
    project: str,
    parent: int,
    lots: list[dict],
    roads: list[dict],
    origin: list[int],
    size: list[int],
    key: str,
    routes: dict | None = None,
) -> int:
    """Place named lots and connecting paths supplied by Codex. Check footprints and slope."""
    s = design.city(lots, roads, origin, size)
    s["routes"] = routes or {}
    return Project(project).save(parent, s, key)


@tool()
def component_edit(project: str, parent: int, part: dict, key: str) -> int:
    """Insert or partially update a procedural component by id. delete=true removes it."""
    return Project(project).edit(parent, part, key)


@tool()
def block_patch(project: str, parent: int, rows: list[list], key: str) -> int:
    """Overlay manual changes. Each row is [x,y,z,expected_state,new_state]; air removes."""
    from .edits import patch

    return patch(Project(project), parent, rows, key)


@tool()
def revision_restore(project: str, parent: int, source: int, key: str) -> int:
    """Create a new revision from an old one. Does not change a live world."""
    p = Project(project)
    return p.save(parent, p.revision(source)[1], key)


@tool()
def build_compile(project: str, revision: int) -> dict:
    """Generate components, export and verify the actual schematic."""
    return Project(project).build(revision)


@tool()
def schem_readback(project: str, revision: int, variant: str | None = None) -> dict:
    """Check artifact integrity and report its actual bounds and palette size."""
    p = Project(project)
    data, o, s = (
        palette.read(p, variant, revision=revision)
        if variant
        else codec.load(p.file(revision))
    )
    return dict(blocks=len(data), palette=len(set(data.values())), origin=o, size=s)


@tool()
def schem_export(project: str, revision: int, variant: str | None = None) -> str:
    """Return path to a verified local schematic. This does not imply in-game approval."""
    p = Project(project)
    if variant:
        palette.read(p, variant, revision=revision)
        return str(p.path(revision) / "variants" / variant / "build.schem")
    return str(p.file(revision))


@tool()
def render_views(
    project: str,
    revision: int,
    az: float = 34,
    el: float = 23,
    res: int = 640,
    clip: list[int] | None = None,
    mask: bool = False,
    level: Literal[1,2] = 2,
    eye: list[float] | None = None,
    fov: float = 65,
    night: bool = False,
) -> list:
    """Render a schematic. Clip is inclusive [xmin,ymin,zmin,xmax,ymax,zmax]. Returns PNG plus id for inspect_pixel."""
    p = Project(project)
    meta = p.view(revision, az=az, el=el, res=res, clip=clip, level=level,eye=eye,fov=fov,night=night,samples=1 if level==1 else 5)
    path = p.path(revision) / (meta["id"] + ".png")
    return [
        pack(meta),
        Image(path=str(path.with_suffix(".mask.png") if mask else path)),
    ]


@tool()
def section_view(
    project: str, revision: int, axis: Literal["x", "y", "z"], level: int
) -> list:
    """Cut through an interior in block coordinates and look perpendicular to the cut."""
    p = Project(project)
    _, o, size = codec.load(p.file(revision))
    i = "xyz".index(axis)
    bounds = list(o) + [v + u - 1 for v, u in zip(o, size)]
    if i == 2:
        bounds[i] = level
    else:
        bounds[i + 3] = level
    return render_views(project, revision, [90, 0, 0][i], [0, 90, 0][i], 720, bounds)


@tool()
def inspect_pixel(project: str, revision: int, view_id: str, x: int, y: int,
                  crop: list[int] | None = None, display: list[int] | None = None) -> dict:
    """Pick the centre ray of a verified offline view. Optional crop [left,top,width,height]
    in original pixels and display [width,height] map a scaled crop back to the source.
    The nearest surface, including glass, owns the pick. Behind reports the next opaque hit.
    """
    from .inspection import pick
    return pick(Project(project), revision, valid(view_id), x, y, crop, display)


@tool()
def check_geometry(project: str, revision: int) -> dict:
    """Check clear zones and walking headroom offline. Real movement needs Studio."""
    return Project(project).check(revision)


@tool()
def review_record(
    project: str,
    revision: int,
    scope: str,
    improved: bool,
    passed: bool,
    reason: str,
    key: str,
) -> dict:
    """Record evidence-based decision; passed requires Studio. Three consecutive failures end this scope."""
    return Project(project).review(revision, scope, improved, passed, reason, key)


@tool()
def job_submit(
    project: str,
    revision: int,
    action: Literal["build", "view", "check", "validate", "lab", "districts"],
    args: dict,
    key: str,
) -> dict:
    """Persist and launch a task. For validate provide anchor [x,y,z] and cam with optional relative at, yaw, pitch, time."""
    if action == "validate":
        args = {"anchor": args.get("anchor", [0, -59, 0]), "cam": args.get("cam", {})}
    return Project(project).enqueue(revision, action, args, key)


@tool()
def job_status(
    project: str, key: str, operation: Literal["status", "cancel", "resume"] = "status"
) -> dict:
    """Read or resume a persistent task. Cancellation stops at task boundaries."""
    return Project(project).job(key, operation)


@tool()
def studio_start() -> dict:
    """Start the dedicated isolated local client, or report its existing session."""
    with world.exclusive():
        return world.start()


@tool()
def studio_capture(
    at: list[float] | None = None,
    yaw: float = 0,
    pitch: float = 0,
    time_of_day: int = 3200,
) -> Image:
    """Capture the Minecraft client. Optional absolute camera position for Studio only."""
    with world.exclusive():
        return Image(path=str(world.capture(at, yaw, pitch, time_of_day)))


@tool()
def studio_walk(points: list[list[float]]) -> dict:
    """Test a route with normal player movement. First absolute foot coordinate is the starting pose."""
    with world.exclusive():
        return world.walk(points)


@tool()
def studio_stop() -> dict:
    """Close the dedicated BigBangBuilder Studio instance only."""
    with world.exclusive():
        return world.rpc("client", "stop")


@tool()
def world_capabilities(destination: str) -> dict:
    """Show connection type and supported operations for an enrolled external world."""
    return ops.target(destination).cap


@tool()
def world_snapshot(destination: str, positions: list[list[int]]) -> list[str]:
    """Inspect a bounded list of world positions. Observer mode is read only."""
    if len(positions) > 2048:
        raise ValueError("Use smaller samples")
    return ops.target(destination).snapshot(positions)


@tool()
def world_preview(
    project: str,
    revision: int,
    destination: str,
    anchor: list[int],
    baseline: str | None = None,
) -> dict:
    """Plan publication of a reviewed revision. Provide prior receipt key for updates."""
    return ops.preview(Project(project), revision, destination, anchor, baseline)


@tool()
def world_apply(project: str, preview: str) -> dict:
    """Apply exact approved preview only on explicit authorization. Includes previously previewed reversals."""
    return ops.apply(Project(project), preview)


@tool()
def timelapse_preview(
    project: str,
    revision: int,
    destination: str,
    anchor: list[int],
    batch_limit: int = 24,
) -> dict:
    """Prepare the smaller approved batches for a timelapse on an enrolled Fabric server."""
    if ops.destination_config(destination)["mode"] != "fabric":
        raise ValueError("Timelapse requires a Fabric destination")
    return ops.preview(
        Project(project), revision, destination, anchor, batch_limit=batch_limit
    )


@tool()
def timelapse_record(
    project: str,
    revision: int,
    client: str,
    camera: list[float],
    anchor: list[int] | None = None,
    preview: str | None = None,
    interval: float = 0.25,
) -> dict:
    """Record a live MP4. Supply a Studio anchor or an explicitly approved timelapse preview."""
    return timelapse.record(
        Project(project), revision, client, camera, anchor, preview, interval
    )


@tool()
def world_revert(project: str, receipt: str) -> dict:
    """Preview a partial undo preserving others' later changes. Use world_apply separately."""
    return ops.reverse(Project(project), receipt)


@tool()
def inspection_plan(project: str, revision: int) -> dict:
    """List all lots, rooms, parts and routes in this revision, including unanswered checks."""
    from .inspection import coverage

    return coverage(Project(project), revision)


@tool()
def inspection_record(
    project: str,
    revision: int,
    items: list[str],
    status: Literal["passed", "blocked", "pending"],
    reason: str,
    views: list[str],
) -> dict:
    """Attach observed findings to specific items. Routes require recorded Studio movement."""
    from .inspection import inspect

    return inspect(Project(project), revision, items, status, reason, views)


@tool()
def studio_worldedit_test(
    project: str, revision: int, anchor: list[int], angle: int = 0
) -> dict:
    """Paste only in the local Studio with WorldEdit and compare states of filled blocks."""
    with world.exclusive():
        p = Project(project)
        world.start()
        return p.record(
            revision, "worldedit", world.we_test(p.file(revision), anchor, angle)
        )


@tool()
def studio_result(project: str, revision: int, route: str | None = None) -> list:
    """Inspect the latest Studio overview or the actual endpoint of a route. Includes trace path."""
    from pathlib import Path

    result = json.loads(Project(project).latest_test(revision)["data"])
    if not result.get("capture"):
        return [pack(result)]
    shot = Path(result["capture"])
    if route:
        if route not in result["routes"]:
            raise KeyError(route)
        shot = shot.with_name(valid(route) + ".png")
        result["trace"] = str(shot.with_suffix(".json"))
    return [pack(result), Image(path=str(shot))]


@tool()
def world_observe(destination: str) -> Image:
    """Request a screenshot from an enrolled, read-only Fabric observer."""
    w = ops.target(destination)
    if w.channel != "client":
        raise PermissionError("Observer only")
    result = world.rpc(
        "client",
        "capture",
        w.spool,
        timeout=25,
        server=w.id,
        dimension=w.cap["dimension"],
    )
    import re

    if not re.fullmatch(r"[a-f0-9-]+\.png", result["image"]):
        raise ValueError("Image path")
    return Image(path=str(w.spool / result["image"]))


@tool()
def worldedit_package(project: str, revision: int) -> dict:
    """Export assembled schematic and surviving pieces separately with placement metadata."""
    from .package import bundle

    return bundle(Project(project), revision)


@tool()
def revision_compare(project: str, before: int, after: int) -> dict:
    """Count changed blocks by named component and give sample coordinates and exact diff path."""
    from .package import compare

    return compare(Project(project), before, after)


@tool()
def component_view(
    project: str,
    revision: int,
    component: str,
    margin: int = 1,
    az: float = 34,
    el: float = 25,
) -> list:
    """Look closely at one component plus immediate surroundings for inspection."""
    coords = [
        pos
        for pos, k in Project(project).owners(revision).items()
        if k == component or k.startswith(component + "/")
    ]
    if not coords or not 0 <= margin <= 24:
        raise ValueError("Unavailable component or invalid margin")
    bounds = [min(v) - margin for v in zip(*coords)] + [
        max(v) + margin for v in zip(*coords)
    ]
    return render_views(project, revision, az, el, 640, bounds)


from . import architect
api.register(app)
architect.register(app)

if __name__ == "__main__":
    app.run()
