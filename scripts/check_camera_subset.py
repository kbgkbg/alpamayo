"""카메라 6대/3대/1대 입력이 Edge를 통과하는지 확인하고 추론 시간과 VRAM을 잰다.

AlpaSim 컨테이너 안에서 실행한다. 정지 사진을 반복해 넣으므로 운전 품질은 볼 수 없다.
"""
import logging, statistics, sys, time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import torch
from PIL import Image
from alpasim_driver.models.alpamayo2_edge_model import Alpamayo2EdgeModel as Edge
from alpasim_driver.models.base import DriveCommand, PredictionInput
from alpasim_driver.schema import ModelConfig
from alpasim_grpc.v0.common_pb2 import Pose, PoseAtTime, Quat, Vec3

logging.basicConfig(level=logging.INFO, format="%(message)s")
W, L, R = "camera_front_wide_120fov", "camera_cross_left_120fov", "camera_cross_right_120fov"
T = "camera_front_tele_30fov"
photos = Path(sys.argv[1])
def load(name):
    f = next((photos / name).glob("*.jpeg"))
    return np.asarray(Image.open(f).convert("RGB").resize((1920, 1080)))
img = {W: load("front"), L: load("left"), R: load("right"), T: load("tele")}
gray = np.full((1080, 1920, 3), 90, np.uint8)
times = range(1_000_000, 3_000_001, 100_000)

rows = []
for label, cams in (("6", list(Edge.CAMERA_IDS)), ("3", [W, L, R]), ("1", [W])):
    cfg = ModelConfig(model_type="alpamayo2_edge", checkpoint_path="nvidia/Alpamayo2-Edge",
                      device="cuda", image_decode_device="cpu", diffusion_expert_cuda_graph=False)
    m = Edge.from_config(cfg, torch.device("cuda"), cams, 21, 10)
    inp = PredictionInput(
        camera_images={c: [(t, img.get(c, gray)) for t in times] for c in cams},
        ego_pose_history=[PoseAtTime(timestamp_us=t, pose=Pose(vec=Vec3(x=5 * t / 1e6), quat=Quat(w=1.0))) for t in times],
        navigation=SimpleNamespace(instruction_text="Continue straight"), command=DriveCommand.STRAIGHT,
        speed=5.0, acceleration=0.0, inference_seed=0, previous_plan=None, route=None)
    sample = m._prepare_sample(inp, 3_000_000)["sample"]
    frames = len(sample["camera_indices"])
    # 전처리 도구를 재사용해도 모델 입력이 완전히 같은지 확인한다.
    args = (sample, m._model.config, m._model.tokenizer)
    m._helper.get_processor.cache_clear()
    fresh = m._helper.prepare_model_inputs(*args)["tokenized_data"]
    reused = m._helper.prepare_model_inputs(*args)["tokenized_data"]
    same = all(torch.equal(fresh[k], reused[k]) for k in fresh if torch.is_tensor(fresh[k]))
    assert same and fresh.keys() == reused.keys()
    print(f"cameras={label} 재사용 입력 동일: {same}")
    m.predict(inp)  # 첫 호출은 준비 시간이 섞이므로 버린다
    torch.cuda.reset_peak_memory_stats()
    ms = []
    for _ in range(6):
        s = time.perf_counter(); out = m.predict(inp); ms.append((time.perf_counter() - s) * 1e3)
    end = out.plan_positions[0, -1]
    assert np.isfinite(out.plan_positions).all() and out.plan_positions.shape[1] == 64
    rows.append((label, sorted(sample["camera_indices"].unique().tolist()), frames, statistics.median(ms),
                 torch.cuda.max_memory_allocated() / 2**30, [round(float(v), 1) for v in end[:2]], out.reasoning_text))
    del m, out; torch.cuda.empty_cache()
print("\n카메라 | ID | 프레임 | 총 지연 중앙값 ms | PyTorch VRAM 최고 GiB | 6.4초 뒤 위치 | 추론")
for r in rows: print(" | ".join(str(round(x, 2) if isinstance(x, float) else x) for x in r))
