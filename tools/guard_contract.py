"""Exercise stale previews and independent rollback on private copies only."""

import json, sys, shutil
from bbb import operations as ops, store, codec
from tools.tower_lab import BASE, TRIAL, connect


def run(kind):
    lab = connect(kind)
    w = lab.w
    out = TRIAL / kind / "guard-case"
    out.mkdir(mode=0o700)
    store.HOME = ops.HOME = out / "projects"
    (out / "policies").mkdir()
    # The temporary test registry names only the disposable Studio copy.
    (out / "destinations.json").write_text(
        json.dumps({"copy": dict(server=w.id, mode="lab", folder=str(lab.root))})
    )

    def fixture(key):
        shutil.copytree(BASE / "projects" / key, store.HOME / key)
        (out / "policies" / (key + ".json")).write_text(json.dumps(dict(mode="auto")))
        return store.Project(key)

    center = fixture("CentroV1")
    hall = fixture("Prefeitura")
    anchor = [-32, 45, -160]
    other = [32, 45, -160]
    pos = (-42, 47, -158)
    new = (24, 47, -167)
    original = "minecraft:yellow_stained_glass"
    change = "minecraft:blue_stained_glass"
    saved = "minecraft:emerald_block"
    a = ops.coords(center, 5, anchor)
    b = ops.coords(hall, 2, other)
    if a[pos] != original or set(a) & set(b):
        raise ValueError("Unexpected fixtures")
    lab.pose([0, 58, -160])
    if set(w.snapshot(a)) != {codec.AIR} or set(w.snapshot(b)) != {codec.AIR}:
        raise ValueError("Occupied plot")

    def edit(point, old, v, key):
        plan = w.plan({point: v}, {point: old})
        assert not plan["conflicts"] and len(plan["rows"]) == 1
        w.execute(plan, out / (key + ".json"))

    edit(pos, codec.AIR, original, "seed")
    proposal = ops.preview(center, 5, "copy", anchor)
    independent = ops.preview(hall, 2, "copy", other)
    assert (
        proposal["protected"] == 1
        and not proposal["conflicts"]
        and not independent["conflicts"]
    )
    edit(pos, original, change, "manual-before")
    try:
        ops.apply(center, proposal["preview"])
    except RuntimeError as exc:
        if "PREVIEW_STATE_CHANGED" not in str(exc):
            raise
    else:
        raise ValueError("Stale preview accepted")
    observed = w.snapshot(a)
    assert observed.count(codec.AIR) == len(a) - 1 and w.snapshot([pos]) == [change]
    recheck = ops.preview(center, 5, "copy", anchor)
    assert recheck["conflicts"] == 1
    ops.apply(hall, independent["preview"])
    assert ops.apply(hall, independent["preview"])["already_applied"]
    before = w.snapshot([new])[0]
    edit(new, before, saved, "manual-after")
    undo = ops.reverse(hall, independent["preview"])
    assert undo["protected"] == 1
    ops.apply(hall, undo["preview"])
    after = w.snapshot(b)
    assert after.count(codec.AIR) == len(b) - 1 and w.snapshot([pos, new]) == [
        change,
        saved,
    ]
    result = dict(
        platform=kind,
        version=w.cap["version"],
        simulated_edits=2,
        stale_preview_stopped=True,
        changed_before_preview_applied=0,
        conflicts_on_retry=recheck["conflicts"],
        independent_blocks=independent["blocks"],
        reverted=undo["blocks"],
        preserved=2,
        observed=w.snapshot([pos, new]),
        endpoint=ops.endpoint_id(w),
    )
    (out / "result.json").write_text(store.pack(result))
    return result


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1])))
