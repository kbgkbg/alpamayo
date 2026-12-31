"""같은 씬을 여러 번 달린 결과의 흔들림(표준편차)과 구성 사이 차이를 비교한다. AlpaSim 컨테이너 안에서 실행한다.

사용법: repeat_variance.py <results 폴더> <실행 이름>...

'길 안' 값은 기록된 경로의 끝에 닿기 전까지만 본다. 그 뒤로는 비교할 정답 경로가 없고 렌더링도 깨지기 때문이다.
"""
import glob, itertools, re, statistics as st, sys
import polars as pl

root, names = sys.argv[1], sys.argv[2:]
EVENTS = ("collision_front", "collision_lateral", "collision_rear", "offroad", "wrong_lane")


def one(path):
    d = pl.read_parquet(path)
    t0 = d["timestamps_us"].min()
    d = d.with_columns(((pl.col("timestamps_us") - t0) / 1e6).cast(pl.Float64).alias("t"))
    s = lambda m: d.filter(pl.col("name") == m).sort("t")
    done = s("progress").filter(pl.col("values") >= 0.999)
    end = done["t"][0] if len(done) else None
    inside = lambda m: s(m).filter(pl.col("t") <= (end if end is not None else 1e9))["values"]
    dist = s("dist_traveled_m")
    ev = {m: round(y["t"][0], 1) for m in EVENTS if len(y := s(m).filter(pl.col("values") > 0))}
    return {
        "거리10초": dist.filter(pl.col("t") <= 10.0)["values"][-1],
        "거리20초": dist["values"][-1],
        "기록끝(초)": end,
        "옆최대_길안": inside("lateral_dist_to_gt_trajectory").max(),
        "옆최대_전체": s("lateral_dist_to_gt_trajectory")["values"].max(),
        "장애물최소_길안": inside("min_distance_to_obstacle_m").min(),
        "장애물최소_전체": s("min_distance_to_obstacle_m")["values"].min(),
    }, ev


def perm_p(a, b):
    """두 묶음을 섞어도 이만한 평균 차이가 나올 확률. 표본이 작아 정규분포를 가정하지 않는다."""
    pool, obs, hit, n = a + b, abs(st.mean(a) - st.mean(b)), 0, 0
    for idx in itertools.combinations(range(len(pool)), len(a)):
        x = [pool[i] for i in idx]
        y = [pool[i] for i in range(len(pool)) if i not in idx]
        hit += abs(st.mean(x) - st.mean(y)) >= obs - 1e-9
        n += 1
    return hit / n


data = {}
for n in names:
    rows = []
    print(f"\n## {n}")
    for f in sorted(glob.glob(f"{root}/{n}/run/rollouts/*/*/metrics.parquet")):
        r, ev = one(f)
        rows.append(r)
        print(" ", f.split("/")[-2][:8], " ".join(f"{k}={v:.2f}" if v is not None else f"{k}=미도달" for k, v in r.items()), "사건=", ev or "없음")
    log = open(f"{root}/{n}/console.log", errors="ignore").read()
    ms = sorted(float(x) for x in re.findall(r"edge_timing .*?model_ms=([\d.]+)", log))[:-1]
    if ms:
        print(f"  model_ms 중앙값={st.median(ms):.0f} p95={ms[int(.95 * len(ms))]:.0f} n={len(ms)}")
    data[n] = rows

keys = list(next(iter(data.values()))[0])
print("\n## 평균 ± 표준편차")
for k in keys:
    out = []
    for n in names:
        v = [r[k] for r in data[n] if r[k] is not None]
        out.append(f"{n}: {st.mean(v):.2f} ± {st.stdev(v):.2f} (n={len(v)})" if len(v) > 1 else f"{n}: {v}")
    print(f"  {k:10s} " + " | ".join(out))

print("\n## 구성 사이 차이가 우연으로 나올 확률 (순열 검정)")
for k in keys:
    for a, b in itertools.combinations(names, 2):
        x = [r[k] for r in data[a] if r[k] is not None]
        y = [r[k] for r in data[b] if r[k] is not None]
        if len(x) > 1 and len(y) > 1:
            print(f"  {k:10s} {a} vs {b}: 차이={st.mean(x) - st.mean(y):+.2f} p={perm_p(x, y):.2f}")
