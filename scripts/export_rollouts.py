"""주행 기록(rollout.asl)에서 그림 재료를 뽑는다. AlpaSim 컨테이너 안에서 실행한다.

글자가 얹히지 않은 원본 전방 화면, 그 위에 투영한 모델 경로, 추론 글, 지도, 주변 차, 실제 경로를 저장한다.
사용법: export_rollouts.py <results 폴더> <출력 폴더> <실행 이름>...
"""
import asyncio, glob, json, os, pathlib, sys
import numpy as np, polars as pl, shapely
from omegaconf import OmegaConf
from alpasim_utils.artifact import Artifact
from eval.asl_loader import load_scenario_eval_input_from_asl
from eval.data import CameraProjector, SimulationResult
from eval.metadata import get_metadata
from eval.schema import EvalConfig
from eval.video_data import ShapelyMap

CAM = "camera_front_wide_120fov"
root, out, names = sys.argv[1], sys.argv[2], sys.argv[3:]
r = lambda a, n=2: np.round(np.asarray(a, float), n).tolist()
artifacts = Artifact.discover_from_glob("/usdz/*.usdz")
for name in names:
    run = f"{root}/{name}/run"
    cfg = OmegaConf.merge(EvalConfig, OmegaConf.load(f"{run}/eval-config.yaml"))
    meta = get_metadata(pathlib.Path(run))
    for asl in sorted(glob.glob(f"{run}/rollouts/*/*/rollout.asl")):
        scene = asl.split("/")[-3].split("@")[0][7:15]
        si = asyncio.run(load_scenario_eval_input_from_asl(asl, cfg, artifacts, meta))
        s = SimulationResult.from_scenario_input(si, cfg)
        d = f"{out}/{name}/{scene}"; os.makedirs(d, exist_ok=True)
        ts, ego, offset = s.timestamps_us, s.actor_trajectories["EGO"], s.ego_coords_rig_to_aabb_center
        cam, cal = s.cameras.camera_by_logical_id[CAM], s.cameras.calibrations_by_logical_id[CAM]
        proj, frames = None, []
        for i, t in enumerate(map(int, ts)):
            pose = ego.interpolate_pose(t)
            f = {"t": round((t - int(ts[0])) / 1e6, 2), "ego": r([*pose.vec3[:2], pose.yaw()], 3)}
            k = int(np.searchsorted(cam.timestamps_us, t))
            if i % 2 == 0 and k < len(cam.timestamps_us):
                img = cam.image_at_time(t)
                proj = proj or CameraProjector(cal, img.size)
                f["img"] = f"{i:03d}.jpg"; open(f"{d}/{f['img']}", "wb").write(cam.images_bytes_list[k])
                resp = s.driver_responses.get_driver_response_for_time(t, fallback="previous")
                if resp is not None:
                    f["text"], sel = resp.reasoning_text, resp.selected_trajectory
                    f["plan"] = r(sel.positions[:, :2])
                    # 저장된 경로는 차 상자 중심 기준이다. 센서 기준점으로 되돌린 뒤 바닥 높이의 띠를 화면에 투영한다.
                    rig = sel.transform(offset.inverse(), is_relative=True).transform((pose @ offset.inverse()).inverse(), is_relative=False)
                    p = np.asarray(rig.positions[:, :3], float); p = p[p[:, 0] > -1]
                    if len(p) > 2 and np.hypot(*(p[-1] - p[0])[:2]) > 1:
                        g = np.gradient(p[:, :2], axis=0); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)
                        n = np.stack([-g[:, 1], g[:, 0], 0 * g[:, 0]], 1) * 0.9
                        (a, ma), (b, mb) = proj.project_points(p + n), proj.project_points(p - n)
                        A, B = np.full((len(p), 2), np.nan), np.full((len(p), 2), np.nan); A[ma], B[mb] = a, b
                        ok = ma & mb; f["ribbon"] = [r(A[ok], 1), r(B[ok], 1)]
                f["cars"] = []
                for aid, tr in s.actor_trajectories.items():
                    if aid == "EGO" or not (tr.timestamps_us[0] <= t <= tr.timestamps_us[-1]): continue
                    c = np.asarray(tr.get_polygon_at_time(t).exterior.coords)
                    if np.hypot(*(c.mean(0)[:2] - pose.vec3[:2])) < 60: f["cars"].append(r(c[:, :2]))
            frames.append(f)
        mp = {}
        for l in ShapelyMap.from_vec_map(s.vec_map).renderable_linestrings:
            mp.setdefault(l.name, []).append(r(np.asarray(l.linestring.coords)[:, :2]))
        # 종류별 첫 충돌 시각(초). 공식 채점이 버리는 경로 이탈 뒤의 충돌도 넣는다.
        m = pl.read_parquet(asl.replace("rollout.asl", "metrics.parquet")); hit = {}
        for k in ("collision_front", "collision_lateral", "collision_rear"):
            h = m.filter((pl.col("name") == k) & (pl.col("values") > 0))["timestamps_us"]
            if len(h): hit[k[10:]] = round((h.min() - m["timestamps_us"].min()) / 1e6, 2)
        size = [ego.raabb.size_x, ego.raabb.size_y] if hasattr(ego.raabb, "size_x") else None
        json.dump({"frames": frames, "map": mp, "gt": r(s.ego_recorded_ground_truth_trajectory.positions[:, :2]), "size": size, "hit": hit}, open(f"{d}/data.json", "w"))
        print(name, scene, len(frames), {k: len(v) for k, v in mp.items()}, size, flush=True)
