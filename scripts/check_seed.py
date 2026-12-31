"""force_determinism을 켜면 같은 시드가 같은 결과를, 다른 시드가 다른 결과를 내는지 확인한다. 컨테이너 안에서 실행한다."""
import dataclasses, sys, time
from types import SimpleNamespace
import numpy as np, torch
from alpasim_driver.models.alpamayo2_edge_model import Alpamayo2EdgeModel as Edge
from alpasim_driver.models.base import DriveCommand, PredictionInput
from alpasim_driver.schema import ModelConfig
from alpasim_grpc.v0.common_pb2 import Pose, PoseAtTime, Quat, Vec3

W, L, R = "camera_front_wide_120fov", "camera_cross_left_120fov", "camera_cross_right_120fov"
rng = np.random.default_rng(0); times = range(1_000_000, 3_000_001, 100_000)
yy, xx = np.mgrid[:1080, :1920]
img = {c: np.stack([(xx * (i + 1) // 9) % 256, (yy // 5) % 256, np.where(yy > 600, 90, 170)], -1).astype(np.uint8) for i, c in enumerate(Edge.CAMERA_IDS)}
def make(cams, seed): return PredictionInput(
    camera_images={c: [(t, img[c]) for t in times] for c in cams},
    ego_pose_history=[PoseAtTime(timestamp_us=t, pose=Pose(vec=Vec3(x=8 * t / 1e6), quat=Quat(w=1.0))) for t in times],
    navigation=SimpleNamespace(instruction_text="Turn right in 30m"), command=DriveCommand.RIGHT,
    speed=8.0, acceleration=0.0, inference_seed=seed, previous_plan=None, route=None)
for label, cams, black in (("6", list(Edge.CAMERA_IDS), []), ("3", [L, W, R], []), ("1b", list(Edge.CAMERA_IDS), [c for c in Edge.CAMERA_IDS if c != W])):
    m = Edge.from_config(ModelConfig(model_type="alpamayo2_edge", checkpoint_path="nvidia/Alpamayo2-Edge", device="cuda",
                                     force_determinism=True, blackout_cameras=black), torch.device("cuda"), cams, 21, 10)
    a = m.predict(make(cams, 100007)); s = time.perf_counter(); b = m.predict(make(cams, 100007)); ms = (time.perf_counter() - s) * 1e3
    c = m.predict(make(cams, 200007))
    same = np.array_equal(a.plan_positions, b.plan_positions) and a.reasoning_text == b.reasoning_text
    print(f"{label}: 같은 시드 동일={same}, 다른 시드 최대 차이={np.abs(a.plan_positions - c.plan_positions).max():.3f}m, {ms:.0f}ms", flush=True)
    assert same and not np.array_equal(a.plan_positions, c.plan_positions)
    del m; torch.cuda.empty_cache()
