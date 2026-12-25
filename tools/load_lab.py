"""Profile a complete extra district copy. Measure tick time and client-side response budgets."""

import json
import resource
import sys
import threading
import time
from pathlib import Path

from bbb import operations, palette, spatial, store, studio, world


def main(spool, trial):
    lab = studio.Lab(spool)
    root = Path(spool).parent / ("benchmark-" + store.valid(trial))
    root.mkdir(exist_ok=False)
    p = store.Project("Bairro")
    r = p.revision()[0]
    start = time.perf_counter()
    info = palette.resolve(p, r, lab.w, lab.w.id)
    data = palette.read(p, info["variant"], lab.w)[0]
    compilation = time.perf_counter() - start
    cursor = None
    calls = []
    while True:
        t = time.perf_counter()
        page = spatial.section(p, r, [-25, -2, -19], [25, 14, 19], "y", cursor, limit=8)
        calls.append(
            dict(bytes=len(store.pack(page).encode()), seconds=time.perf_counter() - t)
        )
        cursor = page["next"]
        if not cursor:
            break
    base = lab.w.cap["mspt"]
    ceiling = max(50, base * 2)
    samples = []
    stop = threading.Event()

    def monitor():
        while not stop.wait(0.25):
            samples.append(world.World(spool, dimension="minecraft:overworld").cap["mspt"])

    thread = threading.Thread(target=monitor)
    thread.start()
    journal = root / "journal.json"
    try:
        start = time.perf_counter()
        plan = lab.w.plan(operations.shift(data, [44, 37, -57]), {})
        lab.w.execute(plan, journal)
        elapsed = time.perf_counter() - start
        lab.w.execute(lab.w.reverse(journal), root / "undo.json")
    finally:
        stop.set()
        thread.join()
    result = dict(
        mspt_baseline=base,
        peak_sample_mspt=max(samples),
        ceiling=ceiling,
        samples=len(samples),
        batch_size=plan["batchSize"],
        blocks=len(data),
        seconds=elapsed,
        variant_seconds=compilation,
        python_peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        queries=calls,
    )
    (root / "result.json").write_text(json.dumps(result))
    print(result)
    assert max(samples) < ceiling and max(c["bytes"] for c in calls) < 32768


if __name__ == "__main__":
    main(*sys.argv[1:])
