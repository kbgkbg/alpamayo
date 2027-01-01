"""그림 공통 도구. export_rollouts.py가 뽑은 원본 화면과 지도로 캡처 화면과 위에서 본 지도를 그린다."""
import glob, json
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont

COLOR = {"6cam": (37, 125, 224), "3cam": (244, 114, 48), "1cam": (0, 184, 148)}
COLOR |= {"3b": COLOR["3cam"], "1b": COLOR["1cam"]}   # b: 뺀 카메라 자리를 검은 화면으로 채운 구성
NAME = {"6cam": "6 cameras", "3cam": "3 cameras", "1cam": "1 camera", "3b": "3 cameras + black", "1b": "1 camera + black"}
INK, SUB, LINE = (28, 32, 38), (105, 112, 122), (222, 226, 231)
OK, BAD = (24, 128, 72), (200, 38, 38)
SS = 3   # 선을 매끈하게 하려고 크게 그린 뒤 줄인다

@lru_cache(None)
def font(size, weight="Regular"):
    f = ImageFont.truetype("/usr/share/fonts/truetype/ubuntu/UbuntuSans[wdth,wght].ttf", size)
    f.set_variation_by_axes([100, {"Regular": 400, "Medium": 520, "SemiBold": 620, "Bold": 720}[weight]])
    return f

def load(root, run, scene, tag="01"): return load_dir(f"{root}/side4_{run}_{tag}/{scene}")

@lru_cache(None)
def load_dir(path):
    d = json.load(open(f"{path}/data.json")); d["dir"] = path
    d["ego"] = np.array([f["ego"] for f in d["frames"]]); g = np.array(d["gt"]); a, ab = g[:-1], np.diff(g, axis=0)
    L = np.r_[0, np.cumsum(np.hypot(*ab.T))]; d["off"] = d["done"] = None
    for f in d["frames"]:   # 기록 경로에서 4m 벗어난 때와 경로 끝에 닿은 때
        p = np.array(f["ego"][:2]); u = np.clip(((p - a) * ab).sum(1) / np.maximum((ab ** 2).sum(1), 1e-9), 0, 1)
        dist = np.hypot(*(a + ab * u[:, None] - p).T); i = dist.argmin(); s = (L[i] + u[i] * (L[i + 1] - L[i])) / L[-1]
        if d["done"] is None and d["off"] is None:
            if dist[i] >= 4: d["off"] = f["t"]
            elif s > .995: d["done"] = f["t"]
    return d

def tags(root, run):
    return sorted(p[-2:] for p in glob.glob(f"{root}/side4_{run}_[0-9][0-9]"))

def made_it(d):
    """기록 경로대로 돌았거나 차선을 바꿨는가. 진행률은 옆 차선으로 가도 1.00이 나와서 쓰지 않는다."""
    g = np.array(d["gt"]); e = d["ego"]; ang = lambda v: np.arctan2(v[1], v[0]); wrap = lambda a: (a + np.pi) % (2 * np.pi) - np.pi
    end = ang(g[-1] - g[-8])
    if abs(wrap(end - ang(g[8] - g[0]))) > np.radians(45):   # 회전 씬: 마지막 방향이 기록과 20도 안쪽
        return bool(abs(wrap(e[-1, 2] - end)) < np.radians(20))
    q = e[np.hypot(*(e[:, :2] - g[-1]).T).argmin(), :2] - g[-1]   # 차선 변경 씬: 기록 끝에서 옆으로 1.5m 안쪽
    return bool(abs(q @ [-np.sin(end), np.cos(end)]) < 1.5)

def frame_at(d, t):
    return min((f for f in d["frames"] if "img" in f), key=lambda f: abs(f["t"] - t))

def camera(d, f, color, w, h, top=.16):
    """원본 화면에 모델 경로를 반투명 띠로 입히고 w:h 비율로 자른다."""
    im = Image.open(f"{d['dir']}/{f['img']}").convert("RGB")
    if f.get("ribbon"):
        a, b = map(np.array, f["ribbon"]); ov = Image.new("RGBA", im.size); o = ImageDraw.Draw(ov); n = len(a)
        for i in range(n - 1):
            o.polygon([tuple(a[i]), tuple(a[i + 1]), tuple(b[i + 1]), tuple(b[i])], fill=(*color, 150))
        for e in (a, b): o.line([tuple(p) for p in e], fill=(255, 255, 255, 230), width=4, joint="curve")
        im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    W, H = im.size; ch = round(W * h / w); y = round(H * top)
    return im.crop((0, y, W, min(y + ch, H))).resize((w, h), Image.LANCZOS)

def bev(d, w, h, center, heading, span, trails=(), plan=None, cars=(), ego=None, gt=True):
    """위에서 본 지도. heading 방향이 위쪽이고, span은 세로로 보이는 거리(m)다."""
    W, H = w * SS, h * SS; k = H / span; c, s = np.cos(heading), np.sin(heading)
    im = Image.new("RGB", (W, H), (250, 251, 252)); o = ImageDraw.Draw(im)
    def P(xy):
        q = np.asarray(xy, float).reshape(-1, 2) - center
        return np.stack([W / 2 + (q[:, 0] * s - q[:, 1] * c) * k, H / 2 - (q[:, 0] * c + q[:, 1] * s) * k], 1)
    def near(p): return (p[:, 0].max() > 0) and (p[:, 0].min() < W) and (p[:, 1].max() > 0) and (p[:, 1].min() < H)
    def line(p, col, wd): o.line([tuple(q) for q in p], fill=col, width=round(wd * SS), joint="curve")
    m = d["map"]; L, R = [[P(x) for x in m[f"road_lane_{e}_edge"]] for e in ("left", "right")]
    for a, b in zip(L, R):
        if near(np.vstack([a, b])): o.polygon([tuple(q) for q in np.vstack([a, b[::-1]])], fill=(232, 235, 239))
    for p in L + R:
        if near(p): line(p, (208, 213, 219), .8)
    for key, col, wd in (("road_edge", (150, 157, 166), 1.3), ("stop_line", (196, 150, 150), 1.6)):
        for p in map(P, m.get(key, [])):
            if near(p): line(p, col, wd)
    if gt:
        p = P(d["gt"]); line(p, (176, 183, 192), 9)
        for q in (p[0], p[-1]): r = 4.5 * SS; o.ellipse([*(q - r), *(q + r)], fill=(176, 183, 192))
    for poly in cars:
        p = P(poly)
        if near(p): o.polygon([tuple(q) for q in p], fill=(168, 175, 184), outline=(120, 127, 136))
    for xy, col, wd in trails:
        p = P(xy); line(p, "white", wd + 2); line(p, col, wd)
    if plan is not None and len(plan) > 1: line(P(plan), (28, 32, 38), 2.2)
    if ego is not None:
        x, y, yaw, col = ego; l, b = d["size"][0] / 2, d["size"][1] / 2; cc, ss = np.cos(yaw), np.sin(yaw)
        box = np.array([[l, b], [l, -b], [-l, -b], [-l, b]]) @ np.array([[cc, ss], [-ss, cc]]) + [x, y]
        o.polygon([tuple(q) for q in P(box)], fill=col, outline="white", width=SS)
    return im.resize((w, h), Image.LANCZOS), lambda xy: P(xy) / SS

def dot(o, x, y, col, r=6): o.ellipse([x - r, y - r, x + r, y + r], fill=col)

def wrap(o, text, f, width):
    out = [""]
    for word in text.split():
        t = (out[-1] + " " + word).strip()
        if o.textlength(t, font=f) <= width: out[-1] = t
        else: out.append(word)
    return out

def turn_start(f, side=1.5):
    """그린 경로가 오른쪽으로 side(m)만큼 꺾이기 시작하는 곳까지의 앞쪽 거리. 안 꺾이면 None."""
    x, y, yaw = f["ego"]; p = np.array(f["plan"]) - [x, y]
    ahead, right = p @ [np.cos(yaw), np.sin(yaw)], p @ [np.sin(yaw), -np.cos(yaw)]
    return float(ahead[np.argmax(right > side)]) if (right > side).any() else None
