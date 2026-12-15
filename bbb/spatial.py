"""Bounded text queries. All returned positions are relative to the paste anchor."""

import itertools
import math

from . import codec, design, world
from .store import pack


def page(items, identity, cursor=None, limit=64):
    if not 1 <= limit <= 256:
        raise ValueError("limit must be 1..256")
    token = world.digest(pack(identity).encode())[:24]
    offset = 0
    if cursor:
        prefix, _, v = cursor.partition(".")
        if prefix != token or not v.isdecimal():
            raise ValueError("STALE_CURSOR: restart this query")
        offset = int(v)
    rows = []
    used = 0
    for item in itertools.islice(items, offset, None):
        size = len(pack(item).encode())
        if size > 24576:
            raise ValueError("Select a smaller field or component")
        if len(rows) >= limit or used + size > 24576:
            return dict(items=rows, next=f"{token}.{offset + len(rows)}")
        rows.append(item)
        used += size
    return dict(items=rows, next=None)


def project_page(p, r, group, cursor=None, limit=64, component=None):
    r, s = p.revision(r)
    entries = s.get("parts", []) + s.get("manual", [])
    if group == "components":
        rows = (
            {
                **{
                    k: v
                    for k, v in item.items()
                    if k not in ["rows", "columns", "path", "expected", "ops"]
                },
                **{
                    k + "_count": len(item[k])
                    for k in ["rows", "columns", "path", "expected", "ops"]
                    if k in item
                },
            }
            for item in entries
        )
    elif group == "geometry":
        part = next(i for i in entries if i["id"] == component)
        rows = part.get("rows", part.get("columns", part.get("path", part.get("ops", []))))
    elif group == "routes":
        rows = sorted(s.get("routes", {}).items())
    elif group in ("lots", "clear", "rooms"):
        rows = s.get(group, [])
    else:
        raise ValueError("Unknown group")
    return dict(revision=r, **page(rows, [p.name, r, group, component], cursor, limit))


def section(p, r, low, high, axis="y", cursor=None, limit=64):
    r, s = p.revision(r)
    if not (len(low) == len(high) == 3 and axis in ("x", "y", "z")):
        raise ValueError("xyz required")
    for a, b, o, n in zip(low, high, s["origin"], s["size"]):
        if not o <= a <= b < o + n:
            raise ValueError("Outside design")
    u, v, d = {"y": (0, 2, 1), "z": (0, 1, 2), "x": (2, 1, 0)}[axis]
    if high[u] - low[u] >= 128 or high[d] - low[d] >= 256:
        raise ValueError("Narrow section to 128 by 256")
    blocks, _, _ = codec.load(p.file(r))
    owners = p.owners(r)

    def scan():
        for j in range(low[v], high[v] + 1):
            line = []
            first = []
            for i in range(low[u], high[u] + 1):
                q = [0, 0, 0]
                q[u] = i
                q[v] = j
                for k in range(low[d], high[d] + 1):
                    q[d] = k
                    pos = tuple(q)
                    if pos in blocks:
                        first.append([*q, blocks[pos], owners[pos]])
                        line.append("#")
                        break
                else:
                    line.append(".")
            yield dict(row=j, map="".join(line), first_hit=first)

    return dict(
        revision=r,
        axes=["xyz"[i] for i in (u, v, d)],
        bounds=[low, high],
        legend={"#": "occupied", ".": "empty"},
        **page(scan(), [p.name, r, low, high, axis], cursor, limit),
    )


def conflicts(p, r, cursor=None, limit=64):
    r, s = p.revision(r)
    blocks, _, _ = codec.load(p.file(r))
    owners = p.owners(r)

    def problems():
        for i, zone in enumerate(s.get("clear", [])):
            for pt in design.points(*zone):
                if pt in blocks:
                    yield dict(
                        code="CLEARANCE",
                        zone=i,
                        position=pt,
                        state=blocks[pt],
                        component=owners[pt],
                        action="move component or edit local cell",
                    )
        for name, (a, b) in s.get("routes", {}).items():
            if not design.route(blocks, a, b):
                yield dict(
                    code="NO_PATH",
                    route=name,
                    start=a,
                    end=b,
                    action="inspect floor and headroom",
                )

    return dict(revision=r, **page(problems(), [p.name, r, "conflicts"], cursor, limit))


def terrain(w, low, high):
    if (
        len(low) != 3
        or len(high) != 3
        or any(a > b for a, b in zip(low, high))
        or math.prod(b - a + 1 for a, b in zip(low, high)) > 8192
    ):
        raise ValueError("Use an inclusive box of up to 8192 positions")
    if (high[0] - low[0] + 1) * (high[2] - low[2] + 1) > 256:
        raise ValueError("Use up to 256 columns")
    points = list(design.points(low, high))
    heights = {}
    for (x, y, z), state in zip(points, w.snapshot(points), strict=True):
        if state != codec.AIR:
            heights[x, z] = [x, z, y, state]
    return dict(
        server=w.id,
        bounds=[low, high],
        columns=list(heights.values()),
        empty="no solid in the requested range",
    )
