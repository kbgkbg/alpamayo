#!/usr/bin/env bash
# WASD로 직접 운전한다. 운전 창(컨테이너)을 띄운 뒤 시뮬레이터를 연결한다.
# 사용법: scripts/manual_drive.sh [추가 hydra 설정...]
set -uo pipefail

# 로그인 세션에 docker 그룹이 아직 없으면 그룹을 적용해 다시 실행한다.
if ! docker info >/dev/null 2>&1; then
  [ -n "${MANUAL_DRIVE_SG:-}" ] && { echo "docker에 접근할 수 없습니다." >&2; exit 1; }
  export MANUAL_DRIVE_SG=1
  exec sg docker -c "$(printf '%q ' "$0" "$@")"
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NAME="manual_$(date +%m%d_%H%M%S)"
WINDOW=alpasim-manual-driver
# 시뮬레이터 컨테이너 안의 localhost는 이 PC가 아니다. 도커 내부 주소로 연결한다.
ADDR="$(docker network inspect bridge -f '{{(index .IPAM.Config 0).Gateway}}')"
PORT=6789
: "${DISPLAY:=:0}"
: "${XAUTHORITY:=/run/user/$(id -u)/gdm/Xauthority}"

if docker ps --format '{{.Names}}' | grep -qx "$WINDOW"; then
  echo "운전 창이 이미 떠 있습니다. 창을 닫고 다시 실행하세요." >&2
  exit 1
fi

# 지난 실행이 강제로 끊기면 멈춘 컨테이너가 남아 이름이 겹친다. 실행 중인 것은 위에서 걸렀다.
docker rm "$WINDOW" >/dev/null 2>&1

# 이 PC와 컨테이너에서만 접속되는 주소에 띄운다.
# 이미지의 Python이 /root 아래에 있어 일반 사용자로는 실행되지 않는다(컨테이너 안 root 사용).
docker run -d --name "$WINDOW" --network host --ipc host \
  --security-opt no-new-privileges \
  -e DISPLAY="$DISPLAY" -e XAUTHORITY=/tmp/.xauth -e HOME=/tmp \
  -v /tmp/.X11-unix:/tmp/.X11-unix:ro -v "$XAUTHORITY":/tmp/.xauth:ro \
  -w /tmp --entrypoint /repo/.venv/bin/python alpasim-base:0.224.0 \
  -m alpasim_driver.main --config-path=/repo/src/driver/configs --config-name=manual \
  host="$ADDR" port="$PORT" output_dir=/tmp/driver hydra.run.dir=/tmp/hydra >/dev/null || exit 1
trap 'docker rm -f "$WINDOW" >/dev/null 2>&1' EXIT

for _ in $(seq 40); do
  ss -ltn | grep -q ":$PORT " && break
  if ! docker ps --format '{{.Names}}' | grep -qx "$WINDOW"; then
    echo "운전 창이 시작 중에 종료됐습니다." >&2
    docker logs --tail 20 "$WINDOW" >&2
    exit 1
  fi
  sleep 1
done
ss -ltn | grep -q ":$PORT " || { docker logs --tail 20 "$WINDOW"; exit 1; }

echo "운전 창 준비 완료. 시뮬레이터를 연결합니다: results/$NAME"
"$ROOT/scripts/run_alpasim.sh" "$NAME" driver=manual driver_source=external_static \
  "wizard.external_services.driver=[\"$ADDR:$PORT\"]" "$@"
