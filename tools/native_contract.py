"""Exercise the native file protocols without a game, via native execution or an explicit emulator."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import subprocess
import tempfile


def check(folder, runner=()):
    folder = Path(folder).resolve()

    def program(name):
        exe = folder / name
        if not exe.exists():
            exe = exe.with_suffix(".exe")
        return [*runner, str(exe)]

    text = b"1 -2 0 -2 5 4 5 3\n0 -2 0 -2 2 0 2 1 0\n1 0 1 0 2 3 2 2 1\n0 0 1 -2 0 2 -2 3 0\n"
    decoded = subprocess.check_output(program("voxel"), input=text, timeout=90)
    values = struct.unpack("<100i", decoded)
    for y in range(4):
        for z in range(-2, 3):
            for x in range(-2, 3):
                expected = (
                    1
                    if y == 0
                    else 3
                    if x == 0 and z == -2 and y < 3
                    else 2
                    if 1.5 <= math.hypot(x, z) < 2.5
                    else 0
                )
                assert values[x + 2 + 5 * (z + 2 + 5 * y)] == expected
    with tempfile.TemporaryDirectory() as cwd:
        model = (
            struct.pack("<ii", 1, 1)
            + bytes([195, 97, 21, 255]) * 256
            + struct.pack("<6f4i", -1, -1, -1, 1, 1, 1, 0, 0, 0, 15)
        )
        Path(cwd, "model.dat").write_bytes(model)
        samples = []
        for opts in [["1", "0"], ["2", "1", "0", "0", "-5", "1.1"]]:
            command = [
                *program("view"),
                "48",
                "48",
                "2",
                "0",
                "0",
                "4",
                "0",
                "0",
                "5",
                *opts,
            ]
            frame = subprocess.check_output(command, cwd=cwd, timeout=90)
            n = 48 * 48
            assert len(frame) == n * 20
            pixels = struct.unpack_from("<" + str(n * 3) + "f", frame)
            ids = struct.unpack_from("<" + str(n) + "i", frame, n * 12)
            assert all(math.isfinite(v) for v in pixels) and max(pixels) > 0
            assert set(ids) == {15, -1} and ids[n // 2 + 24] == 15 and ids[0] == -1
            picked = subprocess.check_output([*command, "--pick"], cwd=cwd, timeout=90)
            assert len(picked) == 32 * n and picked[: len(frame)] == frame
            surface = struct.unpack_from(
                "<if4B", picked, len(frame) + 12 * (n // 2 + 24)
            )
            assert surface == (-1, 0.0, 5, 255, 0, 0), surface
            samples.append(dict(center=ids[n // 2 + 24], visible=ids.count(15)))
    return dict(
        binary=folder.name,
        voxels=100,
        voxel_hash=hashlib.sha256(decoded).hexdigest(),
        renders=samples,
        pixel_map=2,
        emulation=bool(runner),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder")
    parser.add_argument("--runner", nargs="*", default=[])
    args = parser.parse_args()
    print(json.dumps(check(args.folder, args.runner)))
