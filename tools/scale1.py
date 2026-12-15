"""Local cold and warm benchmarks. Do not reuse a real project home."""

from pathlib import Path
import tempfile, sys, subprocess, os, ast, statistics, json, platform


def main():
    rows = []
    for i in range(3):
        with tempfile.TemporaryDirectory() as home:
            for side in [64, 128, 256, 512]:
                for mode in ["cold", "warm"]:
                    out = subprocess.check_output(
                        [sys.executable, "tools/city1.py", str(side)],
                        env=dict(os.environ, BBB_HOME=home),
                        text=True,
                    )
                    time_line, memory = out.splitlines()
                    result = ast.literal_eval(time_line)
                    result.pop("package")
                    rows.append(
                        dict(
                            side=side,
                            mode=mode,
                            sample=i + 1,
                            python_kib=int(memory.split()[-1]),
                            **result,
                        )
                    )
                    print(side, mode, i + 1, result["seconds"], flush=True)
    summary = []
    for s in [64, 128, 256, 512]:
        for m in ["cold", "warm"]:
            items = [v for v in rows if v["side"] == s and v["mode"] == m]
            values = [v["seconds"] for v in items]
            summary.append(
                dict(
                    side=s,
                    mode=m,
                    median=statistics.median(values),
                    worst=max(values),
                    python_kib=max(v["python_kib"] for v in items),
                )
            )
    Path(sys.argv[1]).write_text(
        json.dumps(
            dict(
                system=platform.system(),
                arch=platform.machine(),
                python=platform.python_version(),
                seed=42,
                height=48,
                regions=64,
                summary=summary,
                samples=rows,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
