"""검은 화면 모드의 모델 입력이 6대 입력과 '검게 칠한 프레임'만 다른지 확인한다. 컨테이너 안에서 실행한다."""
from types import SimpleNamespace
import numpy as np, torch
from alpasim_driver.models.alpamayo2_edge_model import Alpamayo2EdgeModel as Edge
from alpasim_driver.models.base import DriveCommand, PredictionInput
from alpasim_driver.schema import ModelConfig
from alpasim_grpc.v0.common_pb2 import Pose, PoseAtTime, Quat, Vec3

W, L, R = "camera_front_wide_120fov", "camera_cross_left_120fov", "camera_cross_right_120fov"
rng = np.random.default_rng(0)
times = range(1_000_000, 3_000_001, 100_000)
img = {c: rng.integers(40, 256, (1080, 1900, 3), np.uint8) for c in Edge.CAMERA_IDS}
inp = PredictionInput(
    camera_images={c: [(t, img[c]) for t in times] for c in Edge.CAMERA_IDS},
    ego_pose_history=[PoseAtTime(timestamp_us=t, pose=Pose(vec=Vec3(x=5 * t / 1e6), quat=Quat(w=1.0))) for t in times],
    navigation=SimpleNamespace(instruction_text="Turn right in 30m"), command=DriveCommand.RIGHT,
    speed=5.0, acceleration=0.0, inference_seed=0, previous_plan=None, route=None)
cfg = ModelConfig(model_type="alpamayo2_edge", checkpoint_path="nvidia/Alpamayo2-Edge", device="cuda")
m = Edge.from_config(cfg, torch.device("cuda"), list(Edge.CAMERA_IDS), 21, 10)

def flat(d, p=""):
    for k, v in d.items():
        if isinstance(v, dict): yield from flat(v, f"{p}{k}.")
        else: yield p + k, v
def prep():
    s = m._prepare_sample(inp, 3_000_000)["sample"]
    return s, dict(flat(m._helper.prepare_model_inputs(s, m._model.config, m._model.tokenizer)))

ref_s, ref = prep()
for label, keep in (("3b", {W, L, R}), ("1b", {W})):
    m._blackout = frozenset(Edge.CAMERA_IDS) - keep
    s, x = prep()
    black = s["image_frames"].flatten(1).amax(1) == 0
    want = torch.tensor([c not in keep for c in m._camera_ids for _ in m._offsets_us(c)])
    assert torch.equal(black, want) and torch.equal(s["image_frames"][~black], ref_s["image_frames"][~black])
    assert x.keys() == ref.keys()
    diff = []
    for k in ref:
        if torch.is_tensor(ref[k]):
            assert ref[k].shape == x[k].shape and ref[k].dtype == x[k].dtype, k
            if not torch.equal(ref[k], x[k]): diff.append(k)
    print(f"{label}: 프레임 {len(want)}개 중 검정 {int(black.sum())}개, 모델 입력에서 달라진 항목: {diff}, "
          f"토큰 수 {x['tokenized_data.input_ids'].shape[-1]} (6대 {ref['tokenized_data.input_ids'].shape[-1]})")
    out = m.predict(inp)
    assert np.isfinite(out.plan_positions).all()
    print("   추론 통과:", out.reasoning_text)
