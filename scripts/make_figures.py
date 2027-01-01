"""README용 그림을 만든다. 사용법: make_figures.py <export 폴더> <카메라 6대 화면 폴더> <출력 폴더>"""
import sys
import numpy as np
from PIL import Image, ImageDraw
from figlib import *

root, views, out = sys.argv[1:4]
RUNS = ("6cam", "3cam", "1cam")
canvas = lambda w, h: (im := Image.new("RGB", (w, h), "white"), ImageDraw.Draw(im))

def configs():
    cams = [("cross_left_120fov", "Cross left"), ("front_wide_120fov", "Front wide"), ("cross_right_120fov", "Cross right"),
            ("rear_left_70fov", "Rear left"), ("rear_right_70fov", "Rear right"), ("front_tele_30fov", "Front tele")]
    use = {"6cam": range(6), "3cam": (0, 1, 2), "1cam": (1,)}; frames = {"6cam": 22, "3cam": 11, "1cam": 5}
    w, h, g, x0, y0 = 268, 151, 8, 200, 44
    im, o = canvas(x0 + 6 * (w + g) - g + 24, y0 + 3 * (h + g) + 16)
    pic = [Image.open(f"{views}/camera_{c}.jpg").convert("RGB").resize((w, h), Image.LANCZOS) for c, _ in cams]
    for i, (_, n) in enumerate(cams): o.text((x0 + i * (w + g) + w / 2, y0 - 14), n, font=font(19, "Medium"), fill=SUB, anchor="ms")
    for r, run in enumerate(RUNS):
        y = y0 + r * (h + g); dot(o, 30, y + h / 2 - 14, COLOR[run], 7)
        o.text((48, y + h / 2 - 14), NAME[run], font=font(23, "SemiBold"), fill=INK, anchor="lm")
        o.text((48, y + h / 2 + 15), f"{frames[run]} input frames", font=font(18), fill=SUB, anchor="lm")
        for i in range(6):
            x = x0 + i * (w + g)
            if i in use[run]: im.paste(pic[i], (x, y))
            else:
                o.rectangle([x, y, x + w - 1, y + h - 1], fill=(246, 247, 249), outline=LINE)
                o.text((x + w / 2, y + h / 2), "removed", font=font(17), fill=(160, 166, 175), anchor="mm")
    im.save(f"{out}/camera_setups.jpg", quality=91)

def timeline():
    scene, times = "a174faed", (8, 9, 10, 12); w, h, g, x0, y0, cap = 416, 200, 12, 172, 46, 92
    im, o = canvas(x0 + 4 * (w + g) - g + 24, y0 + 3 * (h + cap) + 6)
    for i, t in enumerate(times): o.text((x0 + i * (w + g), y0 - 14), f"t = {t} s", font=font(20, "Medium"), fill=SUB, anchor="ls")
    for r, run in enumerate(RUNS):
        d = load(root, run, scene); y = y0 + r * (h + cap); dot(o, 26, y + 18, COLOR[run], 7)
        o.text((42, y + 18), NAME[run], font=font(23, "SemiBold"), fill=INK, anchor="lm")
        good = d["off"] is None
        o.text((42, y + 48), "turned right" if good else "went straight", font=font(19, "Medium"), fill=OK if good else BAD, anchor="lm")
        for i, t in enumerate(times):
            f = frame_at(d, t); x = x0 + i * (w + g); im.paste(camera(d, f, COLOR[run], w, h), (x, y))
            text = (f.get("text") or "").strip(); text = "(no reasoning text)" if text in ("", "<NOMINAL>") else f"“{text}”"
            for j, l in enumerate(wrap(o, text, font(17), w - 6)[:3]): o.text((x + 2, y + h + 8 + j * 22), l, font=font(17), fill=INK if text[0] == "“" else SUB)
    im.save(f"{out}/right_turn_timeline.jpg", quality=91)

def paths():
    P = [("ce161092", "Left turn", 11, (58, -22), 92), ("a174faed", "Right turn", 8, (62, 22), 92), ("0b54c8d4", "Stop, then right turn", 10, (66, 12), 72), ("6250146a", "Lane change", 5, (88, 0), 92)]
    w, h1, h2, g, y0 = 440, 210, 460, 14, 44
    im, o = canvas(4 * (w + g) - g + 40, y0 + h1 + h2 + g + 58)
    for i, (scene, title, t, (fwd, right), span) in enumerate(P):
        x = 20 + i * (w + g); ds = {r: load(root, r, scene) for r in RUNS}; d = ds["6cam"]
        o.text((x, y0 - 14), title, font=font(23, "SemiBold"), fill=INK, anchor="ls")
        im.paste(camera(d, frame_at(d, t), COLOR["6cam"], w, h1), (x, y0))
        e = d["ego"][0]; c, s = np.cos(e[2]), np.sin(e[2]); center = e[:2] + [fwd * c + right * s, fwd * s - right * c]
        m, proj = bev(d, w, h2, center, e[2], span, trails=[(ds[r]["ego"][:, :2], COLOR[r], 4) for r in RUNS])
        im.paste(m, (x, y0 + h1 + g)); o.rectangle([x, y0 + h1 + g, x + w - 1, y0 + h1 + g + h2 - 1], outline=LINE)
        for r in ("3cam", "1cam"):   # 4m 벗어난 지점
            k = int(np.argmin([abs(f["t"] - ds[r]["off"]) for f in ds[r]["frames"]])); q = proj(ds[r]["ego"][k, :2])[0] + [x, y0 + h1 + g]
            for wd, col in ((7, "white"), (3, BAD)):
                for a in (1, -1): o.line([q[0] - 7, q[1] - 7 * a, q[0] + 7, q[1] + 7 * a], fill=col, width=wd)
        L = 20 * h2 / span; bx, by = x + 14, y0 + h1 + g + h2 - 14   # 축척 막대
        o.line([bx, by, bx + L, by], fill=INK, width=3); o.text((bx + L / 2, by - 7), "20 m", font=font(16), fill=INK, anchor="ms")
    y, x = im.height - 26, 24
    for col, txt, wd in [((176, 183, 192), "Recorded route", 9)] + [(COLOR[r], NAME[r], 4) for r in RUNS]:
        o.line([x, y, x + 34, y], fill=col, width=wd); o.text((x + 44, y), txt, font=font(20), fill=INK, anchor="lm"); x += 44 + o.textlength(txt, font=font(20)) + 36
    for a in (1, -1): o.line([x, y - 7 * a, x + 14, y + 7 * a], fill=BAD, width=3)
    o.text((x + 24, y), "4 m off route (official scoring stops here)", font=font(20), fill=INK, anchor="lm")
    im.save(f"{out}/driven_paths.png")

def turn_distance():
    W, H, l, r, t, b = 1100, 430, 70, 230, 56, 46; T0, T1, Y1 = 6.5, 10.5, 40
    im, o = canvas(W * SS, H * SS); X = lambda v: (l + (v - T0) / (T1 - T0) * (W - l - r)) * SS; Y = lambda v: (H - b - v / Y1 * (H - t - b)) * SS
    F = lambda z, wt="Regular": font(z * SS, wt)
    o.text((20 * SS, 26 * SS), "Distance to where the planned right turn begins", font=F(21, "SemiBold"), fill=INK, anchor="lm")
    for v in range(0, 41, 10):
        o.line([X(T0), Y(v), X(T1), Y(v)], fill=LINE, width=SS); o.text((X(T0) - 10 * SS, Y(v)), f"{v} m", font=F(16), fill=SUB, anchor="rm")
    for v in range(7, 11): o.text((X(v), Y(0) + 10 * SS), f"{v} s", font=F(16), fill=SUB, anchor="ma")
    notes = {"6cam": ("6 cameras", "starts turning", 3.4), "3cam": ("3 cameras", "plan switches to straight", 13.6), "1cam": ("1 camera", "plan switches to straight", 8.6)}
    for run in RUNS:
        fs = [f for f in load(root, run, "a174faed")["frames"] if "plan" in f and T0 <= f["t"] <= T1]; pts = []
        for f in fs:
            v = turn_start(f)
            if v is None: break
            pts.append((X(f["t"]), Y(v)))
        o.line(pts, fill=COLOR[run], width=3 * SS, joint="curve"); q = pts[-1]
        if run == "6cam": dot(o, *q, COLOR[run], 5 * SS)
        else:
            for a in (1, -1): o.line([q[0] - 6 * SS, q[1] - 6 * SS * a, q[0] + 6 * SS, q[1] + 6 * SS * a], fill=COLOR[run], width=3 * SS)
        n, txt, y = notes[run]; x = q[0] + 14 * SS
        o.text((x, Y(y)), n, font=F(17, "SemiBold"), fill=INK, anchor="lm"); o.text((x + o.textlength(n, font=F(17, "SemiBold")) + 8 * SS, Y(y)), txt, font=F(16), fill=SUB, anchor="lm")
    im.resize((W, H), Image.LANCZOS).save(f"{out}/turn_start_distance.png")

def cross(o, q, col, r=7, wd=3):
    for w, c in ((wd + 4, "white"), (wd, col)):
        for a in (1, -1): o.line([q[0] - r, q[1] - r * a, q[0] + r, q[1] + r * a], fill=c, width=w)

def black_setup():
    cams = [("cross_left_120fov", "Cross left"), ("front_wide_120fov", "Front wide"), ("cross_right_120fov", "Cross right"), ("rear_left_70fov", "Rear left"), ("rear_right_70fov", "Rear right"), ("front_tele_30fov", "Front tele")]
    w, h, g, x0, y0 = 252, 142, 8, 256, 44; im, o = canvas(x0 + 6 * (w + g) - g + 24, y0 + 2 * (h + g) + 14)
    for i, (c, n) in enumerate(cams):
        x = x0 + i * (w + g); o.text((x + w / 2, y0 - 14), n, font=font(19, "Medium"), fill=SUB, anchor="ms")
        pic = Image.open(f"{views}/camera_{c}.jpg").convert("RGB").resize((w, h), Image.LANCZOS)
        for r, keep in enumerate(((0, 1, 2), (1,))): im.paste(pic if i in keep else (0, 0, 0), (x, y0 + r * (h + g), x + w, y0 + r * (h + g) + h))
    for r, run in enumerate(("3b", "1b")):
        y = y0 + r * (h + g) + h / 2; dot(o, 26, y - 14, COLOR[run], 7)
        o.text((42, y - 14), NAME[run], font=font(21, "SemiBold"), fill=INK, anchor="lm"); o.text((42, y + 14), "22 input frames, same as 6", font=font(17), fill=SUB, anchor="lm")
    im.save(f"{out}/blackout_setup.jpg", quality=91)

def black_paths():
    P = [("ce161092", "Left turn", (38, -24), 108), ("a174faed", "Right turn", (56, 22), 80), ("0b54c8d4", "Stop, then right turn", (68, 14), 62), ("6250146a", "Lane change", (100, 0), 150)]
    w, h, g, x0, y0 = 392, 330, 12, 150, 44; im, o = canvas(x0 + 4 * (w + g) - g + 20, y0 + 2 * (h + g) + 48)
    for i, (scene, title, (fwd, right), span) in enumerate(P):
        x = x0 + i * (w + g); o.text((x, y0 - 14), title, font=font(23, "SemiBold"), fill=INK, anchor="ls")
        for r, (cut, blk) in enumerate((("3cam", "3b"), ("1cam", "1b"))):
            y = y0 + r * (h + g); d = load(root, cut, scene); b = load(root, blk, scene); e = d["ego"][0]; c, s = np.cos(e[2]), np.sin(e[2])
            m, proj = bev(d, w, h, e[:2] + [fwd * c + right * s, fwd * s - right * c], e[2], span, trails=[(d["ego"][:, :2], COLOR[cut], 4), (b["ego"][:, :2], INK, 4)])
            mo = ImageDraw.Draw(m)
            for q in (d, b):
                if q["hit"]:
                    k = int(np.argmin([abs(f["t"] - min(q["hit"].values())) for f in q["frames"]])); cross(mo, proj(q["ego"][k, :2])[0], BAD)
            im.paste(m, (x, y)); o.rectangle([x, y, x + w - 1, y + h - 1], outline=LINE); L = 20 * h / span
            o.line([x + 12, y + h - 12, x + 12 + L, y + h - 12], fill=INK, width=3); o.text((x + 12 + L / 2, y + h - 18), "20 m", font=font(15), fill=INK, anchor="ms")
    for r, run in enumerate(("3cam", "1cam")):
        y = y0 + r * (h + g) + 18; dot(o, 24, y, COLOR[run], 7); o.text((38, y), NAME[run], font=font(21, "SemiBold"), fill=INK, anchor="lm")
    y, x = im.height - 24, x0
    for cols, txt, wd in [([(176, 183, 192)], "Recorded route", 9), ([COLOR["3cam"], COLOR["1cam"]], "Cameras removed", 4), ([INK], "Removed cameras replaced with black frames", 4)]:
        for k, col in enumerate(cols): o.line([x + k * 20, y, x + (k + 1) * 40 / len(cols), y], fill=col, width=wd)
        o.text((x + 50, y), txt, font=font(19), fill=INK, anchor="lm"); x += 50 + o.textlength(txt, font=font(19)) + 34
    cross(o, (x + 7, y), BAD); o.text((x + 24, y), "First collision", font=font(19), fill=INK, anchor="lm"); im.save(f"{out}/blackout_paths.png")

def repeat_paths():
    """세 묶음(6대, 카메라 뺌, 검은 화면)의 반복 주행을 한 지도에 겹친다."""
    P = [("ce161092", "Left turn", (46, -28), 118), ("a174faed", "Right turn", (56, 26), 84), ("0b54c8d4", "Stop, then right turn", (68, 14), 62), ("6250146a", "Lane change", (100, 0), 150)]
    rows = [("6 cameras", "original model", ("6cam",)), ("Cameras removed", "3 or 1 left", ("3cam", "1cam")), ("Black frames", "3 or 1 real, rest black", ("3b", "1b"))]
    w, h, cap, g, x0, y0 = 392, 300, 34, 12, 206, 44; im, o = canvas(x0 + 4 * (w + g) - g + 20, y0 + 3 * (h + cap + g) + 40)
    for r, (name, sub, runs) in enumerate(rows):
        y = y0 + r * (h + cap + g); o.text((20, y + 16), name, font=font(21, "SemiBold"), fill=INK, anchor="lm"); o.text((20, y + 42), sub, font=font(17), fill=SUB, anchor="lm")
        for i, (scene, title, (fwd, right), span) in enumerate(P):
            x = x0 + i * (w + g); ds = [(c, load(root, c, scene, t)) for c in runs for t in tags(root, c)]; d = ds[0][1]; e = d["ego"][0]; c, s = np.cos(e[2]), np.sin(e[2])
            if r == 0: o.text((x, y0 - 14), title, font=font(23, "SemiBold"), fill=INK, anchor="ls")
            m, proj = bev(d, w, h, e[:2] + [fwd * c + right * s, fwd * s - right * c], e[2], span, trails=[(q["ego"][:, :2], COLOR[k], 2.5) for k, q in ds]); mo = ImageDraw.Draw(m)
            for k, q in ds:
                if q["hit"]:
                    j = int(np.argmin([abs(f["t"] - min(q["hit"].values())) for f in q["frames"]])); cross(mo, proj(q["ego"][j, :2])[0], BAD, 6)
            im.paste(m, (x, y)); o.rectangle([x, y, x + w - 1, y + h - 1], outline=LINE); L = 20 * h / span
            o.line([x + 12, y + h - 12, x + 12 + L, y + h - 12], fill=INK, width=3); o.text((x + 12 + L / 2, y + h - 18), "20 m", font=font(15), fill=INK, anchor="ms")
            n, a, b = len(ds), sum(made_it(q) for _, q in ds), sum(bool(q["hit"]) for _, q in ds); f = font(18, "SemiBold")
            txt = f"{'Changed lane' if scene == '6250146a' else 'Turned'} {a}/{n}"; o.text((x + 2, y + h + 17), txt, font=f, fill=OK if a == n else BAD, anchor="lm")
            o.text((x + 2 + o.textlength(txt, font=f) + 14, y + h + 17), f"Collided {b}/{n}", font=font(18), fill=BAD if b else SUB, anchor="lm")
    y, x = im.height - 22, x0
    for col, txt, wd in [((176, 183, 192), "Recorded route", 9)] + [(COLOR[r], NAME[r], 3) for r in RUNS]:
        o.line([x, y, x + 34, y], fill=col, width=wd); o.text((x + 44, y), txt, font=font(19), fill=INK, anchor="lm"); x += 44 + o.textlength(txt, font=font(19)) + 34
    cross(o, (x + 7, y), BAD); o.text((x + 24, y), "First collision", font=font(19), fill=INK, anchor="lm"); im.save(f"{out}/repeat_paths.png")

def nav_paths():
    """길 안내문만 바꾼 주행을 기존 주행 위에 겹친다. 색 선: 경로 모양으로 만든 문장(3번), 검은 선: NVIDIA 공식 안내문(1번)."""
    P = [("ce161092", "Left turn", (46, -28), 118), ("a174faed", "Right turn", (56, 26), 84), ("0b54c8d4", "Stop, then right turn", (68, 14), 62), ("6250146a", "Lane change", (100, 0), 150)]
    w, h, cap, g, x0, y0 = 392, 270, 32, 12, 160, 44; rows = ("6cam", "3cam", "3b", "1cam", "1b"); im, o = canvas(x0 + 4 * (w + g) - g + 20, y0 + len(rows) * (h + cap + g) + 40)
    for r, run in enumerate(rows):
        y = y0 + r * (h + cap + g); dot(o, 24, y + 18, COLOR[run], 7)
        for k, part in enumerate(NAME[run].split(" + ")): o.text((38, y + 18 + k * 26), ("+ " if k else "") + part + (" frames" if k else ""), font=font(21, "SemiBold") if not k else font(17), fill=INK, anchor="lm")
        for i, (scene, title, (fwd, right), span) in enumerate(P):
            x = x0 + i * (w + g); old = [load(root, run, scene, t) for t in tags(root, run)]; n = load(root, run, scene, "nav"); e = n["ego"][0]; c, s = np.cos(e[2]), np.sin(e[2])
            if r == 0: o.text((x, y0 - 14), title, font=font(23, "SemiBold"), fill=INK, anchor="ls")
            m, _ = bev(n, w, h, e[:2] + [fwd * c + right * s, fwd * s - right * c], e[2], span, trails=[(q["ego"][:, :2], COLOR[run], 3) for q in old] + [(n["ego"][:, :2], INK, 3)])
            im.paste(m, (x, y)); o.rectangle([x, y, x + w - 1, y + h - 1], outline=LINE); L = 20 * h / span; lane = scene == "6250146a"; ok = made_it(n)
            o.line([x + 12, y + h - 12, x + 12 + L, y + h - 12], fill=INK, width=3); o.text((x + 12 + L / 2, y + h - 18), "20 m", font=font(15), fill=INK, anchor="ms")
            txt = ("Changed lane" if lane else "Turned") if ok else ("Did not change lane" if lane else "Missed the turn")
            o.text((x + 2, y + h + 16), txt, font=font(18, "SemiBold"), fill=OK if ok else BAD, anchor="lm")
            if n["hit"]: o.text((x + 2 + o.textlength(txt, font=font(18, "SemiBold")) + 14, y + h + 16), "Collided", font=font(18), fill=BAD, anchor="lm")
    y, x = im.height - 22, x0
    for cols, txt, wd in [([(176, 183, 192)], "Recorded route", 9), ([COLOR[r] for r in RUNS], "Text made from the route shape (3 runs)", 4), ([INK], "Official NVIDIA navigation text (1 run, result under each map)", 4)]:
        for k, col in enumerate(cols): o.line([x + k * 40 / len(cols), y, x + (k + 1) * 40 / len(cols), y], fill=col, width=wd)
        o.text((x + 50, y), txt, font=font(19), fill=INK, anchor="lm"); x += 50 + o.textlength(txt, font=font(19)) + 34
    im.save(f"{out}/nav_paths.png")

def left_collision():
    scene, times = "ce161092", (4, 5, 6, 7); w, hc, hm, g, x0, y0 = 392, 180, 210, 12, 196, 44
    im, o = canvas(x0 + 4 * (w + g) - g + 20, y0 + 2 * (hc + hm + 22) - 8)
    for i, t in enumerate(times): o.text((x0 + i * (w + g), y0 - 14), f"t = {t} s", font=font(20, "Medium"), fill=SUB, anchor="ls")
    for r, (run, txt, col) in enumerate((("6cam", "stays in lane", OK), ("3b", "merges into a car", BAD))):
        y = y0 + r * (hc + hm + 22); d = load(root, run, scene); dot(o, 20, y + 18, COLOR[run], 7)
        for k, part in enumerate(NAME[run].split(" + ")): o.text((34, y + 18 + k * 25), ("+ " if k else "") + part, font=font(21, "SemiBold"), fill=INK, anchor="lm")
        o.text((34, y + (74 if "+" in NAME[run] else 46)), txt, font=font(18, "Medium"), fill=col, anchor="lm")
        for i, t in enumerate(times):
            f = frame_at(d, t); x = x0 + i * (w + g); ex, ey, yaw = f["ego"]; im.paste(camera(d, f, COLOR[run], w, hc), (x, y))
            m, _ = bev(d, w, hm, np.array([ex, ey]), yaw, 26, plan=f.get("plan"), cars=f["cars"], ego=(ex, ey, yaw, COLOR[run])); im.paste(m, (x, y + hc))
            o.rectangle([x, y, x + w - 1, y + hc + hm - 1], outline=LINE)
    im.save(f"{out}/left_turn_collision.jpg", quality=91)

black_setup(); black_paths(); repeat_paths(); nav_paths(); left_collision()
configs(); turn_distance(); timeline(); paths()
