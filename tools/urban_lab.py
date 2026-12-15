"""Validate the actual city against the isolated 512-block Fabric or Paper laboratories."""

import json, sys, shutil, time
from pathlib import Path
from bbb import studio, codec, store, operations, city, world, palette


def run(mode, platform="fabric"):
    if platform not in ("fabric", "paper"):
        raise ValueError(platform)
    paper = platform == "paper"
    if mode not in {"apply", "verify"}:
        raise ValueError(mode)
    failures = []
    root = Path("local/v1/paper-urban" if paper else "local/v1/urban").resolve()
    lab = studio.Lab(root / ("spool" if paper else "bbb"))
    if paper:
        if (
            lab.w.id != "paper-lab"
            or not lab.w.cap.get("lab")
            or lab.w.cap["version"] != "26.3"
            or lab.client("cap")["server"] != "127.0.0.1:25693"
            or lab.w.cap["regions"]
            != [dict(min=[-256, -62, -256], max=[255, 100, 255], mode="auto")]
        ):
            raise PermissionError("Dedicated 26.3 urban laboratory required")
    elif (
        lab.w.id != "studio"
        or lab.w.cap["mode"] != "studio"
        or lab.w.cap["version"] != "1.21.1"
    ):
        raise PermissionError("Isolated 1.21.1 Studio required")
    folder, plan = city.city_root(store.Project("Valdoria512"), 1)
    manifest = json.loads((folder / "manifest.json").read_bytes())
    proof = root / "proof"
    proof.mkdir(exist_ok=True)
    started = time.monotonic()
    for item in manifest["tiles"]:
        i, j = item["tile"]
        name = f"{i}_{j}"
        x, y, z = 64 * i - 256, -58, 64 * j - 256
        journal = proof / (name + ".json")
        confirmed = proof / (name + ".verified")
        path = folder / name / "build.schem"
        if store.hash_file(path) != item["hash"]:
            raise ValueError("Changed regional file")
        variant = None
        if paper:
            child = store.Project(item["project"])
            try:
                if store.hash_file(child.file(item["revision"])) != item["hash"]:
                    raise ValueError("Wrong child source")
                if mode == "apply" and not confirmed.exists():
                    variant = palette.resolve(
                        child, item["revision"], lab.w, "paper-urban"
                    )
                    if variant["pending"]:
                        raise ValueError(variant["pending"])
                    codec.atomic(
                        proof / (name + ".variant"), store.pack(variant).encode()
                    )
                else:
                    variant = json.loads((proof / (name + ".variant")).read_bytes())
                blocks, _, _ = palette.read(
                    child, variant["variant"], lab.w, revision=item["revision"]
                )
            finally:
                child.db.close()
        else:
            blocks, _, _ = codec.load(path)
        desired = operations.shift(blocks, [x, y, z])
        if (
            mode == "apply"
            and confirmed.exists()
            and json.loads(confirmed.read_bytes())["hash"] == item["hash"]
            and json.loads(confirmed.read_bytes()).get("variant")
            == (variant or {}).get("variant")
        ):
            continue
        lab.pose([x + 32, -10, z + 32], pitch=70)
        if mode == "apply":
            plan = (
                json.loads(journal.read_bytes())
                if journal.exists()
                else lab.w.plan(desired, {})
            )
            if plan["conflicts"]:
                raise ValueError("Occupied lab")
            lab.w.execute(plan, journal)
        observed = lab.w.snapshot(desired)
        conflicts = [
            (pos, now, desired[pos])
            for pos, now in zip(desired, observed, strict=True)
            if not world.equal(now, desired[pos])
        ]
        print(name, len(blocks), len(conflicts), conflicts[:2], flush=True)
        data = dict(
            hash=item["hash"],
            variant=(variant or {}).get("variant"),
            target_hash=(variant or {}).get("sha256", item["hash"]),
            platform=platform,
            version=lab.w.cap["version"],
            blocks=len(blocks),
            differences=len(conflicts),
            mode=mode,
            seconds=time.monotonic() - started,
        )
        codec.atomic(
            confirmed if not conflicts else proof / (name + ".issue"),
            store.pack(data).encode(),
        )
        if conflicts:
            failures.append(name)
        else:
            (proof / (name + ".issue")).unlink(missing_ok=True)
    for i, j in [(3, 3), (2, 2), (7, 2), (1, 6)]:
        x, z = 64 * i - 256, 64 * j - 256
        lab.pose([x + 62, -19, z - 13], yaw=31, pitch=36)
        time.sleep(2)
        shutil.copyfile(lab.capture(), proof / f"{i}_{j}.png")
    for x, z, dx, dz in [(-32, -8, 0, 16), (-8, -32, 16, 0)]:
        result = lab.walk(
            [[x + a * dx / 16 + 0.5, -57, z + a * dz / 16 + 0.5] for a in range(17)]
        )
        codec.atomic(proof / f"walk-{x}.json", store.pack(result).encode())
        print("walk", x, z, result["passed"], flush=True)
        if not result["passed"]:
            failures.append(f"walk-{x}")
    if failures:
        raise RuntimeError(failures)


if __name__ == "__main__":
    run(*sys.argv[1:])
