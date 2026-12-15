"""Protocol v2 extensions. Shared tools require no client-specific UI."""

import json
from typing import Literal

from . import operations as ops
from . import __version__, palette, spatial, runtime
from .store import Project, valid


def register(app):
    @app.tool()
    def builder_capabilities() -> dict:
        """Find the available workflows. Images are optional."""
        return dict(
            protocol=2,
            runtime=runtime.features(),
            version=__version__,
            architecture=[
                "script_register",
                "design_validate",
                "proposal_select",
                "site_adapt",
                "package_export",
                "district_plan",
                "region_compile",
                "region_update",
                "district_export",
                "quality_report",
            ],
            transport="stdio",
            scope="local",
            coordinate_order="x y z",
            north="-z",
            text=[
                "project_open",
                "project_resume",
                "project_page",
                "spatial_section",
                "spatial_conflicts",
                "component_edit",
                "build_compile",
                "lab_validate",
            ],
            delivery=[
                "world_capabilities",
                "palette_resolve",
                "variant_changes",
                "world_preview",
                "world_apply",
                "world_revert",
            ],
            limits=dict(page_items=256, page_bytes=24576, terrain_cells=8192),
        )

    @app.tool()
    def project_page(
        project: str,
        revision: int,
        group: Literal["components", "geometry", "routes", "lots", "rooms", "clear"],
        component: str | None = None,
        cursor: str | None = None,
        limit: int = 64,
    ) -> dict:
        """Browse the shared design. Use geometry with a component id for block rows."""
        return spatial.project_page(
            Project(project), revision, group, cursor, limit, component
        )

    @app.tool()
    def spatial_section(
        project: str,
        revision: int,
        low: list[int],
        high: list[int],
        axis: Literal["x", "y", "z"] = "y",
        cursor: str | None = None,
        limit: int = 64,
    ) -> dict:
        """Text plan or elevation. Look along increasing axis. Inclusive local xyz corners."""
        return spatial.section(
            Project(project), revision, low, high, axis, cursor, limit
        )

    @app.tool()
    def spatial_conflicts(
        project: str, revision: int, cursor: str | None = None, limit: int = 64
    ) -> dict:
        """Locate blocked clearance volumes by position, component and obstructed routes."""
        return spatial.conflicts(Project(project), revision, cursor, limit)

    @app.tool()
    def terrain_inspect(destination: str, low: list[int], high: list[int]) -> dict:
        """Height and surface block in each loaded column of an authorized world box."""
        return spatial.terrain(ops.target(destination), low, high)

    @app.tool()
    def block_registry(
        destination: str, search: str = "", cursor: str | None = None, limit: int = 64
    ) -> dict:
        """Search the exact block catalog and local permission list."""
        raw, allowed, token = palette.catalog(ops.target(destination))
        rows = (
            {"block": v, "listed": v in allowed} for v in sorted(raw) if search in v
        )
        return dict(
            catalog=token,
            **spatial.page(rows, [destination, token, search], cursor, limit),
        )

    @app.tool()
    def palette_resolve(project: str, revision: int, destination: str) -> dict:
        """Compile and read back a destination variant. Missing materials block that variant."""
        return palette.resolve(
            Project(project), revision, ops.target(destination), destination
        )

    @app.tool()
    def variant_changes(
        project: str, variant: str, cursor: str | None = None, limit: int = 64
    ) -> dict:
        """List every substituted or unresolved position and reason for a variant."""
        p = Project(project)
        row = p.row("select rev from variants where id=?", valid(variant))
        if not row:
            raise ValueError("Unknown variant")
        changes = json.loads(
            (p.path(row["rev"]) / "variants" / variant / "changes.json").read_bytes()
        )

        def stream():
            for group in changes:
                points = group.pop("positions")
                for pt in points:
                    yield dict(**group, position=pt)

        return spatial.page(stream(), [project, variant], cursor, limit)

    @app.tool()
    def lab_validate(
        project: str,
        revision: int,
        destination: str,
        anchor: list[int],
        trial: str | None = None,
        verify: bool = False,
    ) -> dict:
        """Apply only in a paired test Studio. For long tests prefer job_submit action lab. Verify after restart using same trial."""
        p = Project(project)
        return ops.lab_test(p, revision, destination, anchor, trial, verify)

    @app.tool()
    def lab_walk(destination: str, points: list[list[float]]) -> dict:
        """Walk ordered foot positions in a paired private Studio. Never moves a public player."""
        with ops.paired_lab(destination) as lab:
            return lab.walk(points)

    @app.tool()
    def lab_capture(
        destination: str,
        at: list[float] | None = None,
        yaw: float = 0,
        pitch: float = 0,
    ) -> list:
        """Capture the paired private client at a chosen camera pose."""
        from mcp.server.fastmcp import Image

        with ops.paired_lab(destination) as lab:
            return [Image(path=str(lab.capture(at, yaw, pitch)))]

    @app.tool()
    def lab_result(
        project: str, revision: int, trial: str, route: str | None = None
    ) -> dict:
        """Read a textual test result, or a route with the recorded positions."""
        p = Project(project)
        folder = p.path(revision) / "labs" / valid(trial)
        report = json.loads((folder / "report.json").read_bytes())
        if not route:
            return report
        if route not in report["routes"]:
            raise ValueError("Unknown route")
        return json.loads((folder / (valid(route) + ".json")).read_bytes())
