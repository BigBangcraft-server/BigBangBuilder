"""Install optional WorldEdit runtime in project-local cache after checking Modrinth hash."""

import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen


def get(url):
    return urlopen(
        Request(url, headers={"User-Agent": "BigBangBuilder/0.1 (Studio 1.21.1)"}),
        timeout=45,
    ).read()


a = json.loads(
    get(
        "https://api.modrinth.com/v2/project/worldedit/version?loaders=%5B%22fabric%22%5D&game_versions=%5B%221.21.1%22%5D"
    )
)
f = next(v["files"][0] for v in a if v["version_number"] == "7.3.8")
data = get(f["url"])
if hashlib.sha512(data).hexdigest() != f["hashes"]["sha512"]:
    raise ValueError("Wrong digest")
path = Path("local/worldedit.jar")
path.parent.mkdir(exist_ok=True)
path.write_bytes(data)
print(f["filename"], f["hashes"]["sha512"])
