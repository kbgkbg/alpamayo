"""주행마다 도로 이탈, 충돌, 4m 경로 이탈의 첫 시각과 진행률을 CSV로 뽑는다. AlpaSim 컨테이너 안에서 실행한다.

사용법: export_events.py <results 폴더> <실행 이름>...   (표준 출력으로 CSV)
공식 채점은 경로에서 4m 벗어난 뒤를 버린다. 여기서는 버리지 않고 주행 전체를 본다.
"""
import glob, sys
import polars as pl

root, names = sys.argv[1], sys.argv[2:]
KEYS = ("offroad", "collision_front", "collision_lateral", "collision_rear")
print("run,scene,offroad,front,lateral,rear,progress,dist_m")
for n in names:
    for f in sorted(glob.glob(f"{root}/{n}/run/rollouts/*/*/metrics.parquet")):
        d = pl.read_parquet(f); t0 = d["timestamps_us"].min(); row = []
        for k in KEYS:
            h = d.filter((pl.col("name") == k) & (pl.col("values") > 0))["timestamps_us"]
            row.append(f"{(h.min() - t0) / 1e6:.1f}" if len(h) else "")
        g = lambda m: d.filter(pl.col("name") == m)["values"].max()
        print(n, f.split("/")[-3].split("@")[0][7:15], *row, f"{g('progress'):.3f}", f"{g('dist_traveled_m'):.1f}", sep=",")
