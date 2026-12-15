"""Compare one offline review with the exact works and preregistered estimates."""

import argparse
import json
import zipfile
from fractions import Fraction
from hashlib import sha256
from pathlib import Path


def check(ok, message="Ficha incompatível ou incompleta"):
    if not ok:
        raise ValueError(message)


def parse(buf):
    def unique(entries):
        obj = dict(entries)
        check(len(obj) == len(entries), "Chave duplicada")
        return obj

    def fail(_):
        raise ValueError("Número não finito")

    check(len(buf) <= 250_000, "Arquivo de dados grande demais")
    return json.loads(buf, object_pairs_hook=unique, parse_constant=fail)


def digest(buf):
    return sha256(buf).hexdigest()


def verify_city(directory, atlas, verify):
    """Tie each Fabric source and Paper translation to the post-restart audit."""
    regions = {tuple(r["tile"]): r for r in atlas}
    grid = {(x, z) for x in range(8) for z in range(8)}
    check(len(atlas) == 64 and regions.keys() == grid)
    audit = parse((directory / "rotas.json").read_bytes())
    for server in ("fabric", "paper"):
        filename = f"rotas-{server}.zip"
        verify(filename, audit[server]["sha256"])
        audited = {r["tile"]: r["schematic"] for r in audit[server]["tiles"]}
        check(len(audited) == len(audit[server]["tiles"]) == 64)
        with zipfile.ZipFile(directory / filename) as archive:
            check(len(set(archive.namelist())) == len(archive.namelist()))
            check(archive.getinfo("manifest.json").file_size <= 2**20)
            tiles = parse(archive.read("manifest.json"))["tiles"]
            check(len(tiles) == 64 and {tuple(t["tile"]) for t in tiles} == grid)
            for tile in tiles:
                x, z = tile["tile"]
                name = f"{x}_{z}"
                path = f"{name}/build.schem"
                check(archive.getinfo(path).file_size <= 2**24)
                expected = regions[x, z]
                source = tile["hash"] if server == "fabric" else tile["source_hash"]
                check(source == expected["hash"], f"Atlas divergente em {name}")
                check(tile["blocks"] == expected["blocks"])
                check(tile["rooms"] == len(expected["rooms"]))
                check(
                    digest(archive.read(path)) == tile["hash"] == audited[name],
                    f"Setor divergente em {server} {name}",
                )


def open_study(directory, private, r3=False):
    suffix = "-r3" if r3 else ""
    p = parse((directory / f"protocolo{suffix}.json").read_bytes())
    check(p["kind"] == "visual_study_v1")
    form = digest(json.dumps(p["rubric"], ensure_ascii=False).encode())
    check(p["form"] == form, "A rubrica mudou")
    check(digest(private) == p["sha256"], "Estimativas alteradas")
    estimates = parse(private)
    check(estimates["kind"] == "visual_estimates" and estimates["form"] == form)
    cases = p["rubric"]["cases"]
    check(len(cases) == len(estimates["works"]) == 6)
    check(set(estimates["works"]) == {c["key"] for c in cases})
    check(p["pairs"] == len(estimates["pairs"]) == 4)

    def verify(name, expected):
        path = directory / name
        check(Path(name).name == name and path.is_file() and not path.is_symlink())
        check(digest(path.read_bytes()) == expected, f"Arquivo alterado: {name}")

    verify("avaliacao.html", p["survey_sha256"])
    atlas_name = f"atlas{suffix}.json"
    verify(atlas_name, p["atlas_sha256"])
    atlas = parse((directory / atlas_name).read_bytes())
    if r3:
        check(p["revision"] == 3 and estimates["evidence"] == p["evidence"])
        for name in ("rotas.json", "atlas-r3.html", "ficha-r3.html", atlas_name):
            verify(name, p["evidence"][name])
        check(
            [c["artifact"] for c in cases if c["key"] == "Valdoria"]
            == ["rotas-fabric.zip"]
        )
        verify_city(directory, atlas, verify)
    check(len(atlas) == 64 and len({tuple(r["tile"]) for r in atlas}) == 64)
    for sector in atlas:
        for view in ("exterior", "cut"):
            details = sector["views"][view]
            verify(details["file"], details["sha256"])
    for c in cases:
        verify(c["artifact"], c["hash"])
        for view in c["views"]:
            verify(view["file"], view["sha"])
    return p, estimates


def valid_score(v):
    return type(v) in (int, float) and 0 <= v <= 10 and int(v * 10) == v * 10


def weighted(scores, weights):
    # Integer tenths prevent a boundary grade from failing due to floating point.
    return Fraction(
        sum(round(scores[k] * 10) * w for k, w in weights.items()),
        10 * sum(weights.values()),
    )


def compare(p, estimates, packet):
    check(packet["kind"] == "human_review_draft" and packet["form"] == p["form"])
    name = packet["reviewer"]
    check(isinstance(name, str) and 0 < len(name.strip()) and len(name) <= 60)
    rubric = p["rubric"]
    rows = packet["works"]
    check(isinstance(rows, list) and len(rows) == len(rubric["cases"]))
    results, pending, errors = [], [], []
    for c, row in zip(rubric["cases"], rows):
        key = c["key"]
        check(
            row["id"] == key
            and all(row[k] == c[k] for k in ("hash", "artifact", "views")),
            f"Arquivo ou vistas de outra revisão em {key}",
        )
        weights = {
            k: w
            for k, w in rubric["weights"].items()
            if key == "Centro" or k != "reference"
        }
        seen, scores, reason = row["seen"], row["scores"], row["reason"]
        check(
            isinstance(seen, list)
            and all(type(i) is int and 0 <= i < len(c["views"]) for i in seen)
        )
        check(len(set(seen)) == len(seen))
        check(isinstance(scores, dict) and scores.keys() <= weights.keys())
        check(all(map(valid_score, scores.values())), "Nota inválida")
        check(isinstance(reason, str) and len(reason) <= 1200)
        if (
            not reason.strip()
            or len(seen) != len(c["views"])
            or scores.keys() != weights.keys()
        ):
            pending.append(key)
            continue
        prediction = estimates["works"][key]
        human = weighted(scores, weights)
        ai = weighted(prediction["scores"], weights)
        errors.append(abs(human - ai))
        results.append(
            {
                "id": key,
                "hash": c["hash"],
                "human": round(float(human), 3),
                "estimate": round(float(ai), 3),
                "mae": round(float(errors[-1]), 3),
                "n": 1,
                "meets_target": human >= 9,
                "overestimated_pass": ai >= 9 > human,
                "underestimated_pass": human >= 9 > ai,
                "reason": reason.strip(),
                "rationale": prediction["reason"],
                "scores": scores,
                "estimated_scores": prediction["scores"],
            }
        )
    return {
        "form": p["form"],
        "n": len(results),
        "pending": pending,
        "works": results,
        "all_meet_target": None if pending else all(r["meets_target"] for r in results),
        "mae": round(float(sum(errors) / len(errors)), 3) if errors else None,
    }


def paired(estimates, rows):
    pairs = estimates["pairs"]
    check(isinstance(rows, list) and len(rows) == len(pairs) and pairs)
    check({r["id"] for r in rows} == set(pairs), "Par repetido ou desconhecido")
    results = []
    for r in rows:
        pred = pairs[r["id"]]
        check(
            isinstance(r["reason"], str)
            and 0 < len(r["reason"].strip())
            and len(r["reason"]) <= 1000
        )
        check(all(valid_score(r[k]) for k in "AB"))

        def preference(d):
            return (d["A"] > d["B"]) - (d["A"] < d["B"])

        results.append(
            {
                "id": r["id"],
                "style": pred["style"],
                "n": 2,
                "human": r,
                "estimate": pred,
                "mae": round(sum(abs(pred[k] - r[k]) for k in "AB") / 2, 3),
                "agreement": preference(pred) == preference(r),
            }
        )
    return {
        "pairs": len(results),
        "works": results,
        "agreement": sum(r["agreement"] for r in results) / len(results),
        "mae": round(sum(r["mae"] for r in results) / len(results), 3),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("estimates", type=Path)
    cli.add_argument("answers", type=Path, nargs="?")
    cli.add_argument("--gallery", type=Path, default=Path(__file__).resolve().parent)
    cli.add_argument("--r3", action="store_true", help="Usar a ficha com Valdória r3")
    args = cli.parse_args()
    try:
        protocol, estimates = open_study(
            args.gallery, args.estimates.read_bytes(), args.r3
        )
        if args.answers is None:
            report = {"verified": True, "form": protocol["form"], "responses_read": 0}
        else:
            raw = args.answers.read_bytes()
            answers = parse(raw)
            report = (
                paired(estimates, answers)
                if isinstance(answers, list)
                else compare(protocol, estimates, answers)
            )
            report["answers_sha256"] = digest(raw)
            report["commitment"] = protocol["sha256"]
        print(json.dumps(report, ensure_ascii=False, indent=2))
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        OverflowError,
        RecursionError,
        zipfile.BadZipFile,
    ) as exc:
        cli.error(str(exc))
