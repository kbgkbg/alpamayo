#!/usr/bin/env bash
# 길 안내문만 NVIDIA 공식(v5_anonymized)으로 바꿔 교차로 씬 4개를 달린다. 시드는 side4_*_02와 같아서 짝지어 비교할 수 있다.
# 사용법: nav_check.sh [구성...]  (기본: 6 3 1)   끝난 실행은 건너뛴다.
# 안내문 파일은 Git LFS에 있어 따로 받아 external/nav_v5_anonymized에 둔다. AlpaSim 폴더는 패치 외에 바꾸지 않는다.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IDS=$(tail -n +2 "$ROOT/scenes/side_view_4.csv" | cut -d, -f1 | sed 's/^/clipgt-/' | paste -sd,)
[ $# -gt 0 ] || set -- 6 3 1
bad=0
for c in "$@"; do
  name="side4_${c/%[631]/${c}cam}_nav"; out="$ROOT/results/$name"
  grep -q '^exit_code: 0' "$out/meta.txt" 2>/dev/null && { echo "$name 건너뜀"; continue; }
  [ -e "$out" ] && mv "$out" "${out}_failed_$(date +%H%M%S)"
  SEED=100000 "$ROOT/scripts/run_edge.sh" "$name" "$c" "scenes.clip_ids=[$IDS]" \
    nav_instruction=v5_anonymized "defines.route_data=$ROOT/external/nav_v5_anonymized" | grep -E "exit|wall|vram" | tr '\n' ' '
  grep -q '^exit_code: 0' "$out/meta.txt" || bad=$((bad + 1)); echo " $name"
done
echo "실패한 실행: $bad"; exit "$bad"
