"""Read-only project handoff. Recommendations never grant approval or run a job."""

import json
from functools import lru_cache

from . import city, graph, inspection


def _districts(p, r, plan, progress):
    folder = p.path(r) / "districts"
    n = plan["side"] // plan["edge"]
    # Sparse projects may have a huge extent. Visit existing directories only.
    known = set()
    blocked = []
    if folder.is_dir():
        for entry in folder.iterdir():
            x, _, z = entry.name.partition("_")
            if not (x.isdecimal() and z.isdecimal() and entry.is_dir()):
                continue
            i, j = int(x), int(z)
            if i >= n or j >= n or entry.name != f"{i}_{j}":
                continue
            if (entry / "blocked.json").exists():
                blocked.append((j, i))
            elif not (entry / "tile.json").is_file():
                continue
            known.add(j * n + i)
    blocked.sort()
    sample = [city.tile_status(folder, i, j) for j, i in blocked[:12]]
    cursor = 0
    while cursor in known:
        cursor += 1
    if cursor < n * n:
        action = {"tool": "region_compile", "i": cursor % n, "j": cursor // n}
    elif blocked:
        action = {"tool": "district_page", "reason": "resolve_blocked_regions"}
    elif n > 128:
        action = {"tool": "district_page", "reason": "sparse_project"}
    elif (
        (folder / "city.zip").is_file()
        and (folder / "manifest.json").is_file()
        and (progress or {}).get("phase", "complete") == "complete"
    ):
        action = {"tool": "district_page", "reason": "inspect_compiled_regions"}
    else:
        action = {
            "tool": "job_submit",
            "action": "districts",
            "args": {},
            "needs_key": True,
        }
    return {
        "blocked": sample,
        "blocked_count": len(blocked),
        "next_action": action,
        "regions": {
            "compiled": len(known) - len(blocked),
            "pending": n * n - len(known),
            "total": n * n,
        },
    }


def _building(p, r, nodes):
    items = inspection.coverage(p, r)["items"]
    blocked = [k for k, v in items.items() if v["status"] == "blocked"]
    geometry = p.row(
        "select data from evidence where rev=? and kind='geometry' order by rowid desc limit 1",
        r,
    )
    issues = json.loads(geometry.get("data", "{}")).get("issues", [])
    reasons = {k: items[k]["reason"] for k in blocked}
    for i, issue in enumerate(issues):
        name = "route/" + issue[9:] if issue.startswith("no route ") else f"clear/{i}"
        if name not in reasons:
            blocked.append(name)
            reasons[name] = issue

    @lru_cache(None)
    def held(key):
        if key == "project":
            return False
        if key in reasons or held(items[key]["parent"]):
            return True
        if key.startswith("part/"):
            return any(held("part/" + dep) for dep in nodes[key[5:]]["depends"])
        return False

    pending = [
        k
        for k in items
        if k != "whole" and items[k]["status"] == "pending" and not held(k)
    ]
    if not (p.path(r) / "build.schem").is_file():
        action = {"tool": "build_compile"}
    elif not geometry:
        action = {"tool": "check_geometry"}
    elif pending:
        action = {"tool": "inspection_plan", "focus": pending[0]}
    elif issues:
        action = {"tool": "check_geometry", "reason": "resolve_geometry"}
    elif blocked:
        action = {"tool": "coverage_page", "reason": "resolve_blocked_items"}
    elif items["whole"]["status"] == "pending":
        action = {"tool": "inspection_plan", "focus": "whole"}
    else:
        action = {"tool": "quality_report"}
    return {
        "blocked": [
            {
                "item": k,
                "reason": reasons[k][:200],
                **(
                    {"inherited_from": items[k]["inherited_from"]}
                    if "inherited_from" in items.get(k, {})
                    else {}
                ),
            }
            for k in blocked[:12]
        ],
        "blocked_count": len(blocked),
        "next_action": action,
    }


def resume(p):
    if not p.row("select 1 from rev limit 1"):
        return {
            "revision": 0,
            "changed": [],
            "components": 0,
            "recipe": None,
            "districts": None,
            "progress": None,
            "winner": {},
            "jobs": [],
            "blocked": [],
            "blocked_count": 0,
            "next_action": {
                "tool": "brief_set",
                "parent": 0,
                "needs_key": True,
                "needs_design": True,
            },
        }
    r, s = p.revision()
    index = p.path(r) / "graph.json"
    delta = json.loads(index.read_bytes()) if index.exists() else graph.index(s)
    path = p.path(r) / "districts/progress.json"
    progress = json.loads(path.read_bytes()) if path.exists() else None
    plan = s.get("district_plan")
    todo = _districts(p, r, plan, progress) if plan else _building(p, r, delta["nodes"])
    jobs = p.all(
        "select id,rev,state,action from jobs where client=? order by rowid desc limit 12",
        p.client,
    )
    active = p.row(
        "select id from jobs where client=? and rev=? and state in ('running','queued') "
        "order by rowid desc limit 1",
        p.client,
        r,
    )
    if active:
        todo["next_action"] = {
            "tool": "job_status",
            "key": active["id"],
            "operation": "status",
        }
    return dict(
        revision=r,
        changed=delta["dirty"][:60],
        components=len(delta["nodes"]),
        recipe=s.get("script"),
        districts=plan,
        progress=progress,
        winner=p.row(
            "select winner from review where scope='release' order by id desc limit 1"
        ),
        jobs=jobs,
        **todo,
    )
