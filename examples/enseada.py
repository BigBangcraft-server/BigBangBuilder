"""Compose the port, a rising bridge across a channel, and the tower in one build."""

from bbb.store import Project
from examples.porto import demo, harbor, lighthouse


def coast():
    s = harbor()
    s.update(origin=[-24, -3, -3], size=[49, 55, 91], seed=42)
    s["parts"][:0] = [
        {
            "kind": "box",
            "id": "shore",
            "block": "stone",
            "at": [-24, -3, -3],
            "to": [48, 2, 49],
        },
        {
            "kind": "box",
            "id": "channel",
            "block": "blue_stained_glass",
            "at": [-24, -3, 47],
            "to": [48, 0, 40],
        },
        {
            "kind": "cylinder",
            "id": "cliff",
            "block": ["stone", "tuff", "andesite"],
            "at": [0, -2, 73],
            "radius": 14,
            "height": 5,
        },
        {
            "kind": "cylinder",
            "id": "clifftop",
            "block": "moss_block",
            "at": [0, 3, 73],
            "radius": 13,
            "height": 1,
        },
    ]
    s["parts"].append(
        dict(
            kind="bridge",
            id="ponte",
            path=[[0, 0, 41], [0, 0, 46], [0, 3, 55], [0, 3, 60]],
            radius=1,
            drop=3,
            block="spruce_planks",
        )
    )
    t = lighthouse()
    for part in t["parts"]:
        part["at"] = [v + d for v, d in zip(part.get("at", [0, 0, 0]), [0, 4, 61])]
        part["id"] = "farol-" + part["id"]
        s["parts"].append(part)
    s["lots"].append(dict(id="farol", bounds=[-12, 61, 12, 85], district="costa"))
    s["rooms"] = [dict(id="galeria", part="farol-gallery")]
    s["routes"]["travessia"] = [[0, 0, 20], [0, 39, 78]]
    from bbb.design import compile_model, route

    data = compile_model(s, None).blocks
    approach = route(data, [0, 0, 20], [0, 3, 61])
    if not approach:
        raise ValueError("No bridge route")
    s["waypoints"] = {
        "travessia": approach[:-1]
        + [[x, y + 4, z + 61] for x, y, z in t["waypoints"]["varanda"]]
    }
    return s


if __name__ == "__main__":
    demo("enseada", coast())
    p = Project("enseada")
    r = p.revision()[0]
    print(
        p.enqueue(
            r,
            "validate",
            dict(
                anchor=[-92, -59, -110], cam={"at": [32, 50, 2], "yaw": 40, "pitch": 42}
            ),
            "test" + str(r),
        )
    )
