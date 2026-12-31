#!/usr/bin/env bash
# Docker Engine + NVIDIA Container Toolkit 설치 (Ubuntu 24.04).
# 일반 사용자로 실행한다. 필요한 곳에서만 sudo를 쓴다. 드라이버는 건드리지 않는다.
set -euo pipefail

if [ "$(id -u)" -eq 0 ]; then
  echo "sudo 없이 실행해 주세요: bash $0" >&2
  exit 1
fi

. /etc/os-release
ARCH="$(dpkg --print-architecture)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "[1/5] 서명 키 받기"
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o "$TMP/docker.asc"
# Docker가 공식 문서에 공개한 키 지문과 다르면 중단한다.
gpg --show-keys --with-colons "$TMP/docker.asc" \
  | grep '^fpr:::::::::9DC858229FC7DD38854AE2D88D81803C0EBFCD88:' >/dev/null \
  || { echo "Docker 서명 키 지문이 다릅니다. 중단합니다." >&2; exit 1; }

echo "[2/5] 저장소 등록 (sudo 비밀번호 입력)"
sudo install -m 0755 -d /etc/apt/keyrings
sudo install -m 0644 "$TMP/docker.asc" /etc/apt/keyrings/docker.asc
echo "deb [arch=$ARCH signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $VERSION_CODENAME stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
# nvidia-container-toolkit은 이 PC에 이미 등록된 NVIDIA CUDA 저장소에서 받는다.

echo "[3/5] 패키지 설치"
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin nvidia-container-toolkit

echo "[4/5] Docker에 GPU 연결"
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl enable --now docker
sudo systemctl restart docker

echo "[5/5] sudo 없이 docker를 쓰도록 그룹 추가 (AlpaSim 요구사항)"
sudo usermod -aG docker "$USER"

echo
echo "확인: 컨테이너 안에서 GPU 보기"
sudo docker run --rm --gpus all ubuntu:24.04 nvidia-smi
echo
echo "설치 완료. 로그아웃 후 다시 로그인하면 sudo 없이 docker를 쓸 수 있습니다."
