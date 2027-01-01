#!/usr/bin/env bash
# 두 구성을 시뮬레이터 2벌로 함께 달린다. 사용법: run_eval30_pair.sh <구성 1> <구성 2>
# 씬마다 난수와 계산이 따로라서 주행 조건은 한 벌일 때와 같다. 모델 계산 시간과 VRAM은 서로 섞이므로 비교에 쓰지 않는다.
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
# 다른 한 벌이 쓰는 만큼을 빼고도 자리가 있을 때만 시작한다.
export CACHE=1 GPU_FREE_BELOW=19000 THREADS=8
PROJECT=eval_a PORT=6000 ORDER="0 1 2" scripts/run_eval30.sh "$1" > >(sed -u "s/^/[$1] /") & a=$!
sleep 40
PROJECT=eval_b PORT=6100 ORDER="1 2 0" scripts/run_eval30.sh "$2" > >(sed -u "s/^/[$2] /") & b=$!
wait $a; ra=$?; wait $b; rb=$?; echo "종료 코드: $1=$ra $2=$rb"; exit $((ra + rb))
