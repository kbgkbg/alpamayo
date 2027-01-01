"""6대/3대/1대 주행을 나란히 보여주는 GIF. 위는 원본 전방 화면 + 모델 경로, 아래는 위에서 본 지도.
사용법: make_gifs.py <export 폴더> <출력 폴더> [씬 이름...]"""
import glob, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
from figlib import *

root, out = sys.argv[1:3]
SCENES = {"right_turn_blackout": ("a174faed", 4, 15.4), "left_turn": ("ce161092", 7, 18.4), "right_turn": ("a174faed", 4, 15.4), "stop_right_turn": ("0b54c8d4", 6.4, 17.4), "lane_change": ("6250146a", 2.4, 13.4),
          "straight_city": ("6ab146ad", 9.6, 19.4), "straight_residential": ("d08a71c4", 3, 12.6), "straight_residential_blackout": ("d08a71c4", 3, 12.6)}   # straight_*는 eval30
w, g, head, hc, hm = 312, 10, 34, 156, 280
for name in sys.argv[3:] or SCENES:
    scene, t0, t1 = SCENES[name]; RUNS = ("3cam", "3b", "1b") if "blackout" in name else ("6cam", "3cam", "1cam"); e30 = glob.glob(f"{root}/eval30_*/{scene}")
    ds = {r: load_dir(next(p for p in e30 if f"_{r}_" in p)) if e30 else load(root, r, scene) for r in RUNS}
    W, H = 3 * w + 2 * g, head + hc + 6 + hm; path = f"{out}/{name}.gif"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-threads", "4", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "10", "-i", "-", "-vf",
        "split[a][b];[a]palettegen=max_colors=128:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle", path], stdin=subprocess.PIPE)
    times = np.arange(t0, t1, .2)
    for t in list(times) + [times[-1]] * 10:   # 마지막 장면에서 1초 멈춘다
        im = Image.new("RGB", (W, H), "white"); o = ImageDraw.Draw(im)
        for i, r in enumerate(RUNS):
            d, x = ds[r], i * (w + g); f = frame_at(d, t); col = COLOR[r]
            dot(o, x + 9, head / 2 - 1, col, 6); o.text((x + 22, head / 2 - 1), NAME[r], font=font(18, "SemiBold"), fill=INK, anchor="lm")
            s, c = ("Off route", BAD) if d["off"] and d["done"] is None and t >= d["off"] else ("Route completed", OK) if d["done"] and t >= d["done"] else ("On route", SUB)
            o.text((x + w - 2, head / 2 - 1), s, font=font(16, "Medium"), fill=c, anchor="rm")
            im.paste(camera(d, f, col, w, hc), (x, head))
            ex, ey, yaw = f["ego"]; past = np.array([q["ego"][:2] for q in d["frames"] if q["t"] <= f["t"]])
            fwd = np.array([np.cos(yaw), np.sin(yaw)]); m, _ = bev(d, w, hm, np.array([ex, ey]) + fwd * 12, yaw, 52, trails=[(past, col, 3)], plan=f.get("plan"), cars=f["cars"], ego=(ex, ey, yaw, col))
            im.paste(m, (x, head + hc + 6))
        o.rectangle([6, head + 6, 58, head + 26], fill=(0, 0, 0)); o.text((32, head + 16), f"{t:.1f} s", font=font(14, "Medium"), fill="white", anchor="mm")
        p.stdin.write(im.tobytes())
    p.stdin.close(); assert p.wait() == 0
    import os; print(name, len(times), "장", round(os.path.getsize(path) / 1e6, 1), "MB", flush=True)
