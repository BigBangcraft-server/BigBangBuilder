"""Static offline city atlas. No tracking, remote resources or server access."""

import json
import shutil
from bbb.store import hash_file


def publish(source, output, manifest, revised=None):
    records = []
    for tile in manifest["tiles"]:
        i, j = tile["tile"]
        active = source
        if revised and (revised / f"{i}_{j}.receipt").is_file():
            active = revised
        rec = json.loads((active / f"{i}_{j}.receipt").read_bytes())
        if (
            rec["hash"] != tile["hash"]
            or rec["tile"] != [i, j]
            or len(rec["rooms"]) != tile["rooms"]
        ):
            raise ValueError("Mismatched atlas")
        for kind in ["exterior", "cut"]:
            view = rec["views"][kind]
            file = active / f"{i}_{j}-{kind}.png"
            if hash_file(file) != view["sha256"]:
                raise ValueError("Changed atlas image")
            view["file"] = "atlas-" + file.name
            shutil.copyfile(file, output / view["file"])
        records.append(rec)
    data = json.dumps(records, ensure_ascii=False)
    (output / "atlas.json").write_text(data)
    (output / "atlas.html").write_text(
        PAGE.replace("__RECORDS__", data.replace("<", r"\u003c"))
    )


PAGE = """<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Valdória • Atlas das regiões</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1480px;padding:22px 3vw 42px;color:#112e2b;background:#f4f0e8;font:16px/1.55 system-ui}
nav,header,.row{display:flex;align-items:center;gap:12px;justify-content:space-between;flex-wrap:wrap}
nav{border-bottom:1px solid #bbb7ac;padding-bottom:14px}a{color:inherit;text-underline-offset:4px}small{color:#a4422b;font-weight:bold;letter-spacing:.15em}
h1,h2{font:normal clamp(34px,4.3vw,69px)/1 Georgia,serif;margin:18px 0;letter-spacing:-.04em}
h2{font-size:clamp(28px,2.5vw,43px);margin:0}h3{margin:22px 0 6px}
button{cursor:pointer;font:inherit;padding:8px 16px;background:none;border-radius:24px;color:inherit;border:1px solid #40685c}
button:hover,button:focus-visible{background:#143e38;color:white}
main{display:grid;grid-template-columns:27% 1fr;gap:3%;margin:20px 0}
#map{background:url(mapa.png) center/cover;aspect-ratio:1;border-radius:8px;display:grid;grid-template-columns:repeat(8,1fr);overflow:hidden;margin:12px 0 16px}
#map button{padding:0;border-radius:0;border:1px solid #fff5;color:white;font-weight:600;font-size:clamp(10px,1vw,16px);text-shadow:0 1px 2px black;background:#102e2c66}
#map button:hover,#map button:focus-visible{background:transparent;outline:2px solid white;outline-offset:-3px}
#map button[aria-pressed=true]{background:#993718cc;outline:3px solid #ffd87c;outline-offset:-3px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:15px;margin:14px 0}img{width:100%;display:block;border-radius:9px}
p{margin:10px 0 16px}.hint,figcaption{color:#445d56;font-size:14px}figure{margin:0}figcaption{padding-top:5px}
#rooms>div{border-bottom:1px solid #c4c7c0;padding:10px 0}#stats{margin:9px 0;color:#844128;font-weight:600}
@media(max-width:820px){main{display:block}#map{max-width:390px}article{margin-top:22px}#map button{font-size:12px}}
@media(max-width:520px){.grid{display:block}figure{margin:12px 0}button{padding:6px 11px}}
</style>
<nav><a href="index.html#cidade">← Caderno de obras</a><small>BIGBANGBUILDER &nbsp; / &nbsp; ATLAS</small><a href="atlas.json">Dados de inspeção</a></nav>
<header><h1>Valdória</h1><div>512 × 512 blocos &nbsp; · &nbsp; 64 regiões &nbsp; · &nbsp; 172 ambientes</div></header>
<main><aside><small>ESCOLHA UMA REGIÃO</small><div id="map"></div>
<div class="row"><button id="back">← Anterior</button><button id="next">Próxima →</button></div>
<p class="hint">O norte fica no topo do mapa. Cada quadrado representa 64 × 64 blocos. As coordenadas são relativas à origem da cidade.</p></aside>
<article><h2 id="title" aria-live="polite"></h2><div id="stats"></div>
<div class="grid"><figure><a id="openExterior"><img id="exterior" alt="Vista externa"></a><figcaption>Vista externa · render do motor</figcaption></figure>
<figure><a id="openCut"><img id="cut" alt="Corte do térreo"></a><figcaption>Térreo · corte até a altura 2</figcaption></figure></div>
<h3>Circulação interna</h3><div id="rooms"></div>
<p class="hint">A contagem mede os pisos alcançáveis a partir do fim de uma rota, com dois blocos livres acima e sem mudança de altura. A análise é geométrica. As caminhadas reais estão no relatório dos laboratórios.</p>
</article></main>
<script>
const tiles=__RECORDS__, $=id=>document.getElementById(id);
const districts={grove:"Bosque",market:"Mercado",heights:"Colinas",harbor:"Porto"};
let current=27;
function show(index){
 current=(index+tiles.length)%tiles.length;
 const area=tiles[current];
 Array.from($("map").children).forEach((b,i)=>b.setAttribute("aria-pressed",String(i===current)));
 $("title").textContent=districts[area.district]+" · região "+area.tile.join(", ");
 $("stats").textContent=area.blocks.toLocaleString("pt-BR")+" blocos  ·  "+area.routes+" rotas  ·  "+area.rooms.length+" ambientes";
 $("exterior").src=$("openExterior").href=area.views.exterior.file;
 $("cut").src=$("openCut").href=area.views.cut.file;
 $("rooms").replaceChildren();
 if(!area.rooms.length)$("rooms").textContent="Área aberta sem ambientes internos cadastrados.";
 area.rooms.forEach(room=>{
 const line=document.createElement("div");line.className="row";
 const name=document.createElement("strong");name.textContent=room.id+" · "+room.anchor.join(", ");
 const state=document.createElement("span");state.textContent=room.reachable+" de "+room.floor_clear+" pisos livres alcançáveis";
 line.append(name,state);$("rooms").append(line)
 });
}
tiles.forEach((area,i)=>{const b=document.createElement("button"); b.textContent=area.tile.join(",");b.setAttribute("aria-label","Região "+b.textContent);b.onclick=()=>show(i);$("map").append(b)});
$("back").onclick=()=>show(current-1); $("next").onclick=()=>show(current+1);show(current);
</script></html>"""
