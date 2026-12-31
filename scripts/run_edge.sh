#!/usr/bin/env bash
# Edge를 카메라 구성만 바꿔 같은 조건으로 주행시킨다.
# 사용법: scripts/run_edge.sh <실행 이름> <6|3|1|3b|1b> [추가 hydra 설정...]
#   6: 전체   3: 전방 광각 + 좌우   1: 전방 광각
# 카메라를 뺄 때는 모델 입력과 렌더링 양쪽에서 함께 뺀다.
#   3b, 1b: 6대를 모두 렌더링하되, 3대/1대에 없는 카메라는 모델에 넣기 직전에 검은 화면으로 바꾼다.
#           입력 형식(카메라 칸, 프레임 수, 시각)이 6대와 똑같아서, 화면 내용이 없는 영향만 볼 수 있다.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NAME="${1:?실행 이름이 필요합니다}"
SET="${2:?카메라 구성(6, 3, 1, 3b, 1b)이 필요합니다}"
shift 2

BLACK=""
case "$SET" in
  3b) BLACK=camera_rear_left_70fov,camera_rear_right_70fov,camera_front_tele_30fov ;;
  1b) BLACK=camera_cross_left_120fov,camera_cross_right_120fov,camera_rear_left_70fov,camera_rear_right_70fov,camera_front_tele_30fov ;;
esac
case "$SET" in
  6|3b|1b) CAMS=(cross_left_120fov front_wide_120fov cross_right_120fov rear_left_70fov rear_right_70fov front_tele_30fov) ;;
  3) CAMS=(cross_left_120fov front_wide_120fov cross_right_120fov) ;;
  1) CAMS=(front_wide_120fov) ;;
  *) echo "카메라 구성은 6, 3, 1, 3b, 1b 중 하나여야 합니다." >&2; exit 1 ;;
esac

# 여러 모델 코드가 섞이지 않게, 패치가 적용됐는지 확인한다.
grep -q "Edge blackout cameras" \
  "$ROOT/external/alpasim/src/driver/src/alpasim_driver/models/alpamayo2_edge_model.py" \
  || { echo "patches/alpasim-edge-camera-subset.patch를 먼저 적용하세요." >&2; exit 1; }

use="" render=""
for c in "${CAMS[@]}"; do
  use+="${use:+,}camera_$c"
  render+="${render:+,}{logical_id:camera_$c,height:1080,width:1900,frame_interval_us:100000,shutter_duration_us:30000}"
done

[ -n "$BLACK" ] && set -- "+driver.model.blackout_cameras=[$BLACK]" "$@"

# SEED를 주면 모델의 무작위 뽑기를 고정한다. 판단마다 SEED + 판단 번호를 쓰므로, 시드끼리는 1000 이상 띄운다.
[ -n "${SEED:-}" ] && set -- "driver.model.force_determinism=true" "+runtime.simulation_config.random_seed=$SEED" "$@"

exec "$ROOT/scripts/run_alpasim.sh" "$NAME" driver=alpamayo2_edge \
  "driver.inference.use_cameras=[$use]" \
  "runtime.simulation_config.cameras=[$render]" \
  'eval.video.video_layouts=[DEFAULT,REASONING_OVERLAY]' "$@"
