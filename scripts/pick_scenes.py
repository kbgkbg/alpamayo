"""평가할 씬 30개를 유형별로 뽑는다. 모델 결과는 보지 않고 라벨과 공식 안내문만 쓴다. 같은 시드면 항상 같은 목록이 나온다.

사용법: pick_scenes.py > scenes/eval_30.csv
"""
import csv, glob, json, os, random, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "external")
SUITES, RULES = f"{ROOT}/alpasim/data/scenes/scene_suites", f"{ROOT}/alpasim/data/scenario_rules/annotations"
QUOTA = {"좌회전": 5, "우회전": 5, "차선 변경": 6, "정지": 7, "직진": 7}
suite = lambda n: {r["clip_id"][7:]: r["uuid"] for r in csv.DictReader(open(f"{SUITES}/{n}.csv"))}

ev, val = suite("public_2601_eval_filtered"), suite("curated_val")
used = {r["clip_id"] for r in csv.DictReader(open(f"{ROOT}/../scenes/side_view_4.csv"))}   # 결과를 이미 본 씬
rules = {f[:-5] for f in os.listdir(RULES)}
label = {p.split("/")[-2]: json.load(open(p)) for p in glob.glob(f"{ROOT}/labels/**/labels.json", recursive=True)}
nav = {}
for p in glob.glob(f"{ROOT}/nav_v5_anonymized/*.json"): nav.update(json.load(open(p)))

def kind(c):
    b = set(label[c]["behavior"]); end = nav[c]["cumulative_distances_m"][-1]
    turns = {i["maneuver"] for i in nav[c]["instructions"] if 5 < i["cumulative_distance_m"] < end - 5}   # 기록 안에서 도는 것만
    for name, l, m in (("좌회전", "left_turn", "TURN_LEFT"), ("우회전", "right_turn", "TURN_RIGHT")):
        if l in b and m in turns: return name
    if b & {"left_turn", "right_turn"} or any(t.startswith(("TURN", "U_TURN", "ROUNDABOUT")) for t in turns): return None   # 라벨과 안내문이 어긋나면 뺀다
    if b & {"left_lane_change", "right_lane_change"}: return "차선 변경"
    if "stop" in b: return "정지"
    return "직진" if b == {"driving_straight"} else None

pool = {}
for c in sorted(ev):
    if c in val and c in label and c in nav and c not in used and ev[c] not in rules and c not in rules:
        pool.setdefault(kind(c), []).append(c)
print({k: len(v) for k, v in pool.items()}, file=sys.stderr)
w = csv.writer(sys.stdout, lineterminator="\n"); w.writerow(["clip_id", "uuid", "category", "labels"])
rng = random.Random(20270101)
for k, n in QUOTA.items():
    for c in sorted(rng.sample(pool[k], min(n, len(pool[k])))):
        l = label[c]; w.writerow([c, ev[c], k, " ".join(l["behavior"] + l["layout"] + l["road_types"] + [f"traffic_{t}" for t in l["traffic_density"]] + (["vrus"] if l["vrus"] else []))])
