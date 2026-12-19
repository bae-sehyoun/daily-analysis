# 실행: python make_chart.py -> chart_foreign.png
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from foreign import FOREIGN, PITCHER, b_share, boot, full_h, full_p, share, team

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False
RED, GRAY = "#C8102E", "#9aa0a6"
fig, axes = plt.subplots(1, 2, figsize=(12, 5.2), dpi=150)

ax = axes[0]
parts = ["국내투수", "국내타자", "외국인투수", "외국인타자"]
v = np.array([share(team, c) for c in parts]) * 100
lo, hi = boot(lambda c, m: [b_share(c, k) for k in parts]) * 100
y = np.arange(4)[::-1]
ax.barh(y, v, color=[GRAY, GRAY, RED, RED], xerr=[v - lo, hi - v], capsize=4, ecolor="#444")
for i, a, h in zip(y, v, hi):
    ax.text(h + 1.5, i, f"{a:.0f}%", va="center", fontsize=11, fontweight="bold")
ax.set_yticks(y, ["국내 투수", "국내 타자", "외국인 투수", "외국인 타자"])
ax.set_xlim(0, 66)
ax.set_xlabel("팀 간 전력 차이에서 차지하는 몫 (%, 선은 95% 구간)")
ax.set_title(f"팀 차이의 {share(team, '외국인'):.0%}만 외국인 선수에서 나왔다", fontsize=12)

ax = axes[1]
rp = full_p[full_p.playerId.isin(FOREIGN) & (full_p.outs >= 300)]
rh = full_h[full_h.playerId.isin(FOREIGN - PITCHER) & (full_h.PA >= 400)]
rng = np.random.default_rng(3)
label = {(2025, "폰세"), (2025, "네일"), (2023, "페디"), (2025, "디아즈"), (2026, "오스틴"), (2026, "힐리어드"), (2024, "로하스")}
for x0, d in [(0, rp), (1, rh)]:
    x = x0 + rng.uniform(-0.13, 0.13, len(d))
    ax.scatter(x, d.runs, color=RED, alpha=0.55, s=34, edgecolor="none")
    ax.plot([x0 - 0.25, x0 + 0.25], [d.runs.mean()] * 2, color="#222", lw=2)
    ax.text(x0 - 0.28, d.runs.mean(), f"평균 {d.runs.mean():.0f}점", ha="right", va="center", fontsize=11, fontweight="bold")
    for xi, r in zip(x, d.itertuples()):
        if (r.season, r.선수명) in label:
            ax.text(x0 + 0.18, r.runs, f"{r.season} {r.선수명}", va="center", fontsize=9)
ax.axhline(0, color="#888", lw=1, ls="--")
ax.set_xlim(-0.75, 1.6)
ax.set_xticks([0, 1], [f"투수 (100이닝+, {len(rp)}시즌)", f"타자 (400타석+, {len(rh)}시즌)"])
ax.set_ylabel("리그 평균 선수보다 더 막은/더 낸 점수")
ax.set_title("주전 외국인 1명의 기여: 평균은 타자가 더 컸다", fontsize=12)

for ax in axes:
    ax.spines[["top", "right"]].set_visible(False)
fig.suptitle("외국인 선수는 팀 성적을 얼마나 좌우할까? (KBO 2023~2026)", fontsize=14)
fig.text(0.99, 0.01, "데이터: KBO 기록실 · 점수는 공식 기록으로 직접 계산 (2026년 아시아쿼터 포함)", ha="right", fontsize=8, color="#666")
fig.tight_layout(rect=[0, 0.03, 1, 0.97])
fig.savefig(Path(__file__).parent / "chart_foreign.png")
