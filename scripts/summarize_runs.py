"""실행 폴더들의 지표, 추론 시간, VRAM을 한 표로 모은다. AlpaSim 컨테이너 안에서 실행한다.

사용법: summarize_runs.py <results 폴더> <실행 이름>...
"""
import glob, re, statistics as st, sys
import polars as pl

root, names = sys.argv[1], sys.argv[2:]
for n in names:
    meta = open(f"{root}/{n}/meta.txt").read()
    get = lambda k: (re.search(rf"^{k}: (.*)$", meta, re.M) or [None, "?"])[1]
    log = open(f"{root}/{n}/console.log", errors="ignore").read()
    ms = [float(x) for x in re.findall(r"edge_timing .*?model_ms=([\d.]+)", log)][1:]
    prep = [float(x) for x in re.findall(r"edge_timing .*?prepare_ms=([\d.]+)", log)][1:]
    print(f"\n## {n}  exit={get('exit_code')} wall={get('wall_seconds')}s vram={get('vram_peak_mib')}MiB")
    if ms:
        s = sorted(ms)
        print(f"  model_ms median={st.median(ms):.0f} p95={s[int(.95*len(s))]:.0f} n={len(ms)} | prepare_ms median={st.median(prep):.0f}")
    for f in sorted(glob.glob(f"{root}/{n}/run/rollouts/*/*/metrics.parquet")):
        d = pl.read_parquet(f); t0 = d["timestamps_us"].min()
        g = lambda m: d.filter(pl.col("name") == m).sort("timestamps_us")
        val = lambda m, how: round(float(getattr(g(m)["values"], how)()), 2)
        dist = g("dist_traveled_m")["values"].to_list()
        prog = g("progress"); done = prog.filter(pl.col("values") >= 0.999)
        t_done = round((done["timestamps_us"][0] - t0) / 1e6, 1) if len(done) else None
        ev = {m: round((y["timestamps_us"][0] - t0) / 1e6, 1) for m in
              ("collision_front", "collision_lateral", "collision_rear", "offroad", "wrong_lane")
              if len(y := g(m).filter(pl.col("values") > 0))}
        print(f"  dist={dist[-1]:.1f}m progress={val('progress','max')} 기록끝도달={t_done}s "
              f"lateral_max={val('lateral_dist_to_gt_trajectory','max')}m "
              f"min_obstacle={val('min_distance_to_obstacle_m','min')}m 사건={ev or '없음'}")
        print("  2초마다 거리:", [round(x, 1) for x in dist[::20]])
