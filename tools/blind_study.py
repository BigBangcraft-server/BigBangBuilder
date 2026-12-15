"""Private offline A/B evaluation. Only the questionnaire is suitable for a reviewer."""

import argparse
import base64
import hashlib
import json
from pathlib import Path
import secrets

CAMERA = ("level", "night", "eye", "fov", "az", "el", "res", "samples", "clip")
FORM = """<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'none'">
<title>Avaliação de arquitetura • BigBangBuilder</title>
<style>
body{font:17px/1.5 system-ui;background:#f4f0e8;color:#142e2c;max-width:1200px;margin:auto;padding:3vw}
h1,h2{font:normal clamp(32px,4vw,56px) Georgia,serif;letter-spacing:-.03em;margin:10px 0}
small{font-weight:bold;color:#984025;text-transform:uppercase;letter-spacing:.15em}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:20px}
section{border-top:1px solid #b2bcb7;padding:24px 0;margin-top:22px}
img{width:100%;display:block;margin:10px 0;border-radius:8px}
input,textarea,button{font:inherit;padding:10px;border:1px solid #71877d;border-radius:6px;background:#fffcf6}
textarea{display:block;width:100%;box-sizing:border-box;margin:8px 0}
button{padding:14px 22px;border-radius:32px;background:#184238;color:#fff;cursor:pointer}
label{display:block;margin:10px 0}input{width:4em;margin-left:8px}
@media(max-width:680px){.pair{display:block}}
</style><small>BigBangBuilder · Estudo visual</small><h1>Qual solução funciona melhor?</h1>
<p>Dê uma nota de 0 a 10 a cada vista. Observe silhueta, composição, materiais e integração com o entorno. Empates são válidos. Avalie somente o que aparece na imagem.</p>
<form>"""
END = """<button>Salvar respostas neste dispositivo</button><p>O arquivo JSON fica com você. Esta página funciona offline.</p></form>
<script>
document.querySelector("form").onsubmit=e=>{
 e.preventDefault()
 const answers=[...document.querySelectorAll("section")].map(s=>({
 id:s.id,A:s.querySelector(".A").valueAsNumber,B:s.querySelector(".B").valueAsNumber,reason:s.querySelector("textarea").value.trim()
 }))
 if(answers.some(a=>!a.reason)){alert("Inclua uma justificativa por par.");return}
 const link=document.createElement("a")
 link.href=URL.createObjectURL(new Blob([JSON.stringify(answers)],{type:"application/json"}))
 link.download="respostas.json";link.click()
 setTimeout(()=>URL.revokeObjectURL(link.href),5000)
}
</script></html>"""


def read(path):
    return json.loads(path.read_bytes())


def make(root, output, key):
    groups = ["Castle", "Village", "House", "Ridge"]
    secrets.SystemRandom().shuffle(groups)
    page = FORM
    mapping = {}
    first = secrets.randbelow(2)
    for i, style in enumerate(groups):
        token = secrets.token_hex(10)
        order = [2, 3] if (first + i) % 2 else [3, 2]
        page += f'<section id="{token}"><small>Par {i + 1} de {len(groups)}</small><div class="pair">'
        item = mapping[token] = dict(style=style)
        camera = None
        for label, revision in zip("AB", order):
            folder = root / f"studies{revision}" / ("Study" + style) / "revisions/1"
            study = read(folder / "study.json")
            if not study["check"]["passed"]:
                raise ValueError("Invalid test scene")
            name = study["views"][0]
            data = read(folder / (name + ".json"))
            params = [data[k] for k in CAMERA]
            if camera and params != camera:
                raise ValueError("Camera mismatch")
            camera = params
            img = (folder / (name + ".png")).read_bytes()
            item[label] = dict(
                version=revision, view=name, sha256=hashlib.sha256(img).hexdigest()
            )
            page += f'<label><strong>Vista {label}</strong><img alt="Vista {label}" src="data:image/png;base64,{base64.b64encode(img).decode()}">Nota {label}<input type="number" class="{label}" min="0" max="10" step="0.1" required></label>'
        if item["A"]["sha256"] == item["B"]["sha256"]:
            raise ValueError("Identical views")
        page += '</div><label>Qual detalhe pesou na sua avaliação?<textarea required maxlength="1000"></textarea></label></section>'
    if key.exists() or output.exists():
        raise FileExistsError("Keep existing survey keys")
    key.write_text(json.dumps(mapping, indent=2))
    output.write_text(page + END, encoding="utf-8")


def score(mapping, answers, estimates=None):
    if len(answers) != len(mapping) or {a["id"] for a in answers} != set(mapping):
        raise ValueError("Incomplete or repeated pair")
    result = []
    for answer in answers:
        item = mapping[answer["id"]]
        row = dict(style=item["style"], reason=answer["reason"].strip(), scores={})
        if not row["reason"]:
            raise ValueError("Missing reason")
        for letter in "AB":
            view = item[letter]
            value = answer[letter]
            if type(value) not in (int, float) or not 0 <= value <= 10:
                raise ValueError("Invalid grade")
            row["scores"][str(view["version"])] = value
        if estimates is not None:
            pred = [estimates[item[k]["sha256"]] for k in "AB"]
            if any(type(x) not in (float, int) or not 0 <= x <= 10 for x in pred):
                raise ValueError("Invalid estimate")
            row.update(
                mae=sum(abs(pred[j] - answer[k]) for j, k in enumerate("AB")) / 2,
                agreement=(pred[0] > pred[1]) - (pred[0] < pred[1])
                == (answer["A"] > answer["B"]) - (answer["A"] < answer["B"]),
            )
        result.append(row)
    return dict(
        pairs=len(result),
        works=result,
        agreement=sum(x["agreement"] for x in result) / len(result)
        if estimates
        else None,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("key", type=Path)
    parser.add_argument("--form", type=Path)
    parser.add_argument("--root", type=Path, default=Path("local/v1"))
    parser.add_argument("--answers", type=Path)
    parser.add_argument("--estimates", type=Path)
    args = parser.parse_args()
    if args.form:
        make(args.root, args.form, args.key)
    elif args.answers:
        print(
            json.dumps(
                score(
                    read(args.key),
                    read(args.answers),
                    read(args.estimates) if args.estimates else None,
                ),
                indent=2,
            )
        )
    else:
        parser.error("Supply --form or --answers")
