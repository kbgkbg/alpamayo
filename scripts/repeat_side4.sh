#!/usr/bin/env bash
# 교차로 씬 4개를 다섯 구성으로 2번씩 더 달린다. 구성끼리 같은 시드를 쓴다.
# 끝난 실행은 건너뛰므로, 중간에 멈추면 다시 실행해 이어서 달린다. 실패한 폴더는 지우지 않고 _failed로 남긴다.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IDS=$(tail -n +2 "$ROOT/scenes/side_view_4.csv" | cut -d, -f1 | sed 's/^/clipgt-/' | paste -sd,)
bad=0
for rep in 02:100000 03:200000; do
  for c in 6 3b 1b 3 1; do
    name="side4_${c/%[631]/${c}cam}_${rep%%:*}"; out="$ROOT/results/$name"
    grep -q '^exit_code: 0' "$out/meta.txt" 2>/dev/null && { echo "$name 건너뜀"; continue; }
    [ -e "$out" ] && mv "$out" "${out}_failed_$(date +%H%M%S)"
    SEED="${rep##*:}" "$ROOT/scripts/run_edge.sh" "$name" "$c" "scenes.clip_ids=[$IDS]" "$@" | grep -E "exit|wall|vram" | tr '\n' ' '
    grep -q '^exit_code: 0' "$out/meta.txt" || bad=$((bad + 1)); echo " $name"
  done
done
echo "실패한 실행: $bad"; exit "$bad"
