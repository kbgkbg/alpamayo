#!/usr/bin/env bash
# 평가 씬 30개(scenes/eval_30.csv)를 공식 길 안내문으로 달린다. 씬을 받는 것부터 시작하고, 다시 실행하면 이어서 한다.
# 사용법: run_eval30.sh [구성...]  (기본: 6 3 1)
# 10개씩 세 묶음(a, b, c)으로 나눈다. 유형이 고르게 섞이게 세 줄에 하나씩 뽑고, 한 묶음을 모든 구성이 끝낸 뒤 다음으로 간다.
# 그래서 중간에 멈춰도 구성끼리 같은 씬으로 비교할 수 있다.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT"
CSV=scenes/eval_30.csv; USDZ=external/alpasim/data/nre-artifacts/all-usdzs; REPO=nvidia/PhysicalAI-Autonomous-Vehicles-NuRec
[ $# -gt 0 ] || set -- 6 3 1

mapfile -t ROWS < <(tail -n +2 "$CSV" | cut -d, -f1,2)
paths=(); for r in "${ROWS[@]}"; do [ -e "$USDZ/${r#*,}.usdz" ] || paths+=("sample_set/26.01_release/${r%,*}/${r%,*}.usdz"); done
if [ ${#paths[@]} -gt 0 ]; then
  for try in 1 2 3; do hf download "$REPO" "${paths[@]}" --repo-type dataset --revision 26.01 > external/download.log 2>&1 && break; echo "내려받기 재시도 $try"; sleep 20; done
  for r in "${ROWS[@]}"; do   # AlpaSim은 파일 이름이 uuid여야 한다. 복사하지 않고 하드링크로 잇는다.
    src=$(ls "$HOME"/.cache/huggingface/hub/datasets--nvidia--PhysicalAI-Autonomous-Vehicles-NuRec/snapshots/*/sample_set/26.01_release/"${r%,*}"/*.usdz 2>/dev/null | head -1)
    [ -n "$src" ] && ln -f "$(readlink -f "$src")" "$USDZ/${r#*,}.usdz"
  done
fi
for r in "${ROWS[@]}"; do [ -s "$USDZ/${r#*,}.usdz" ] || { echo "씬이 없음: $r"; exit 98; }; done
echo "씬 ${#ROWS[@]}개 준비됨 $(date +%T)"

bad=0
for k in ${ORDER:-0 1 2}; do   # ORDER: 묶음 순서. 2벌을 띄울 때 큰 씬이 겹치지 않게 엇갈린다
  ids=""; for i in "${!ROWS[@]}"; do [ $((i % 3)) -eq $k ] && ids+="${ids:+,}clipgt-${ROWS[$i]%,*}"; done
  for c in "$@"; do
    name="eval30_${c/%[631]/${c}cam}_$(printf "\\x$((61 + k))")"; out="results/$name"
    grep -q '^exit_code: 0' "$out/meta.txt" 2>/dev/null && { echo "$name 건너뜀"; continue; }
    [ -e "$out" ] && mv "$out" "${out}_failed_$(date +%H%M%S)"
    # 같은 PC의 다른 프로그램이 GPU를 쓰고 있으면 기다린다(최대 2시간).
    for w in $(seq 120); do [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)" -lt "${GPU_FREE_BELOW:-6000}" ] && break; [ "$w" = 1 ] && echo "GPU 대기 시작 $(date +%T)"; sleep 60; done
    SEED=100000 scripts/run_edge.sh "$name" "$c" "scenes.clip_ids=[$ids]" \
      nav_instruction=v5_anonymized "defines.route_data=$ROOT/external/nav_v5_anonymized" | grep -E "exit|wall|vram" | tr '\n' ' '
    grep -q '^exit_code: 0' "$out/meta.txt" || bad=$((bad + 1)); echo " $name $(date +%T)"
  done
done
echo "실패한 실행: $bad"; exit "$bad"
