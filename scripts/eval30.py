"""평가 씬 30개의 결과를 유형별로 세고 그림을 만든다.

사용법: eval30.py <export 폴더> <events.csv> [그림 출력 폴더]
실패는 "도로 이탈 또는 충돌"로 센다. 회전 각도나 옆 거리로 재는 made_it()은 여기 쓰지 않는다.
도로 밖으로 나가도 방향만 맞으면 성공이 되고, 느려서 회전까지 못 간 주행이 실패가 되기 때문이다.
"""
import csv, glob, math, os, sys
from figlib import *

root, events = sys.argv[1:3]; out = sys.argv[3] if len(sys.argv) > 3 else None
RUNS = ("6cam", "3cam", "1cam"); here = os.path.dirname(os.path.abspath(__file__))
EN = {"좌회전": "Left turn", "우회전": "Right turn", "차선 변경": "Lane change", "정지": "Stop", "직진": "Straight"}
SC = [(r["clip_id"][:8], r["category"]) for r in csv.DictReader(open(f"{here}/../scenes/eval_30.csv"))]
EV = {(r["run"].split("_")[1], r["scene"]): r for r in csv.DictReader(open(events))}
BLACK = ("3b", "1b"); ALL = RUNS + BLACK * all((b, SC[0][0]) in EV for b in BLACK)   # 검은 화면 구성은 결과가 있을 때만 넣는다
assert len(EV) == len(ALL) * len(SC), f"주행 {len(EV)}개"
KO = {"6cam": "6대", "3cam": "3대", "1cam": "1대", "3b": "3대 + 검은 화면", "1b": "1대 + 검은 화면"}
D = lambda run, s: load_dir(glob.glob(f"{root}/eval30_{run}_[abc]/{s}")[0])
t_road = lambda c, s: float(EV[c, s]["offroad"] or "inf")
t_hit = lambda c, s: min(float(EV[c, s][k] or "inf") for k in ("front", "lateral", "rear"))
t_fail = lambda c, s: min(t_road(c, s), t_hit(c, s))

def t_cross(c, s):   # 차 중심이 도로 경계선을 처음 넘은 시각. offroad 지표는 차 일부만 닿아도 켜져서 더 엄격한 기준을 같이 본다
    d = D(c, s); p = d["ego"][:, :2]; side = lambda a, b, q: (b[..., 0] - a[..., 0]) * (q[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (q[..., 0] - a[..., 0])
    E = [np.array(e) for e in d["map"].get("road_edge", [])]; a, b = np.vstack([e[:-1] for e in E]), np.vstack([e[1:] for e in E])
    for i in range(len(p) - 1):
        u, v = p[i], p[i + 1]
        if ((side(a, b, u) * side(a, b, v) < 0) & (side(u, v, a) * side(u, v, b) < 0)).any(): return d["frames"][i + 1]["t"]
    return float("inf")

MEASURES = {"도로 이탈": lambda c, s: t_road(c, s) < 99, "충돌": lambda c, s: t_hit(c, s) < 99, "도로 이탈 또는 충돌": lambda c, s: t_fail(c, s) < 99,
            "차 중심이 도로 경계를 넘음": lambda c, s: t_cross(c, s) < 99, "중심이 경계를 넘음 또는 충돌": lambda c, s: min(t_cross(c, s), t_hit(c, s)) < 99, "경로에서 4m 이탈": lambda c, s: D(c, s)["off"] is not None}

def mcnemar(b, c):   # 짝지은 씬에서 한쪽만 실패한 횟수로 계산하는 정확 검정
    n = b + c; return min(1, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n) if n else 1

def table():
    head = lambda first: f"| {first} | " + " | ".join(KO[c] for c in ALL) + " |\n|" + "---|" * (len(ALL) + 1)
    pairs = [("6cam", "3cam"), ("6cam", "1cam"), ("3cam", "1cam")] + [("3cam", "3b"), ("1cam", "1b"), ("6cam", "3b"), ("6cam", "1b"), ("3b", "1b")] * (len(ALL) > 3)
    for m, f in MEASURES.items():
        print(f"\n### {m}\n\n" + head("유형"))
        for k in [*EN, "전체"]:
            ss = [s for s, c in SC if k in (c, "전체")]; print(f"| {k} | " + " | ".join(f"{sum(f(c, s) for s in ss)}/{len(ss)}" for c in ALL) + " |")
        print()
        for a, b in pairs:
            x, y = sum(f(a, s) and not f(b, s) for s, _ in SC), sum(f(b, s) and not f(a, s) for s, _ in SC); print(f"- {KO[a]}만 {x}, {KO[b]}만 {y}, p={mcnemar(x, y):.2g}")
    print("\n### 씬별 결과\n\n| # | 씬 " + head("유형").replace("|---|", "|---|---|---|", 1))
    def cell(c, s):
        e = EV[c, s]; p = [f"이탈 {e['offroad']}"] * bool(e["offroad"]) + [f"충돌 {t_hit(c, s):.1f}"] * (t_hit(c, s) < 99); return ", ".join(p) or "없음"
    for i, (s, k) in enumerate(SC): print(f"| {i + 1} | {s} | {k} | " + " | ".join(cell(c, s) for c in ALL) + " |")

def chart():
    W, H, t, b, g = 1180, 440, 104, 58, 50; l = 64; pw = (W - l - 20 - g) / 2; im = Image.new("RGB", (W * SS, H * SS), "white"); o = ImageDraw.Draw(im)
    F = lambda z, wt="Regular": font(z * SS, wt); Y = lambda v: (H - b - v * (H - t - b)) * SS; x = 20
    for r in RUNS:
        o.rounded_rectangle([x * SS, 14 * SS, (x + 14) * SS, 28 * SS], 3 * SS, fill=COLOR[r]); o.text(((x + 22) * SS, 21 * SS), NAME[r], font=F(17), fill=INK, anchor="lm"); x += 22 + o.textlength(NAME[r], font=F(17)) / SS + 28
    for p, (title, m) in enumerate((("Touched or crossed the road edge", "도로 이탈"), ("Collided", "충돌"))):
        x0 = l + p * (pw + g); o.text((x0 * SS, 56 * SS), title, font=F(20, "SemiBold"), fill=INK, anchor="lm"); f = MEASURES[m]
        for v in (0, .5, 1):
            o.line([x0 * SS, Y(v), (x0 + pw) * SS, Y(v)], fill=LINE, width=SS)
            if p == 0: o.text(((x0 - 8) * SS, Y(v)), f"{v:.0%}", font=F(15), fill=SUB, anchor="rm")
        for i, (k, n) in enumerate(EN.items()):
            ss = [s for s, c in SC if c == k]; cx = x0 + (i + .5) * pw / 5; o.text((cx * SS, (H - b + 12) * SS), n, font=F(16), fill=INK, anchor="ma"); o.text((cx * SS, (H - b + 34) * SS), f"{len(ss)} scenes", font=F(13), fill=SUB, anchor="ma")
            for j, r in enumerate(RUNS):
                c = sum(f(r, s) for s in ss); bx = cx + (j - 1) * 28; y = Y(c / len(ss))
                if c: o.rounded_rectangle([(bx - 13) * SS, y, (bx + 13) * SS, Y(0)], 4 * SS, fill=COLOR[r], corners=(True, True, False, False))
                o.text((bx * SS, y - 4 * SS), str(c), font=F(15, "SemiBold"), fill=INK if c else SUB, anchor="mb")
    im.resize((W, H), Image.LANCZOS).save(f"{out}/eval30_failures.png")

def cross(o, q, col, r=6):
    for w, c in ((6, "white"), (3, col)):
        for a in (1, -1): o.line([q[0] - r, q[1] - r * a, q[0] + r, q[1] + r * a], fill=c, width=w)

def legend(o, x, y, size=19, mark=True, runs=RUNS):
    for col, txt, wd in [((176, 183, 192), "Recorded route", 9)] + [(COLOR[r], NAME[r] + " frames" * (r in BLACK), 4) for r in runs]:
        o.line([x, y, x + 34, y], fill=col, width=wd); o.text((x + 44, y), txt, font=font(size), fill=INK, anchor="lm"); x += 44 + o.textlength(txt, font=font(size)) + 34
    if mark: cross(o, (x + 7, y), BAD); o.text((x + 24, y), "First time touching the road edge or colliding", font=font(size), fill=INK, anchor="lm")

def at(d, t): return int(np.argmin([abs(f["t"] - t) for f in d["frames"]]))

def small_map(s, w, h, near=None, runs=RUNS):
    """세 구성의 경로가 모두 들어오는 지도. near를 주면 그 시각의 3대 위치 둘레만 크게 본다."""
    ds = {r: D(r, s) for r in runs}; d = ds["6cam"]; g = np.array(d["gt"]); q = g[np.hypot(*(g - g[0]).T) > 4][0] - g[0]; yaw = np.arctan2(q[1], q[0]); cs, sn = np.cos(yaw), np.sin(yaw)
    P = np.vstack([g] + [x["ego"][:, :2] for x in ds.values()]); uv = np.stack([P @ [sn, -cs], P @ [cs, sn]], 1); lo, hi = uv.min(0), uv.max(0); mid = (lo + hi) / 2; span = max(hi[1] - lo[1], (hi[0] - lo[0]) * h / w) * 1.1 + 8
    if near is not None: c = ds["3cam"]["ego"][at(ds["3cam"], near)]; center, yaw, span = c[:2] + 6 * np.array([cs, sn]), yaw, 84
    else: center = mid[0] * np.array([sn, -cs]) + mid[1] * np.array([cs, sn])
    m, proj = bev(d, w, h, center, yaw, span, trails=[(ds[r]["ego"][:, :2], COLOR[r], 3) for r in reversed(runs)]); o = ImageDraw.Draw(m)
    for r in runs if near is None else ():
        if t_fail(r, s) < 99: cross(o, proj(ds[r]["ego"][at(ds[r], t_fail(r, s)), :2])[0], BAD)
    L = next(v for v in (100, 50, 20, 10, 5, 2) if v * h / span < w * .45); px = L * h / span
    o.line([10, h - 10, 10 + px, h - 10], fill=INK, width=3); o.text((10 + px / 2, h - 15), f"{L} m", font=font(13), fill=INK, anchor="ms"); o.rectangle([0, 0, w - 1, h - 1], outline=LINE); return m

def all_paths(runs=RUNS, name="eval30_paths"):
    w, h, g, x0, y0 = 232, 250, 8, 150, 16; im = Image.new("RGB", (x0 + 7 * (w + g) - g + 16, y0 + 5 * (h + g) + 40), "white"); o = ImageDraw.Draw(im)
    for r, (k, n) in enumerate(EN.items()):
        y = y0 + r * (h + g); o.text((16, y + 16), n, font=font(20, "SemiBold"), fill=INK, anchor="lm")
        for i, s in enumerate([s for s, c in SC if c == k]): im.paste(small_map(s, w, h, runs=runs), (x0 + i * (w + g), y))
    legend(o, x0, im.height - 24, runs=runs); im.save(f"{out}/{name}.png")

def straight():
    """곧은 길에서 무너진 세 씬을 같은 시각의 화면으로 비교한다."""
    P = [("6ab146ad", 16, "City road"), ("b867a504", 9.3, "Highway"), ("d08a71c4", 8.2, "Residential street")]
    w, h, g, x0, y0, mw = 430, 236, 10, 150, 44, 250; im = Image.new("RGB", (x0 + 3 * (w + g) + mw + 20, y0 + 3 * (h + g) + 40), "white"); o = ImageDraw.Draw(im)
    for i, r in enumerate(RUNS): dot(o, x0 + i * (w + g) + 8, y0 - 20, COLOR[r], 7); o.text((x0 + i * (w + g) + 22, y0 - 20), NAME[r], font=font(21, "SemiBold"), fill=INK, anchor="lm")
    for k, (s, t, n) in enumerate(P):
        y = y0 + k * (h + g)
        for j, part in enumerate(wrap(o, n, font(20, "SemiBold"), x0 - 30)): o.text((16, y + 16 + j * 25), part, font=font(20, "SemiBold"), fill=INK, anchor="lm")
        o.text((16, y + h - 14), f"t = {t:.0f} s", font=font(18), fill=SUB, anchor="lm")
        for i, r in enumerate(RUNS): d = D(r, s); im.paste(camera(d, frame_at(d, t), COLOR[r], w, h), (x0 + i * (w + g), y))
        im.paste(small_map(s, mw, h, near=t), (x0 + 3 * (w + g), y))
    legend(o, x0, im.height - 22, mark=False); im.save(f"{out}/eval30_straight.jpg", quality=91)

def black_chart():
    """그냥 뺀 것(채운 막대)과 검은 화면으로 채운 것(테두리 막대)을 나란히 놓는다."""
    W, H, t, b, l = 1180, 440, 104, 58, 64; im = Image.new("RGB", (W * SS, H * SS), "white"); o = ImageDraw.Draw(im); pw = W - l - 20
    F = lambda z, wt="Regular": font(z * SS, wt); Y = lambda v: (H - b - v * (H - t - b)) * SS; f = MEASURES["도로 이탈 또는 충돌"]; x = 20; runs = ("6cam", "3cam", "3b", "1cam", "1b")
    style = lambda r: dict(fill=(255, 255, 255) if r in BLACK else COLOR[r], outline=COLOR[r], width=3 * SS)
    label = {"6cam": "6 cameras", "3cam": "3 cameras, others removed", "3b": "3 cameras, others black", "1cam": "1 camera, others removed", "1b": "1 camera, others black"}
    for r in runs:
        o.rounded_rectangle([x * SS, 14 * SS, (x + 14) * SS, 28 * SS], 3 * SS, **style(r)); o.text(((x + 21) * SS, 21 * SS), label[r], font=F(16), fill=INK, anchor="lm"); x += 21 + o.textlength(label[r], font=F(16)) / SS + 22
    o.text((l * SS, 62 * SS), "Scenes where the car left the road or collided", font=F(20, "SemiBold"), fill=INK, anchor="lm")
    for v in (0, .5, 1): o.line([l * SS, Y(v), (l + pw) * SS, Y(v)], fill=LINE, width=SS); o.text(((l - 8) * SS, Y(v)), f"{v:.0%}", font=F(15), fill=SUB, anchor="rm")
    for i, (k, n) in enumerate([*EN.items(), ("전체", "All scenes")]):
        ss = [s for s, c in SC if k in (c, "전체")]; cx = l + (i + .5) * pw / 6; o.text((cx * SS, (H - b + 12) * SS), n, font=F(16, "SemiBold" if k == "전체" else "Regular"), fill=INK, anchor="ma"); o.text((cx * SS, (H - b + 34) * SS), f"{len(ss)} scenes", font=F(13), fill=SUB, anchor="ma")
        for j, r in enumerate(runs):
            c = sum(f(r, s) for s in ss); bx = cx + (j - 2) * 29; y = Y(c / len(ss))
            if c: o.rounded_rectangle([(bx - 13) * SS, y, (bx + 13) * SS, Y(0)], 4 * SS, corners=(True, True, False, False), **style(r))
            o.text((bx * SS, y - 4 * SS), str(c), font=F(15, "SemiBold"), fill=INK if c else SUB, anchor="mb")
    im.resize((W, H), Image.LANCZOS).save(f"{out}/eval30_black.png")

table()
if out:
    chart(); all_paths(); straight()
    if len(ALL) > 3: black_chart(); all_paths(("6cam", *BLACK), "eval30_black_paths")
