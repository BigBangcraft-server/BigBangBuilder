"""Controlled snapshots of the final build in a disposable paired lab."""

import sys, time, shutil
from bbb import operations, world, store, terrain


def capture(target, revision=4):
    p = store.Project("CentroV1")
    with operations.paired_lab(target) as lab:
        out = p.path(revision) / "labs" / target
        for name, point, yaw, pitch, day in [
            ("angle", [55, 31, 24], 29, 5, 3500),
            ("evening", [53, 28, 20], 24, -2, 13400),
            ("inside", [36.5, 19, 52], 0, 6, 3500),
            ("ward", [39, 20, 53], -55, 15, 3500),
            ("garden", [7, 28, 79], -124, 6, 3500),
        ]:
            world.rpc(
                "world",
                "pose",
                lab.root,
                server=lab.w.id,
                dimension=lab.w.cap["dimension"],
                at=[point[0] - 92, point[1] + 11, point[2] + 15]
                if revision == 4
                else point,
                yaw=yaw,
                pitch=pitch,
                walk=False,
                time=day,
            )
            time.sleep(0.8)
            shutil.copyfile(lab.capture(), out / (name + ".png"))
        cap = terrain.capture(p, lab.w, [30, 15, 42], [41, 19, 52])
        print(cap)


if __name__ == "__main__":
    capture(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4)
