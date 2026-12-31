"""주행 기록(rollout.asl)에서 차가 실제로 지나간 경로와 기록 경로를 뽑는다. AlpaSim 컨테이너 안에서 실행한다.

사용법: extract_paths.py <results 폴더> <실행 이름>...  > paths.json
"""
import asyncio, glob, json, sys
import numpy as np
from scipy.spatial.transform import Rotation as Rot
from alpasim_utils.logs import async_read_pb_log

root, names = sys.argv[1], sys.argv[2:]
v = lambda p: np.array([p.vec.x, p.vec.y, p.vec.z])
q = lambda p: Rot.from_quat([p.quat.x, p.quat.y, p.quat.z, p.quat.w])

async def read(f):
    ego, gt = {}, None
    async for m in async_read_pb_log(f):
        kind = m.WhichOneof("log_entry")
        if kind == "rollout_metadata":
            md = m.rollout_metadata
            # 차 위치는 상자 중심, 기록 경로는 센서 기준점이라 같은 점으로 맞춘다.
            off = v(md.transform_ego_coords_rig_to_aabb)
            gt = [(p.timestamp_us, *(q(p.pose).apply(off) + v(p.pose))[:2])
                  for p in md.ego_rig_recorded_ground_truth_trajectory.poses]
        elif kind == "actor_poses":
            for a in m.actor_poses.actor_poses:
                if a.actor_id == "EGO":
                    ego[m.actor_poses.timestamp_us] = tuple(v(a.actor_pose)[:2])
    return sorted((t, *p) for t, p in ego.items()), gt

out = {}
for n in names:
    for f in sorted(glob.glob(f"{root}/{n}/run/rollouts/*/*/rollout.asl")):
        ego, gt = asyncio.run(read(f))
        scene = f.split("/")[-3].split("@")[0][7:15]
        g = np.array(gt); e = np.array(ego)
        start = np.hypot(*(e[0, 1:] - [np.interp(e[0, 0], g[:, 0], g[:, i]) for i in (1, 2)]))
        print(f"{n} {scene} 점 {len(ego)}개, 출발점 오차 {start:.2f}m", file=sys.stderr)
        out.setdefault(scene, {"gt": gt})[n] = ego
json.dump(out, sys.stdout)
