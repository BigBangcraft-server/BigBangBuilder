"""Assemble a portable evidence report only after every required live check passes."""

import hashlib
import html
import json
import shutil
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def read(path):
    return json.loads(path.read_text())


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def build(root, out):
    out.mkdir(exist_ok=True, parents=True)
    rows = []
    cards = []
    summary = {}
    for key in ["live", "mcp", "policy"]:
        summary[key] = read(root / "accept" / (key + ".json"))
    require(
        summary["mcp"]["stale_rejected"] and summary["mcp"]["queue_private"],
        "Incomplete MCP tests",
    )
    require(
        summary["policy"]["pending_blocked"]
        and summary["policy"]["reopened_blocked"]
        and summary["policy"]["undo"] == summary["policy"]["auto"]["count"],
        "Approval or recovery",
    )
    for version, title, code in [("1.21.1", "Fabric", "21"), ("26.3", "Paper", "26")]:
        folder = root / ("lab" + code)
        bench = (
            (folder / "run" if code == "21" else folder)
            / "benchmark-v2"
            / "result.json"
        )
        metrics = read(bench)
        recovery = read(folder / "recovery" / "result.json")
        require(
            recovery["reverted"] == 1188 and len(recovery["protected"]) == 1,
            "Preservation",
        )
        require(metrics["peak_sample_mspt"] < metrics["ceiling"], "Tick pressure")
        require(
            summary["live"]["studio" if code == "21" else "paper-lab"]["walk"][
                "passed"
            ],
            "Live stdio",
        )
        summary[title] = dict(benchmark=metrics, recovery=recovery)
        shutil.copy(
            folder / "corridor" / "corridor.png", out / (title + "-corredor.png")
        )
        for name, label, trial, rev, count in [
            ("CentroP03", "Centro Pokémon", "centro", 5, 6),
            ("Prefeitura", "Prefeitura", "Prefeitura", 2, 3),
            ("Bairro", "Bairro", "Bairro", 2, 6),
        ]:
            src = root / "accept" / name / "revisions" / str(rev)
            lab = src / "labs" / (trial + code)
            report = read(lab / "report.json")
            require(
                report["revision"] == rev
                and report["version"] == version
                and report["passed"]
                and report["differences"] == 0
                and report["recheck"] > report["finished"],
                str(lab),
            )
            routes = report["routes"]
            require(
                len(routes) == count and all(r["passed"] for r in routes.values()),
                "Missing routes",
            )
            independent = read(lab / "independent-result.json")
            require(
                independent["differences"] == 0
                and independent["blocks"] == report["blocks"],
                "Invalid reimport",
            )
            variant = src / "variants" / report["variant"]
            manifest = read(variant / "manifest.json")
            require(
                manifest["sha256"] == digest(variant / "build.schem")
                and not manifest["pending"],
                "Invalid variant",
            )
            folder_name = title + "-" + name
            dest = out / folder_name
            dest.mkdir(exist_ok=True)
            report["capture"] = "overview.png"
            manifest["file"] = "build.schem"
            write(dest / "report.json", report)
            write(dest / "manifest.json", manifest)
            for path in [
                variant / "changes.json",
                variant / "build.schem",
                lab / "overview.png",
                lab / "facade.png",
                lab / "independent-result.json",
            ]:
                shutil.copy(path, dest / path.name)
            links = []
            for k in routes:
                require(read(lab / (k + ".json"))["passed"], "Route trace missing")
                for ext in (".json", ".png"):
                    shutil.copy(lab / (k + ext), dest / (k + ext))
                links.append(f'<a href="{folder_name}/{k}.png">{html.escape(k)}</a>')
            image = "facade" if name != "Bairro" else "overview"
            rows.append(
                dict(
                    platform=title,
                    version=version,
                    project=name,
                    revision=rev,
                    blocks=report["blocks"],
                    routes=count,
                    afterRestart=report["differences"],
                    independent=independent["differences"],
                    sha256=manifest["sha256"],
                )
            )
            cards.append(
                f"""<article><a href="{folder_name}/{image}.png"><img src="{folder_name}/{image}.png" alt="{label} no {title}"></a>
            <div><small>{title} {version} · REVISÃO {rev}</small><h2>{label}</h2>
            <p>{report["blocks"]:,} blocos · {count}/{count} percursos</p><p class="ok">Sem divergências após reiniciar e reimportar</p>
            <details><summary>Ver percursos e arquivos</summary><nav>{" ".join(links)}</nav>
            <nav><a href="{folder_name}/report.json">Medições</a><a href="{folder_name}/changes.json">Paleta</a><a href="{folder_name}/build.schem" download>Schematic</a></nav></details></div></article>""".replace(
                    f"{report['blocks']:,}", f"{report['blocks']:,}".replace(",", ".")
                )
            )
    write(out / "matrix.json", rows)
    write(out / "checks.json", summary)
    html_page = (
        """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>BigBangBuilder · Ensaios locais</title>
    <style>
    *{box-sizing:border-box}body{margin:0 auto;padding:4vw;max-width:1380px;background:#121c21;color:#fbf6e9;font:16px/1.5 system-ui}
    small{color:#f1c580;letter-spacing:.1em;font-weight:700}h1{font-size:clamp(2rem,5vw,4.4rem);margin:.3em 0;line-height:1.06}
    main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:1rem;margin:2rem 0}
    article{background:#203038;border:1px solid #38505a;border-radius:14px;overflow:hidden}img{width:100%;aspect-ratio:1.6;object-fit:cover;display:block}
    div{padding:1.2em}h2{margin:4px 0}p{max-width:78ch;margin:.4em 0 1em;color:#d4dede}a,.ok{color:#9ee5cb}summary{cursor:pointer}nav{display:flex;flex-wrap:wrap;gap:1em;margin-top:1em}
    </style><header><small>BIGBANGBUILDER 0.2.0 · LABORATÓRIO LOCAL</small><h1>Três obras em dois mundos</h1>
    <p>As seis variantes passaram em 30 percursos dentro do Minecraft. Cada arquivo foi conferido após reiniciar e em uma segunda importação com MCSchematic.</p><nav><a href="matrix.json">Matriz e hashes</a><a href="checks.json">Testes e desempenho</a></nav></header><main>"""
        + "".join(cards)
        + """</main>
    <h2>Leitura das imagens</h2><p>O Centro mantém os telhados vermelhos, a vegetação e a cruz da referência. A torre e os ornamentos são mais simples. O interior é uma interpretação. A prefeitura foi projetada por texto. O bairro testa seis entradas e três materiais de cobertura. A repetição de fachadas e o espaço entre lotes ainda permitem refinamento artístico.</p>
    <p>As plataformas suspensas separam os testes. O cronômetro mede a aplicação local, sem carga de jogadores. A aprovação estética de uma pessoa continua sujeita à política do projeto.</p></html>"""
    )
    (out / "index.html").write_text(html_page)
    with ZipFile(out.with_name(out.name + ".zip"), "w", ZIP_DEFLATED) as z:
        for f in sorted(out.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(out))
    print(
        "Verified",
        len(rows),
        "cases,",
        sum(row["routes"] for row in rows),
        "walks,",
        sum(row["blocks"] for row in rows),
        "blocks",
    )


if __name__ == "__main__":
    build(Path("local"), Path("dist/BigBangBuilder-0.2.0-evidencias"))
