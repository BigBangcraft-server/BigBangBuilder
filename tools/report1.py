"""Assemble private offline evidence from the local 1.0 acceptance runs only."""

from pathlib import Path
import json, shutil, hashlib, zipfile
from bbb import store, architect, inspection
from tools.atlas_page import publish
from tools.tower_report import deliver

root = Path("local/v1")
out = Path("dist/BigBangBuilder-1.0.0-evidencias")
out.mkdir(exist_ok=True)
centre = store.Project("CentroV1")
city = store.Project("Valdoria512").path(1) / "districts"
proof = root / "urban/proof"
district = store.Project("Tile_204124b192442527471705").path(1) / "labs/PaperDistrict"


def read(f):
    return json.loads(f.read_bytes())


def write(name, obj):
    (out / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2))


def copy(f, name):
    shutil.copyfile(f, out / name)
    return name


def picture(f, name, label):
    copy(f, name + ".png")
    loading = "eager" if name == "proposta-2" else "lazy"
    return f'<figure><a href="{name}.png"><img src="{name}.png" alt="{label}" loading="{loading}"></a><figcaption>{label}</figcaption></figure>'


def grid(*pictures):
    return '<div class="grid">' + "".join(pictures) + "</div>"


def link(file, name):
    return f'<a class="pill" href="{file}">{name} ↗</a>'


def check(path):
    result = read(path / "report.json")
    assert (
        result["passed"]
        and result["recheck"]
        and result["differences"] == 0
        and all(row["passed"] for row in result["routes"].values())
    )
    result.pop("capture")
    return result


trial = {t: check(centre.path(5) / "labs" / t) for t in ["fabric", "paper"]}
for t, name in [("fabric", "Centro-Fabric-1.21.1"), ("paper", "Centro-Paper-26.3")]:
    variant = centre.path(5) / "variants" / trial[t]["variant"]
    assert (
        store.hash_file(variant / "build.schem")
        == read(variant / "manifest.json")["sha256"]
    )
    copy(variant / "build.schem", name + ".schem")
copy(centre.file(5), "Centro-WorldEdit.schem")
copy(centre.path(5) / "regions/16-16/package.zip", "Centro-26-regioes.zip")
copy(city / "city.zip", "Valdoria-512.zip")
copy(city / "manifest.json", "cidade.json")
copy(root / "scale-final.json", "desempenho.json")
write(
    "reproducao.json",
    dict(
        migration=read(root / "migration.json"),
        window=read(root / "rebase.json"),
        masks=read(root / "reassembled.json"),
        resumed=read(root / "resumed.json"),
        contract=json.loads((root / "profiles-final.log").read_text().splitlines()[-1]),
        test=next(
            line
            for line in (root / "test-delivery.log").read_text().splitlines()
            if " passed in " in line
        ),
        incremental=read(root / "geometry-test.json"),
    ),
)

copy(root / "independent-final.log", "leitura.txt")
copy(root / "regression-final.log", "regressao.txt")
copy(root / "group-review.json", "avaliacao-conjunto.json")
for example in ["centro", "studies"]:
    copy(Path("examples") / (example + ".py"), example + ".py")
copy(root / "survey.html", "avaliacao.html")
portable = root / "portable"
receipts = [
    read(portable / ("native-" + name + ".json")) for name in ("linux", "qemu", "wine")
]
assert all(
    (x["voxels"], x["renders"], x["voxel_hash"])
    == (100, receipts[0]["renders"], receipts[0]["voxel_hash"])
    for x in receipts
)
binaries = read(portable / "portable-zips.json")
for label, item in binaries.items():
    f = out.parent / item["archive"]
    with zipfile.ZipFile(f) as z:
        for name, digest in item["hashes"].items():
            assert (
                hashlib.sha256(z.read("BigBangBuilder-1.0.0-rc1/" + name)).hexdigest()
                == digest
            )
        item["zip_sha256"] = store.hash_file(f)
lifecycle = {}
for label, host, environment in [
    ("linux-x64", "Linux", "native"),
    ("x86_64-windows-gnu", "Windows", "Wine 11 on Linux"),
]:
    receipt = read(portable / (label + "-lifecycle.json"))
    assert receipt["package_sha256"] == binaries[label]["zip_sha256"]
    assert receipt["host"] == host and not receipt["fixture"] and receipt["profiles"] == 3
    assert all(receipt[k] for k in (
        "update", "invalid_hash_rejected", "rollback", "deactivated", "projects_preserved"
    ))
    mcp = receipt["mcp"]
    assert mcp["assets"] == "minecraft" and set(mcp["render_sha256"]) == {"1", "2"}
    assert mcp["blocks"] == 16 and mcp["queue_private"] and mcp["stale_rejected"]
    if host == "Windows":
        assert mcp["sdk_refusal_checked"] and not mcp["bridge_available"]
    lifecycle[label] = dict(environment=environment, **receipt)
write(
    "plataformas.json",
    dict(
        native=receipts,
        lifecycle=lifecycle,
        macos="Mach-O only. Not executed.",
        packages=binaries,
        host="Linux x86-64",
        install_fixture=read(portable / "install-contract.json"),
        headless=json.loads(
            (portable / "headless-final.log").read_text().splitlines()[-1]
        ),
        sdk_docker=(portable / "docker-test.log").read_text().splitlines()[-1],
    ),
)
paper_proof = root / "paper-urban/proof"
paper_audit = read(portable / "urban-readback.json")
assert paper_audit["regions"] == 64 and paper_audit["blocks"] == 1090607
assert paper_audit["target"]["data_version"] == 5023
paper_zip = city / "city-paper-urban.zip"
assert store.hash_file(paper_zip) == paper_audit["sha256"]
copy(paper_zip, "Valdoria-Paper-26.3.zip")
write("leitura-paper.json", paper_audit)
with zipfile.ZipFile(paper_zip) as z:
    paper_manifest = json.loads(z.read("manifest.json"))
    write("cidade-paper.json", paper_manifest)


def audit_paper(folder, mode):
    entries = {f.stem: read(f) for f in folder.glob("*.verified")}
    assert len(entries) == 64 and not list(folder.glob("*.issue"))
    for item in paper_manifest["tiles"]:
        i, j = item["tile"]
        row = entries[f"{i}_{j}"]
        assert row["platform"] == "paper" and row["version"] == "26.3"
        assert row["hash"] == item["source_hash"] and row["target_hash"] == item["hash"]
        assert row["variant"] == item["variant"] and row["blocks"] == item["blocks"]
        assert row["mode"] == mode and row["differences"] == 0
    steps = [read(f) for f in folder.glob("walk-*.json")]
    assert len(steps) == 2 and all(x["passed"] for x in steps)
    return dict(regions=entries, walks=steps)


paper_initial = audit_paper(root / "paper-urban/initial", "apply")
paper_restart = audit_paper(paper_proof, "verify")
regions = {f.stem: read(f) for f in proof.glob("*.verified")}
manifest = read(city / "manifest.json")
with zipfile.ZipFile(city / "city.zip") as original:
    (out / "district.py").write_bytes(original.read("district.py"))
copy(Path("examples/district.py"), "district-ajustado.py")
towers = deliver(out)
final_root = root / "revised2-projects/RevisedCity/revisions/1/districts"
publish(root / "atlas", out, read(final_root / "manifest.json"), root / "revised-atlas")
adjusted = read(root / "revised-receipt.json")
updated = root / "revised2-projects/RevisedCity/revisions/1/districts/city.zip"
assert store.hash_file(updated) == adjusted["sha256"]
assert adjusted["free"] == adjusted["reachable"] == 25272
assert adjusted["rooms"] == 172 and len(adjusted["changes"]) == 2
with zipfile.ZipFile(updated) as z:
    assert z.read("district.py") == Path("examples/district.py").read_bytes()
copy(updated, "Valdoria-ajustada.zip")
write("ajustes.json", dict(adjusted, game_tested=True, trial="torres.json"))
assert len(regions) == len(manifest["tiles"]) == 64
for item in manifest["tiles"]:
    i, j = item["tile"]
    entry = regions[f"{i}_{j}"]
    assert (entry["mode"], entry["hash"], entry["differences"], entry["blocks"]) == (
        "verify",
        item["hash"],
        0,
        item["blocks"],
    )
assert not list(proof.glob("*.issue"))
walks = [read(f) for f in proof.glob("walk-*.json")]
assert len(walks) == 2 and all(w["passed"] for w in walks)
slope = read(proof / "slope.json")
assert slope["preserved"] and slope["differences"] == 0
assert all(
    read(proof / f)["differences"] == 0 for f in ["we5.json", "we5-restart.json"]
)
write(
    "ensaios.json",
    dict(
        center=trial,
        coverage=inspection.coverage(centre, 5),
        human=[architect.assessment(centre, r)["human"] for r in [3, 4]],
        worldedit=[
            read(proof / f) for f in ["we.json", "we5.json", "we5-restart.json"]
        ],
        slope=slope,
        city=regions,
        paper_initial=paper_initial,
        paper_restart=paper_restart,
        walks=walks,
        paper_district=check(district),
        recovery=[read(root / t / "recovery/result.json") for t in ["fabric", "paper"]],
    ),
)
doc = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BigBangBuilder • Caderno de obras</title>
<style>
*{box-sizing:border-box}body{background:#f4f0e8;color:#142e2c;font:17px/1.55 system-ui,sans-serif;margin:auto;max-width:1250px;padding:0 4vw 70px}
header,nav{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}header{padding:24px 0;border-bottom:1px solid #abc1b9}
main{display:grid;grid-template-columns:1fr 1.15fr;align-items:center;gap:4%;margin:36px 0}b,small{letter-spacing:.11em;font-size:12px;text-transform:uppercase;color:#a24228}
h1,h2{font:normal clamp(40px,5vw,78px)/1.03 Georgia,serif;letter-spacing:-.04em;margin:14px 0 20px}
h2{font-size:clamp(32px,4vw,48px)}h3{margin:24px 0 6px}p{max-width:78ch}a{color:inherit;text-decoration-thickness:1px;text-underline-offset:4px}a:hover{color:#ad4026}
section{border-top:1px solid #abc1b9;padding:32px 0;margin:16px 0}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px;margin:24px 0}
img{width:100%;display:block;border-radius:8px}figure{margin:0}figcaption{padding:9px 0 0;color:#3d5a54;font-size:14px}nav{justify-content:start;font-size:14px}
.pill{display:inline-block;padding:9px 16px;border:1px solid #7d9b90;border-radius:26px;text-decoration:none;font-weight:600;font-size:14px;margin:4px 6px 4px 0}
.stats{display:flex;flex-wrap:wrap;justify-content:space-between;gap:24px;padding:26px;background:#183833;color:#f8f2df;border-radius:8px}
.stats span{display:block;font:32px Georgia,serif;color:#f7c785}summary{cursor:pointer}details{padding:14px 0}
@media(max-width:720px){main,.grid{display:block}figure{margin:22px 0}body{padding:0 5vw 40px}header{padding:16px 0}main{margin:25px 0}nav{gap:15px}}
</style>
<header><strong>BigBangBuilder &nbsp; / &nbsp; 1.0 RC1</strong><nav><a href="#centro">Centro</a><a href="#encosta">Terreno</a><a href="#cidade">Valdória</a><a href="#estudos">Estudos</a><a href="#dados">Dados</a></nav></header>
<main><div><b>Laboratório local · 15 dez 2026</b><h1>Caderno<br>de obras</h1><p>Da recepção de um Centro Pokémon a uma cidade de 512 × 512 blocos. Confira os acessos, os arquivos editáveis e o resultado dentro do jogo.</p><a href="#centro">Explorar a construção ↓</a></div>"""
doc += (
    picture(
        centre.path(4) / "labs/paper/angle.png",
        "proposta-2",
        "Centro Pokémon 2.0 · segunda proposta no Paper",
    )
    + "</main>"
)
doc += '<div class="stats"><div><span>9.791</span>blocos no Centro</div><div><span>12 / 12</span>percursos do Centro</div><div><span>64 / 64</span>regiões relidas em cada servidor</div><div><span>1.090.541</span>blocos na versão revisada</div></div>'
doc += '<section id="centro"><small>01 / Centro Pokémon 2.0</small><h2>Do pórtico à recepção</h2><p>A primeira proposta recebeu 8/10 e a segunda, 10/10. A revisão técnica seguinte trocou os dois apoios das lanternas para que o WorldEdit preservasse a iluminação. As notas pertencem às propostas avaliadas.</p>'
doc += grid(
    picture(
        centre.path(3) / "labs/paper/angle.png",
        "proposta-1",
        "Primeira proposta · 8/10",
    ),
    picture(out / "proposta-2.png", "segunda", "Segunda proposta · 10/10"),
)
doc += grid(
    picture(centre.path(5) / "labs/paper/angle.png", "final", "Paper 26.3 · revisão 5"),
    picture(
        centre.path(5) / "labs/fabric/inside.png",
        "recepcao",
        "Fabric 1.21.1 · revisão 5",
    ),
    picture(
        centre.path(5) / "47c7853495956a.png",
        "planta",
        "Corte do motor · espera, recepção e enfermaria",
    ),
    picture(
        centre.path(5) / "8d40a30ecf6c60.png",
        "fundos",
        "Vista do motor · encontro das coberturas",
    ),
)
doc += (
    "<details><summary>Referência original e versão 0.2</summary>"
    + picture(
        Path("entrega/CentroP03/Comparacao.png"),
        "historico",
        "Comparação histórica, anterior à revisão atual",
    )
    + "</details>"
)
doc += "<p>Use a variante do seu destino. Teste a colagem em uma área livre. O WorldEdit não aplica as proteções nem as máscaras do BigBangBuilder.</p>"
for f, t in [
    ("Centro-WorldEdit.schem", "WorldEdit 7.3.8"),
    ("Centro-Fabric-1.21.1.schem", "Fabric 1.21.1"),
    ("Centro-Paper-26.3.schem", "Paper 26.3"),
    ("Centro-26-regioes.zip", "26 regiões"),
    ("centro.py", "Gerador"),
]:
    doc += link(f, t)
doc += '</section><section id="encosta"><small>02 / Implantação</small><h2>Uma encosta de teste</h2><p>O motor leu 2.254 colunas em uma encosta preparada no Fabric, liberou 85 posições para ar e preservou os 12 marcadores da área reservada. A releitura não encontrou diferenças.</p>'
doc += grid(
    picture(
        proof / "slope-before.png", "terreno", "Terreno de ensaio antes da intervenção"
    ),
    picture(
        proof / "slope-after.png", "implantacao", "Mesmo ângulo depois da implantação"
    ),
)
doc += '</section><section id="cidade"><small>03 / Valdória</small><h2>Uma cidade em 64 partes</h2><p>O atlas mostra as 64 regiões da versão revisada, com vistas externas e cortes de 172 ambientes. A verificação geométrica cobriu 309 rotas e 112 conexões. Em cada servidor, o personagem percorreu dez caminhos nos salões corrigidos e a releitura após reinício confirmou 1.090.541 blocos e as 66 aberturas para ar.</p>'
doc += (
    link("atlas.html", "Explorar a cidade")
    + link("Valdoria-ajustada.zip", "Fabric 1.21.1")
    + link("Valdoria-ajustada-Paper-26.3.zip", "Paper 26.3")
)
doc += grid(
    picture(
        out / "fabric-3_3-shelf.png",
        "sala-fabric",
        "Fabric · passagem entre as estantes",
    ),
    picture(
        out / "paper-3_3-shelf.png", "sala-paper", "Paper · passagem entre as estantes"
    ),
)
doc += "<h3>Implantação original</h3><p>As capturas aéreas e os pacotes abaixo são da primeira implantação de 1.090.607 blocos. Nos dois servidores, duas travessias de rua passaram antes e depois do reinício. O bairro central também passou por quatro percursos em um ensaio separado no Paper.</p>"
doc += grid(
    picture(proof / "3_3.png", "bairro", "Fabric · bairro central"),
    picture(
        paper_proof / "3_3.png",
        "bairro-paper",
        "Paper · bairro central após reinício",
    ),
    picture(proof / "7_2.png", "serra", "Fabric · região leste"),
    picture(paper_proof / "7_2.png", "serra-paper", "Paper · região leste"),
    picture(proof / "1_6.png", "rua", "Fabric · setor 1,6"),
    picture(paper_proof / "1_6.png", "rua-paper", "Paper · setor 1,6"),
    picture(proof / "2_2.png", "centro-oeste", "Fabric · setor 2,2"),
    picture(paper_proof / "2_2.png", "centro-oeste-paper", "Paper · setor 2,2"),
)
doc += (
    "<details><summary>Mapa completo de materiais</summary>"
    + picture(city / "map.png", "mapa", "Vista de cima · 512 × 512")
    + "</details>"
)
doc += (
    link("Valdoria-512.zip", "Original · Fabric 1.21.1")
    + link("Valdoria-Paper-26.3.zip", "Original · Paper 26.3")
    + link("cidade-paper.json", "Montagem no Paper")
    + link("cidade.json", "Coordenadas de montagem")
    + link("district.py", "Gerador de bairros")
)
doc += "<details><summary>Correções · passagens das torres</summary><p>Na primeira implantação, os salões das regiões 3,3 e 4,3 têm espaços isolados atrás das estantes e nas torres. A revisão abriu passagens e manteve 62 regiões idênticas. A verificação geométrica alcançou os 25.272 pisos livres dos 172 ambientes. Os testes em jogo confirmaram o acesso aos quatro cantos e à estante nos dois salões.</p>"
doc += grid(
    picture(
        root / "atlas/3_3-cut.png",
        "antes-sala",
        "Salão no alto à esquerda · primeira implantação",
    ),
    picture(
        root / "revised-atlas/3_3-cut.png",
        "depois-sala",
        "Novo acesso pela estante e aberturas nas torres",
    ),
)
doc += (
    link("Valdoria-ajustada.zip", "Cópia ajustada · base 1.21.1")
    + link("district-ajustado.py", "Gerador ajustado")
    + link("ajustes.json", "Diferenças por bloco")
    + "</details>"
)
doc += '</section><section id="estudos"><small>04 / Estudos</small><h2>Quatro exercícios de arquitetura</h2><p>Os 14 percursos passaram na análise geométrica. As vistas abaixo são renders do motor. A avaliação de 10/10 foi enviada em conjunto para estas quatro vistas e a captura do bairro central. A meta por obra continua em avaliação.</p>'
for style, title in [
    ("Castle", "Castelo"),
    ("Village", "Vila japonesa"),
    ("House", "Mansão"),
    ("Ridge", "Vila de montanha"),
]:
    folder = root / "studies3" / ("Study" + style) / "revisions/1"
    study = read(folder / "study.json")
    assert study["check"]["passed"]
    f = copy(folder / "build.schem", style + ".schem")
    a, b, c = study["views"]
    doc += (
        "<h3>"
        + title
        + "</h3>"
        + grid(
            picture(folder / (a + ".png"), style + "-1", "Vista principal"),
            picture(folder / (c + ".png"), style + "-2", "Corte horizontal"),
        )
        + link(f, "Schematic")
        + link(copy(folder / (b + ".png"), style + "-3.png"), "Outra vista")
    )
doc += link("studies.py", "Gerador dos quatro estudos") + "</section>"
doc += '<section id="dados"><small>05 / Auditoria</small><h2>Evidências locais</h2><p>As medições de tempo abrangem a compilação e o empacotamento offline. O uso de memória é o pico do processo Python principal. A bateria de três repetições também registra os custos com cache.</p>'
for f, title in [
    ("ensaios.json", "Laboratórios"),
    ("torres.json", "Percursos e edições preservadas"),
    ("leitura-torres-paper.json", "Leitura independente · cidade revisada"),
    ("reproducao.json", "Retomada e MCP"),
    ("desempenho.json", "Desempenho"),
    ("leitura.txt", "Leitura independente · base"),
    ("leitura-paper.json", "Leitura independente · Paper"),
    ("plataformas.json", "Testes por plataforma"),
    ("avaliacao.html", "Formulário às cegas"),
    ("regressao.txt", "Regressão 0.2"),
    ("avaliacao-conjunto.json", "Avaliação conjunta"),
]:
    doc += link(f, title)
doc += "</section></html>"
(out / "index.html").write_text(doc)
(out / "SHA256SUMS").write_text(
    "".join(
        hashlib.sha256(f.read_bytes()).hexdigest() + "  " + f.name + "\n"
        for f in sorted(out.iterdir())
        if f.name != "SHA256SUMS"
    )
)
with zipfile.ZipFile(
    out.parent / (out.name + ".zip"), "w", zipfile.ZIP_DEFLATED
) as archive:
    for f in sorted(out.iterdir()):
        archive.write(f, out.name + "/" + f.name)
print(out / "index.html")
