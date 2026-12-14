import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

# 우타자 상대 (result.txt 값)
pitches = ["포심", "체인지업", "커터", "커브", "싱커"]
whiff = [17.7, 34.0, 24.5, 22.9, 9.1]
lo = [13.4, 25.6, 17.0, 13.3, 4.7]
hi = [22.9, 43.6, 33.9, 36.5, 16.9]
usage = [488, 182, 212, 141, 130]
total_r = 488 + 182 + 141 + 212 + 130 + 37
usage_pct = [u / total_r * 100 for u in usage]

fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), dpi=150)
colors = ["#9aa0a6", "#C8102E", "#9aa0a6", "#9aa0a6", "#9aa0a6"]

ax = axes[0]
err = [[w - l for w, l in zip(whiff, lo)], [h - w for w, h in zip(whiff, hi)]]
ax.bar(pitches, whiff, color=colors, yerr=err, capsize=4, ecolor="#444")
for i, w in enumerate(whiff):
    ax.text(i, 1, f"{w}%", ha="center", color="white", fontsize=10, fontweight="bold")
ax.set_title("헛스윙률 (95% 신뢰구간)", fontsize=12)
ax.set_ylabel("%")
ax.spines[["top", "right"]].set_visible(False)

ax = axes[1]
ax.bar(pitches, usage_pct, color=colors)
for i, u in enumerate(usage_pct):
    ax.text(i, u + 0.8, f"{u:.1f}%", ha="center", fontsize=10)
ax.set_title("구사 비율", fontsize=12)
ax.set_ylabel("%")
ax.spines[["top", "right"]].set_visible(False)

fig.suptitle("크리스 페덱 2025 MLB · 우타자 상대: 체인지업은 잘 통하는데 적게 던졌다", fontsize=13)
fig.text(0.99, 0.01, "데이터: Baseball Savant Statcast (투구 2,565개 중 우타자 1,190개, 슬라이더 제외)", ha="right", fontsize=8, color="#666")
fig.tight_layout(rect=[0, 0.03, 1, 0.95])
fig.savefig(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "chart_rhb_pitch.png")
