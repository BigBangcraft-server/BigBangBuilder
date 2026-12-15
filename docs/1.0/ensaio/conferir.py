"""Conferir recibos da RC1 sem executar o conteúdo recebido nem certificar a origem."""

import argparse
import json
import re
import zipfile
from hashlib import sha256
from pathlib import Path

from validar import TARGETS, archive, check


def unique(rows):
    result = dict(rows)
    check(len(result) == len(rows), "Chave duplicada")
    return result


def inspect(raw, folder):
    data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    host = data["host"], data["machine"]
    path, digest, manifest = archive(folder, host)
    check(data["package_sha256"] == digest, "Pacote de outro alvo ou revisão")
    with zipfile.ZipFile(path) as z:
        count = len(z.namelist()) - 1
    check(
        data["inventory"]
        == {"version": "1.0.0-rc1", "members": count, "manifest_sha256": manifest},
        "Inventário divergente",
    )
    check(data["environment_source"] == "operator declaration only", "Falta declaração")
    check(data["execution"] in ("native", "emulated", "unknown"), "Origem inválida")
    check(
        data["fixture"] is False and re.fullmatch(r"3\.12\.\d+", data["python"]),
        "Ensaio ou Python inválido",
    )
    check(data["update_kind"] == "same-release reinstall", "Tipo de atualização")
    check(
        all(
            data[k] is True
            for k in (
                "update",
                "invalid_hash_rejected",
                "rollback",
                "deactivated",
                "projects_preserved",
            )
        ),
        "Ciclo incompleto",
    )
    check(
        data["installed_core"]
        == {
            "binary": "build",
            "voxels": 100,
            "voxel_hash": "949eec76c9902ed5fc3ad8f7f0e37568b36b1294f0ba69dc0fa75f1c1e837abe",
            "renders": [{"center": 15, "visible": 576}, {"center": 15, "visible": 400}],
            "pixel_map": 2,
        },
        "Núcleo divergente",
    )
    m = data["mcp"]
    check(
        data["profiles"] == 3
        and m["tools"] == 78
        and m["revision"] == 2
        and m["blocks"] == 16,
        "Contrato MCP",
    )
    check(
        all(m[k] is True for k in ("queue_private", "stale_rejected", "text_client")),
        "Sessões",
    )
    check(
        m["assets"] == "minecraft"
        and m["cross_client_pick"] == {k: ["up", [2, 0, 0]] for k in ("1", "2")},
        "Texturas ou seleção ausentes",
    )
    renders = m["render_sha256"]
    check(
        set(renders) == {"1", "2"}
        and len(set(renders.values())) == 2
        and all(re.fullmatch("[0-9a-f]{64}", s) for s in renders.values()),
        "Imagens",
    )
    for k in ("sdk_refusal_checked", "bridge_available"):
        check(type(m[k]) is bool, "Capacidades")
    if host[0] != "Linux":
        check(
            m["sdk_refusal_checked"] and not m["bridge_available"],
            "Capacidades incompatíveis",
        )
    return host, {
        "sha256": sha256(raw).hexdigest(),
        "declared": data["execution"],
        "python": data["python"],
        "bridge_available": m["bridge_available"],
        "sdk_refusal_checked": m["sdk_refusal_checked"],
    }


def collect(reports, folder):
    received = {}
    for raw in reports:
        host, row = inspect(raw, folder)
        check(host not in received, "Somente um relatório por plataforma em cada lote")
        received[host] = row
    return {
        "provenance": "manual review required",
        "platforms": {" ".join(h): received.get(h) for h in TARGETS},
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archives", type=Path, default=Path("dist"))
    cli.add_argument("reports", nargs="+", type=Path)
    args = cli.parse_args()
    try:
        for path in args.reports:
            check(path.is_file() and path.stat().st_size <= 65536, "Arquivo inválido")
        print(
            json.dumps(
                collect((p.read_bytes() for p in args.reports), args.archives), indent=2
            )
        )
    except (
        OSError,
        KeyError,
        ValueError,
        TypeError,
        RecursionError,
        zipfile.BadZipFile,
    ) as exc:
        cli.error(str(exc))
