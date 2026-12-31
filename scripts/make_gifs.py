"""side4 주행 영상으로 README용 비교 GIF를 만든다. (위: 전방 카메라, 아래: 위에서 본 지도, 4배속)

사용법: make_gifs.py <출력 폴더> [씬 이름...]
"""
import glob, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT = "/usr/share/fonts/truetype/nanum/NanumSquareRoundB.ttf"
W, STEP = 300, 4   # 칸 너비, 몇 프레임마다 한 장 쓸지 (용량 때문에 줄였다)
CAM, MAP = (1920, 845, 0, 235), (473, 393, 62, 110)   # 잘라낼 영역: 너비, 높이, x, y
OK, BAD = (22, 130, 60), (190, 40, 40)
SCENES = {
    "left": ("ce161092", [("6cam", "6대: 완주", OK), ("3cam", "3대: 좌회전 놓침", BAD), ("1cam", "1대: 좌회전 놓침", BAD)]),
    "right": ("a174faed", [("6cam", "6대: 완주", OK), ("3cam", "3대: 직진해버림", BAD), ("1cam", "1대: 직진해버림", BAD)]),
    "stop": ("0b54c8d4", [("6cam", "6대: 완주", OK), ("3cam", "3대: 우회전 놓침", BAD), ("1cam", "1대: 우회전 놓침", BAD)]),
    "lanechange": ("6250146a", [("6cam", "6대: 완주", OK), ("3cam", "3대: 왼쪽 차선 가서 충돌", BAD), ("1cam", "1대: 왼쪽 차선 가서 충돌", BAD)]),
}

def frames(path, box):
    w, h, x, y = box; H = round(h * W / w / 2) * 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-threads", "4", "-i", path, "-vf",
        f"select=not(mod(n\\,{STEP})),crop={w}:{h}:{x}:{y},scale={W}:{H}:flags=area", "-fps_mode", "passthrough",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
big, small = ImageFont.truetype(FONT, 18), ImageFont.truetype(FONT, 15)
for name in sys.argv[2:] or SCENES:
    clip, runs = SCENES[name]
    cols = []
    for run, label, color in runs:
        g = lambda kind: glob.glob(f"{ROOT}/results/side4_{run}_01/run/rollouts/*{clip}*/*/*{kind}.mp4")[0]
        cam, top = frames(g("reasoning_overlay"), CAM), frames(g("default"), MAP)
        n = min(len(cam), len(top))
        head = Image.new("RGB", (W, 34), color); ImageDraw.Draw(head).text((W / 2, 17), label, font=big, fill="white", anchor="mm")
        cols.append([np.vstack([np.asarray(head), cam[i], top[i]]) for i in range(n)])
    n = min(map(len, cols)); H, w = cols[0][0].shape[0], len(cols) * W
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-threads", "4", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{H}", "-r", "10",
        "-i", "-", "-vf", "split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=none:diff_mode=rectangle",
        str(out / f"{name}.gif")], stdin=subprocess.PIPE)
    for i in range(n):
        im = Image.fromarray(np.hstack([c[i] for c in cols])); d = ImageDraw.Draw(im)
        for k in range(1, len(cols)): d.line([(k * W, 0), (k * W, H)], fill="white", width=4)
        d.rectangle([4, 38, 62, 60], fill="black"); d.text((33, 49), f"{i * STEP / 10:.1f}초", font=small, fill="white", anchor="mm")
        p.stdin.write(im.tobytes())
    p.stdin.close(); assert p.wait() == 0
    print(name, n, "장", round((out / f"{name}.gif").stat().st_size / 1e6, 1), "MB")
