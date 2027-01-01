#!/usr/bin/env bash
# AlpaSim 폐루프 주행을 한 번 실행하고, 설정·로그·VRAM을 results/<이름>/ 에 남긴다.
#
# 사용법: scripts/run_alpasim.sh <실행 이름> [추가 hydra 설정...]
#   예:   scripts/run_alpasim.sh smoke_6cam driver=alpamayo2_edge
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SIM="$ROOT/external/alpasim"
NAME="${1:?실행 이름이 필요합니다}"
shift
OUT="$ROOT/results/$NAME"

# 이전 결과를 덮어쓰지 않는다. 실패한 실행도 기록으로 남기기 위해서다.
if [ -e "$OUT" ]; then
  echo "이미 있는 결과입니다: $OUT" >&2
  exit 1
fi
mkdir -p "$OUT"
export PATH="$HOME/.cargo/bin:$PATH"

# GPU를 더 쓰려고 씬을 함께 달릴 때는 시뮬레이터를 통째로 2벌 띄운다(scripts/run_eval30_pair.sh).
# 한 시뮬레이터에 여러 씬을 넣으면 렌더러가 "tensors on different devices" 오류로 주행을 실패시키고, CPU 전처리가 막혀 더 느렸다.
# PROJECT: 컨테이너 묶음 이름. 2벌이 서로 다른 이름을 써야 한다.   PORT: 시작 포트.   CACHE: 렌더러가 메모리에 들고 있을 씬 수.
# THREADS: 모델 쪽 전처리에 쓸 CPU 스레드 수. 정하지 않으면 코어를 전부 써서, 2벌일 때 서로 막아 75ms가 3초가 된다. 수를 줄여도 결과 픽셀은 같다.
export COMPOSE_PROJECT_NAME="${PROJECT:-run}"
ARGS=(
  deploy=local topology=1gpu
  "defines.nre_cache_size=${CACHE:-2}"
  "wizard.baseport=${PORT:-6000}"
  ${THREADS:+"services.driver.environments=[\"OMP_NUM_THREADS=$THREADS\"]"}
  runtime.endpoints.renderer.n_concurrent_rollouts=1
  runtime.endpoints.driver.n_concurrent_rollouts=1
  runtime.endpoints.physics.n_concurrent_rollouts=1
  runtime.endpoints.controller.n_concurrent_rollouts=1
  runtime.endpoints.trafficsim.n_concurrent_rollouts=1
  wizard.timeout=3600
  # 카탈로그는 같은 씬의 최신 버전(26.04)을 새로 받으려 한다. 받아둔 26.01만 쓴다.
  "+scenes.local_usdz_dir=$SIM/data/nre-artifacts/all-usdzs"
  "wizard.log_dir=$OUT/run"
  "$@"
)

# 폴더에 씬이 여러 개 있으면 AlpaSim이 전부 달린다. 씬을 지정하지 않으면 직진 씬 하나만 쓴다.
case " $* " in
  *" scenes.clip_ids="*|*" scenes.suite_ids="*) ;;
  *) ARGS+=("scenes.clip_ids=[clipgt-01d503d4-449b-46fc-8d78-9085e70d3554]") ;;
esac

{
  echo "date: $(date -Is)"
  echo "alpasim_commit: $(git -C "$SIM" rev-parse HEAD)"
  echo "alpasim_dirty: $(git -C "$SIM" status --porcelain --untracked-files=no | wc -l)"
  echo "repo_commit: $(git -C "$ROOT" rev-parse HEAD 2>/dev/null)"
  echo "repo_dirty: $(git -C "$ROOT" status --porcelain 2>/dev/null | wc -l)"
  echo "patch_applied: $(git -C "$SIM" diff | cmp -s - "$ROOT/patches/alpasim-edge-camera-subset.patch" && echo same || echo DIFFERENT)"
  echo "seed: ${SEED:-random}"
  echo "project: $COMPOSE_PROJECT_NAME"
  echo "args: ${ARGS[*]}"
} > "$OUT/meta.txt"

nvidia-smi --query-gpu=timestamp,memory.used,utilization.gpu --format=csv,nounits -l 1 \
  > "$OUT/vram.csv" &
SMI=$!
trap 'kill "$SMI" 2>/dev/null' EXIT

cd "$SIM" || exit 1
START=$(date +%s)
CMD="$(printf '%q ' uv run --no-sync alpasim_wizard "${ARGS[@]}")"
# 로그인 세션에 docker 그룹이 아직 없으면 sg로 그룹을 적용해 실행한다.
if docker info >/dev/null 2>&1; then
  bash -c "$CMD" > "$OUT/console.log" 2>&1
else
  sg docker -c "$CMD" > "$OUT/console.log" 2>&1
fi
RC=$?

{
  echo "exit_code: $RC"
  echo "wall_seconds: $(( $(date +%s) - START ))"
  echo "vram_peak_mib: $(awk -F', ' 'NR>1 && $2+0>m {m=$2+0} END {print m+0}' "$OUT/vram.csv")"
} >> "$OUT/meta.txt"
cat "$OUT/meta.txt"
exit "$RC"
