"""Record approved block placement through the local AutoDoc client."""

import json
import math
import os
import shutil
import subprocess
import time
import uuid
from contextlib import nullcontext
from pathlib import Path

from . import operations, world
from .store import HOME
from .world import fcntl as locking


class Capture:
    def __init__(self, client, camera, dimension, server, interval):
        if not client or not 0.1 <= interval <= 5:
            raise ValueError(
                "Specify an AutoDoc client ID and an interval of 0.1–5 seconds"
            )
        self.client = client
        self.camera = camera
        self.dimension = dimension
        self.server = server
        self.interval = interval
        self.file = None
        self.camera_changed = False

    def control(self, op, **params):
        proc = subprocess.run(
            [
                os.environ.get("BBB_AUTODOC", "autodoc"),
                "game",
                "control",
                "--client",
                self.client,
                "--action",
                json.dumps(dict(op=op, **params)),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=32,
        )
        if proc.returncode:
            raise RuntimeError(proc.stderr.strip() or f"AutoDoc {op} failed")
        reply = json.loads(proc.stdout)
        if not reply.get("ok"):
            raise RuntimeError(reply.get("error", f"AutoDoc {op} failed"))
        return reply

    def state(self):
        state = self.control("state")
        if (
            state.get("id") != self.client
            or not state.get("world")
            or state.get("version") != "1.21.1"
            or state.get("server") != self.server
            or state.get("dimension") != self.dimension
            or state.get("screen")
        ):
            raise RuntimeError(
                "AutoDoc client is not in the expected world and dimension"
            )
        if (
            self.server is None
            and Path(state["instance"]).resolve() != world.SPOOL.parent.resolve()
        ):
            raise RuntimeError("AutoDoc client is not the BigBangBuilder Studio")
        return state

    def wait(self, condition):
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            if condition(self.state()):
                return
            time.sleep(0.15)
        raise TimeoutError("AutoDoc client did not become ready")

    def recording(self, state):
        capture = state.get("capture") or {}
        if capture.get("file") != self.file or capture.get("error"):
            raise RuntimeError("AutoDoc capture stopped or failed")
        return capture

    def before_batch(self):
        if self.file:
            time.sleep(self.interval)
            self.recording(self.state())
            return
        state = self.state()
        if state.get("capture"):
            raise RuntimeError("AutoDoc client already has an active capture")
        self.camera_changed = True
        self.control(
            "camera",
            mode="free",
            hide_hud=True,
            **{"from": self.camera, "to": self.camera},
        )
        self.wait(lambda state: state.get("ready") and state.get("loaded"))
        self.file = self.control("record.start", fps=24)["capture"]["file"]
        self.wait(lambda state: self.recording(state).get("samples", 0) > 0)
        time.sleep(0.5)
        self.recording(self.state())

    def finish(self, folder):
        capture = self.control("state").get("capture") or {}
        if capture.get("file") != self.file:
            raise RuntimeError("Cannot finalize the timelapse capture")
        report = self.control("record.stop", file=self.file)["capture"]
        if report.get("error") or not report.get("samples"):
            raise RuntimeError(report.get("error") or "Empty AutoDoc recording")
        source = Path(report["file"])
        probe = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=codec_type",
                "-of",
                "csv=p=0",
                str(source),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=15,
        )
        if probe.returncode or probe.stdout.strip() != "video":
            raise RuntimeError("AutoDoc did not produce a readable MP4 video")
        output = folder / "timelapse.mp4"
        shutil.copyfile(source, output)
        return str(output)


def record(project, revision, client, camera, anchor, preview, interval):
    revision = project.revision(revision)[0]
    names = ("x", "y", "z", "yaw", "pitch")
    if (
        len(camera) != len(names)
        or not all(math.isfinite(v) for v in camera)
        or abs(camera[4]) > 90
    ):
        raise ValueError("Camera must contain finite x, y, z, yaw and pitch")
    if preview is None:
        if anchor is None or len(anchor) != 3:
            raise ValueError("Studio requires a three-coordinate anchor")
        if not project.check(revision)["passed"]:
            raise ValueError("Fix geometry before recording")
        destination = "studio"
        server = None
        dimension = "minecraft:overworld"
    else:
        plan, info = operations.verified_plan(project, preview)
        if (
            anchor is not None
            or info["revision"] != revision
            or info["undo"]
            or not info.get("timelapse")
        ):
            raise ValueError(
                "Pass a timelapse preview of the selected revision without an anchor"
            )
        destination = info["destination"]
        cfg = operations.destination_config(destination)
        if cfg["mode"] != "fabric" or not cfg.get("capture_server"):
            raise ValueError(
                "Configure capture_server for the authorized Fabric destination"
            )
        server = cfg["capture_server"]
        dimension = plan["dimension"]

    capture = Capture(
        client, dict(zip(names, camera, strict=True)), dimension, server, interval
    )
    folder = project.path(revision) / "timelapse" / uuid.uuid4().hex
    folder.mkdir(parents=True)
    result = {"destination": destination, "revision": revision, "video": None}
    lock_path = HOME.parent / ("capture-" + world.digest(client.encode()) + ".lock")

    studio_lock = world.exclusive() if preview is None else nullcontext()
    with lock_path.open("a") as handle, studio_lock:
        locking.flock(handle, locking.LOCK_EX)
        try:
            if preview is not None:
                applied = operations.apply(
                    project, preview, before_batch=capture.before_batch
                )
                result.update(
                    montage="already_applied"
                    if applied.get("already_applied")
                    else ("complete" if plan["rows"] else "unchanged"),
                    preview=preview,
                )
            else:
                world.start()
                endpoint = world.World()
                if endpoint.cap["mode"] != "studio":
                    raise PermissionError("Expected the isolated Studio")
                plan = endpoint.plan(
                    operations.coords(project, revision, anchor), {}, batch_limit=24
                )
                if plan["conflicts"]:
                    raise RuntimeError("Studio construction overlaps existing blocks")
                if plan["rows"]:
                    endpoint.execute(
                        plan, folder / "journal.json", before_batch=capture.before_batch
                    )
                result["montage"] = "complete" if plan["rows"] else "unchanged"
            if capture.file:
                time.sleep(1)
                capture.recording(capture.state())
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
            result.setdefault("montage", "interrupted")
            result["error"] = str(exc)
        finally:
            if capture.file:
                try:
                    result["video"] = capture.finish(folder)
                except (
                    OSError,
                    RuntimeError,
                    ValueError,
                    subprocess.SubprocessError,
                ) as exc:
                    result["capture_error"] = str(exc)
            if capture.camera_changed:
                try:
                    capture.control("reset")
                except (
                    OSError,
                    RuntimeError,
                    ValueError,
                    subprocess.SubprocessError,
                ) as exc:
                    result["camera_error"] = str(exc)

    journal = (
        folder / "journal.json"
        if preview is None
        else project.dir / "history" / (preview + ".json")
    )
    result["applied_batches"] = len(
        list(journal.with_name(journal.name + ".batches").glob("*.json"))
    )
    result["journal"] = str(journal) if journal.exists() else None
    result["status"] = (
        "complete"
        if result["montage"] == "complete" and result["video"] and "error" not in result
        else "no_changes"
        if result["montage"] in ("already_applied", "unchanged")
        else "incomplete"
    )
    return result
