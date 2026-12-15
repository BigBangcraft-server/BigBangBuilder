"""Build or run the private inspection client using a local Minecraft installation."""

import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTALL = Path(
    os.getenv("BBB_INSTALL", Path.home() / "Documents/curseforge/minecraft/Install")
)
JDK = Path(os.getenv("BBB_JAVA25", "/usr/lib/jvm/java-25-openjdk-amd64")) / "bin"
VERSION = INSTALL / "versions/26.3"
manifest = json.loads((VERSION / "26.3.json").read_text())


def linux(lib):
    return not lib.get("rules") or any(
        r.get("os", {}).get("name") == "linux" and r["action"] == "allow"
        for r in lib["rules"]
    )


libs = [
    INSTALL / "libraries" / i["downloads"]["artifact"]["path"]
    for i in manifest["libraries"]
    if linux(i)
]
cp = os.pathsep.join(map(str, [VERSION / "26.3.jar", *libs]))
client = ROOT / "studio/build/inspector.jar"
if sys.argv[1] == "build":
    classes = client.parent / "classes"
    classes.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            JDK / "javac",
            "-proc:none",
            "--release",
            "25",
            "-cp",
            cp,
            "-d",
            classes,
            ROOT / "protocol/src/craft/bbb/Mailbox.java",
            ROOT / "studio/src/craft/bbb/Inspector.java",
        ],
        check=True,
    )
    subprocess.run([JDK / "jar", "cf", client, "-C", classes, "."], check=True)
elif sys.argv[1] == "run":
    lab = Path(sys.argv[2]).resolve()
    work = lab / "client"
    work.mkdir(parents=True, exist_ok=True)
    port = int(sys.argv[3])
    if not 1024 <= port <= 65535:
        raise ValueError("Invalid port")
    os.chdir(work)
    (work / "options.txt").write_text(
        "version:5023\ntutorialStep:none\nrenderDistance:5\nsimulationDistance:5\nmaxFps:35\nshowSubtitles:false\nonboardAccessibility:false\njoinedFirstServer:true\nskipMultiplayerWarning:true\ngraphicsMode:0\n"
    )
    os.environ.update(
        LIBGL_ALWAYS_SOFTWARE="1", ALSOFT_DRIVERS="null", LP_NUM_THREADS="3"
    )
    os.execvp(
        "xvfb-run",
        [
            "xvfb-run",
            "-a",
            "-s",
            "-screen 0 960x600x24",
            str(JDK / "java"),
            "-XX:ActiveProcessorCount=3",
            "-Xmx1500m",
            "--enable-native-access=ALL-UNNAMED",
            "-Dbbb.dir=" + str(lab / "spool"),
            "-Dbbb.endpoint=127.0.0.1:" + str(port),
            "-cp",
            str(client) + os.pathsep + cp,
            "craft.bbb.Inspector",
            "--version",
            "26.3",
            "--username",
            "Builder",
            "--gameDir",
            str(work),
            "--assetsDir",
            str(INSTALL / "assets"),
            "--assetIndex",
            manifest["assetIndex"]["id"],
            "--uuid",
            str(uuid.uuid3(uuid.NAMESPACE_DNS, "bbb.local")),
            "--accessToken",
            "0",
            "--width",
            "960",
            "--height",
            "600",
            "--quickPlayMultiplayer",
            "127.0.0.1:" + str(port),
        ],
    )
else:
    raise SystemExit("Use build or run LAB PORT")
