"""씬별로 카메라 구성의 결과를 나란히 보여준다. AlpaSim 컨테이너 안에서 실행한다.

사용법: compare_scenes.py <results 폴더> <실행 이름>...
"""
import glob, sys
import polars as pl

root, names = sys.argv[1], sys.argv[2:]
EVENTS = ("collision_front", "collision_lateral", "collision_rear", "offroad", "wrong_lane", "left_corridor_laterally", "img_is_black")
out = {}
for n in names:
    for f in glob.glob(f"{root}/{n}/run/rollouts/*/*/metrics.parquet"):
        d = pl.read_parquet(f)
        t0 = d["timestamps_us"].min()
        d = d.with_columns(((pl.col("timestamps_us") - t0) / 1e6).cast(pl.Float64).alias("t"))
        s = lambda m, d=d: d.filter(pl.col("name") == m).sort("t")
        out.setdefault(f.split("/")[-3].split("@")[0][7:15], []).append((n, f.split("/")[-2][:8], s))
for scene, rows in sorted(out.items()):
    print(f"\n### {scene}  기록 주행거리={rows[0][2]('gt_dist_traveled_m')['values'][0]:.1f}m")
    for n, rid, s in rows:
        dist, off = s("dist_traveled_m")["values"].to_list(), s("dist_to_gt_trajectory")
        cut = off.filter(pl.col("values") >= 4)["t"]
        done = s("progress").filter(pl.col("values") >= 0.999)["t"]
        ob = s("min_distance_to_obstacle_m"); i = ob["values"].arg_min()
        ev = {m: (round(y["t"][0], 1), len(y)) for m in EVENTS if len(y := s(m).filter(pl.col("values") > 0))}
        print(f"  {n} {rid} dist={dist[-1]:.1f} progress={s('progress')['values'].max():.2f} "
              f"끝도달={round(done[0],1) if len(done) else None} 4m이탈={round(cut[0],1) if len(cut) else None} "
              f"옆최대={s('lateral_dist_to_gt_trajectory')['values'].max():.2f} "
              f"장애물최소={ob['values'][i]:.2f}@{ob['t'][i]:.1f}s 사건(시각,지속틱)={ev or '없음'} 길이={s('progress')['t'].max():.1f}s")
        print("     거리/2초:", [round(x, 1) for x in dist[::20]])
        print("     옆/2초:  ", [round(x, 1) for x in s('lateral_dist_to_gt_trajectory')['values'].to_list()[::20]])
