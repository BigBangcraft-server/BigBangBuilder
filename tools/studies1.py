from pathlib import Path
from bbb import procedural, store
import json


def run(style):
    source = Path("examples/studies.py").read_text()
    project = store.Project("Study" + style.title())
    spec = procedural.register(project, source, {"style": style}, 42)
    rev = procedural.select(project, 0, "start", spec["id"])
    build = project.build(rev)
    check = project.check(rev)
    print(style, build["blocks"], check, flush=True)
    views = []
    for opts in [
        dict(az=26, el=24),
        dict(az=212, el=32, night=style == "house"),
        dict(az=0, el=60, clip=[-31, -3, -31, 31, 4 if style != "ridge" else 13, 31]),
    ]:
        views.append(project.view(rev, res=640, samples=4, **opts)["id"])
    (project.path(rev) / "study.json").write_text(
        json.dumps(dict(check=check, views=views))
    )


if __name__ == "__main__":
    for style in ["castle", "village", "house", "ridge"]:
        run(style)
