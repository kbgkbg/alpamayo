#!/usr/bin/env bash
# 주행 기록에서 그림 재료를 뽑는다. 사용법: export_rollouts.sh <출력 폴더(절대 경로)> <실행 이름>...
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; A="$ROOT/external/alpasim"; out="$1"; shift; mkdir -p "$out"
docker run --rm --cpus 3 -v "$A/src:/repo/src:ro" -v "$ROOT/results:/r:ro" -v "$A/data/nre-artifacts/all-usdzs:/usdz:ro" \
  -v "$ROOT/scripts/export_rollouts.py:/s.py:ro" -v "$out:/o" --entrypoint /repo/.venv/bin/python alpasim-base:0.224.0 /s.py /r /o "$@"
