"""Coverage per immutable revision. A blocked district never stops independent checks."""

import json


def items(p, r):
    _, s = p.revision(r)
    groups = {"whole": "project"}
    for lot in s.get("lots", []):
        district = "district/" + lot["district"]
        groups[district] = "whole"
        groups["lot/" + lot["id"]] = district
    for part in s["parts"] + s.get("manual", []):
        key = part["id"]
        name = "part/" + key
        groups[name] = "lot/" + key if "lot/" + key in groups else "whole"
        if part["kind"] == "house":
            groups["room/" + key] = name
    for room in s.get("rooms", []):
        groups["room/" + room["id"]] = "part/" + room["part"]
    for key in s.get("routes", {}):
        groups["route/" + key] = "whole"
    if any(parent != "project" and parent not in groups for parent in groups.values()):
        raise ValueError("Unknown room parent")
    return groups


def latest_inspections(p, r):
    latest = {}
    for row in p.all(
        "select data from evidence where rev=? and kind in ('inspection','inherited_block') order by rowid",
        r,
    ):
        d = json.loads(row["data"])
        for k in d["items"]:
            latest[k] = d
    return latest


def unresolved(p, parent, spec, graph):
    """Snapshot only unresolved objections on unchanged parts, rooms and lots."""
    objections = {
        k: v
        for k, v in latest_inspections(p, parent).items()
        if v.get("status") == "blocked"
    }
    if not objections:
        return
    _, prior = p.revision(parent)
    if any(prior.get(k) != spec.get(k) for k in ("origin", "size", "terrain")):
        return
    stable = set(graph["nodes"]).difference(graph["dirty"])
    keep = {"part/" + name for name in stable}
    keep.update(
        "room/" + name for name in stable if graph["nodes"][name]["kind"] == "house"
    )
    for group, field in (("rooms", "part"), ("lots", "id")):
        before = {item["id"]: item for item in prior.get(group, [])}
        for item in spec.get(group, []):
            if item[field] in stable and before.get(item["id"]) == item:
                keep.add(group[:-1] + "/" + item["id"])
    for key, item in objections.items():
        if key in keep:
            yield {
                "items": [key],
                "status": "blocked",
                "reason": item.get("reason", ""),
                "inherited_from": item.get("inherited_from", parent),
                "views": [],
            }


def coverage(p, r):
    groups = items(p, r)
    latest = latest_inspections(p, r)
    verified = p.latest_test(r)
    done = json.loads(verified.get("data", "{}")).get("routes", {})
    result = {}
    for k, parent in groups.items():
        item = latest.get(k, {})
        state = item.get("status", "pending")
        if k.startswith("route/"):
            route = done.get(k[6:])
            if route:
                state = "passed" if route["passed"] else "blocked"
            elif state == "passed":
                state = "pending"
        result[k] = dict(
            parent=parent,
            status=state,
            reason=item.get("reason", ""),
            views=item.get("views", []),
        )
        if "inherited_from" in item:
            result[k]["inherited_from"] = item["inherited_from"]
    pending = [k for k, v in result.items() if v["status"] != "passed"]
    return dict(revision=r, complete=not pending, pending=pending, items=result)


def inspect(p, r, keys, status, reason, views):
    groups = items(p, r)
    if not keys or not reason.strip() or not set(keys) <= groups.keys():
        raise ValueError("Specify items and observations")
    if status not in ["passed", "blocked", "pending"]:
        raise ValueError("Invalid status")
    if status == "passed" and not views:
        raise ValueError("Missing evidence")
    actual = {
        json.loads(x["data"])["id"]
        for x in p.all("select data from evidence where rev=? and kind='view'", r)
    }
    if not set(views) <= actual:
        raise ValueError("Use views from the same revision")
    return p.record(
        r, "inspection", dict(items=keys, status=status, reason=reason, views=views)
    )


def source_pixel(res, x, y, crop=None, display=None):
    """Transform pixel centres with integer math. A 3-D clip is independent of this 2-D crop."""
    if crop is None:
        crop = [0, 0, res, res]
    if len(crop) != 4 or not all(type(i) is int for i in crop):
        raise ValueError("Expected integer crop [left, top, width, height]")
    left, top, w, h = crop
    if min(left, top) < 0 or min(w, h) < 1 or left + w > res or top + h > res:
        raise ValueError("Crop outside source image")
    if display is None:
        display = [w, h]
    if len(display) != 2 or any(type(i) is not int or i < 1 for i in display):
        raise ValueError("Invalid display size")
    dw, dh = display
    if not 0 <= x < dw or not 0 <= y < dh:
        raise ValueError("Pixel outside display")
    return left + (2 * x + 1) * w // (2 * dw), top + (2 * y + 1) * h // (2 * dh)


def pick(p, r, label, x, y, crop=None, display=None):
    from . import codec, render, world
    from .store import hash_file, pack, valid

    r, spec = p.revision(r)
    image = p.path(r) / (valid(label) + ".png")
    row = p.row(
        "select data from evidence where rev=? and kind='view' and json_extract(data,'$.id')=? order by rowid desc limit 1",
        r,
        label,
    )
    info = json.loads(row.get("data", "{}"))
    stale = "Stale or unverified view. Render this revision again."
    if (
        info.get("pick_version") != 2
        or info.get("project") != p.name
        or info.get("revision") != r
    ):
        raise ValueError(stale)
    source = p.file(r)
    if (
        info["design"] != world.digest(pack(spec).encode())
        or info["schematic"] != hash_file(source)
        or info["owners"] != hash_file(p.path(r) / "owners.z")
        or info["resources"] != render.resources()
    ):
        raise ValueError(stale)
    for suffix in (".png", ".mask.png", ".npz"):
        file = image.with_suffix(suffix)
        if not file.is_file() or info["hashes"].get(suffix) != hash_file(file):
            raise ValueError(stale)
    x, y = source_pixel(info["res"], x, y, crop, display)
    hit = render.pixel(image, x, y)
    if not hit:
        return {"background": True, "source_pixel": [x, y]}
    states = codec.load(source)[0]
    hierarchy = items(p, r)
    attachments = {
        m["id"]: m["attached_to"] for m in spec.get("manual", []) if "attached_to" in m
    }
    for point in (hit, hit.get("behind", {})):
        if "xyz" not in point:
            continue
        pos = tuple(point["xyz"])
        point["state"] = states[pos]
        name = point["component"]
        key = "part/" + name
        path = [key]
        owner = attachments.get(name, name)
        if owner != name:
            key = "part/" + owner
            path.append(key)
        while key in hierarchy:
            key = hierarchy[key]
            path.append(key)
        point["lineage"] = path
        point["rooms"] = [
            room["id"]
            for room in spec.get("rooms", [])
            if room["part"] == owner
            and all(
                room["bounds"][i] <= v <= room["bounds"][i + 3]
                for i, v in enumerate(pos)
            )
        ]
    hit["source_pixel"] = [x, y]
    return hit
