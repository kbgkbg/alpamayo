"""반복 주행을 씬과 구성별로 센다: 기록대로 돌았는지, 충돌했는지. 사용법: judge_repeats.py <export 폴더>"""
import sys
from figlib import *

root = sys.argv[1]
SCENES = {"ce161092": "좌회전", "a174faed": "우회전", "0b54c8d4": "정지 후 우회전", "6250146a": "차선 변경"}
RUNS = ("6cam", "3cam", "3b", "1cam", "1b")
print("| 씬 | " + " | ".join(RUNS) + " |\n|" + "---|" * 6)
for scene, title in SCENES.items():
    cells = []
    for run in RUNS:
        ds = [load(root, run, scene, t) for t in tags(root, run)]
        cells.append(f"성공 {sum(map(made_it, ds))}/{len(ds)}, 충돌 {sum(bool(d['hit']) for d in ds)}/{len(ds)}")
    print(f"| {title} | " + " | ".join(cells) + " |")
for scene, title in SCENES.items():
    for run in RUNS:
        for t in tags(root, run):
            d = load(root, run, scene, t); print(title, run, t, "성공" if made_it(d) else "실패", "4m이탈", d["off"], "끝", d["done"], "충돌", d["hit"] or "없음")
