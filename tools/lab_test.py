"""Run a named isolated test, or verify it again after a manual restart."""

import argparse
import json

from bbb import store, studio


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("spool")
    parser.add_argument("project")
    parser.add_argument("trial")
    parser.add_argument("anchor", type=int, nargs=3)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--camera", type=json.loads, default={})
    args = parser.parse_args()
    p = store.Project(args.project)
    lab = studio.Lab(args.spool)
    report = studio.run(
        p,
        0,
        lab,
        args.anchor,
        lab.w.id,
        resume=args.trial,
        verify=args.verify,
        cam=args.camera,
    )
    if not args.verify:
        from pathlib import Path
        import shutil

        at, yaw, pitch = {
            "CentroP03": ([12, 7, -10], 32, 9),
            "Bairro": ([-19, 9, 0], -90, 19),
            "Prefeitura": ([11, 9, -22], 26, 8),
        }.get(args.project, ([10, 10, -15], 30, 15))
        camera = [a + b for a, b in zip(args.anchor, at)]
        shutil.copy(
            lab.capture(camera, yaw, pitch),
            Path(report["capture"]).parent / "facade.png",
        )
    print(report)
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
