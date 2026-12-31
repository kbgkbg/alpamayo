"""씬별로 실제 주행 경로를 위에서 본 그림으로 겹쳐 그린다. 사용법: plot_paths.py <paths.json> <출력.png>"""
import json, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
F = "/usr/share/fonts/truetype/nanum/NanumSquareRoundB.ttf"
fm.fontManager.addfont(F); plt.rcParams.update({"font.family": fm.FontProperties(fname=F).get_name(), "axes.unicode_minus": False})
data = json.load(open(sys.argv[1]))
PANELS = [("ce161092", "좌회전", True), ("a174faed", "우회전", True), ("0b54c8d4", "정지 후 우회전", True), ("6250146a", "차선 변경 (가로 확대)", False)]
RUNS = [("side4_6cam_01", "6대", "#257de0"), ("side4_3cam_01", "3대", "#f47230"), ("side4_1cam_01", "1대", "#00b894")]
fig, axes = plt.subplots(1, 4, figsize=(14, 5.4), facecolor="white")
for ax, (key, title, equal) in zip(axes, PANELS):
    d = data[key]; xy = lambda k: (-np.array(d[k])[:, 2], np.array(d[k])[:, 1])   # 위쪽 = 출발 방향, 오른쪽 = 차의 오른쪽
    ax.plot(*xy("gt"), color="#c9c9c9", lw=8, solid_capstyle="round", label="기록된 사람 주행")
    for run, name, c in RUNS:
        x, y = xy(run); ax.plot(x, y, color=c, lw=2, label=name)
        ax.plot(x[-1], y[-1], "o", ms=8, color=c, mec="white", mew=1.5)
    ax.set_title(title, fontsize=14, color="#222"); ax.set_xlabel("옆 (m)", color="#666")
    if equal: ax.set_aspect("equal", adjustable="datalim")
    else: ax.set_xlim(-12, 12)
    ax.grid(color="#eeeeee", lw=.8); ax.set_axisbelow(True); ax.tick_params(colors="#666", length=0)
    for s in ax.spines.values(): s.set_visible(False)
axes[0].set_ylabel("앞 (m)", color="#666")
fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False, fontsize=12)
fig.tight_layout(rect=(0, .07, 1, 1)); fig.savefig(sys.argv[2], dpi=110)
