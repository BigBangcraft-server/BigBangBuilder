#!/usr/bin/env bash
set -eu
cd "$(dirname "$(realpath "$0")")/.."
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -c constraints.txt pytest
.venv/bin/python -c 'from bbb.codec import ids;print(len(ids()), "block ids")'
make test
if [[ "${1:-}" == "--worldedit" ]]; then .venv/bin/python tools/worldedit.py; fi
(cd bridge && ./gradlew build configureClientLaunch)
.venv/bin/python tools/smoke.py
