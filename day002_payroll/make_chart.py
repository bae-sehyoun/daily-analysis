# 실행: python make_chart.py -> chart_payroll_wins.png
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from payroll_wins import df, corr

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False
RED, GRAY, BLUE = "#C8102E", "#9aa0a6", "#1f5fa8"

fig, axes = plt.subplots(1, 2, figsize=(12, 5.2), dpi=150, gridspec_kw={"width_ratios": [1.35, 1]})

ax = axes[0]
k = df.team == "키움"
ax.scatter(df[~k].연봉지수, df[~k].승률, color=GRAY, s=42, label="나머지 9개 구단")
ax.scatter(df[k].연봉지수, df[k].승률, color=RED, s=52, label="키움")
for d, c, ls, name in [(df, RED, "--", "전체"), (df[~k], BLUE, "-", "키움 제외")]:
    b, a = np.polyfit(d.연봉지수, d.승률, 1)
    x = np.array([d.연봉지수.min(), d.연봉지수.max()])
    ax.plot(x, a + b * x, color=c, ls=ls, lw=1.8, label=f"추세선({name}) r = {corr(d):.2f}")
for s, t, dx, dy in [(2026, "KT", 0, 9), (2026, "한화", 0, -15), (2024, "LG", 0, -15), (2024, "KIA", 0, 9), (2025, "키움", 14, -15)]:
    r = df[(df.season == s) & (df.team == t)].iloc[0]
    ax.annotate(f"{s} {t}", (r.연봉지수, r.승률), xytext=(dx, dy), textcoords="offset points", ha="center", fontsize=9)
ax.set_ylim(0.30, 0.69)
ax.set_xlabel("연봉지수 (그해 리그 평균 = 100)")
ax.set_ylabel("승률")
ax.set_title("연봉과 승률 (점 하나 = 한 구단의 한 시즌)", fontsize=12)
ax.legend(fontsize=9, frameon=False, loc="upper left")
ax.spines[["top", "right"]].set_visible(False)

ax = axes[1]
t = df.groupby("team").agg(p=("억원", "sum"), w=("win", "sum"), l=("loss", "sum"))
t["cost"], t["wp"] = t.p / t.w, t.w / (t.w + t.l)
t = t.sort_values("cost", ascending=False)
ax.barh(t.index, t.cost, color=[RED if i == "키움" else GRAY for i in t.index])
for i, (c, w) in enumerate(zip(t.cost, t.wp)):
    ax.text(c + 0.02, i, f"{c:.2f}억  (승률 {w:.3f})", va="center", fontsize=9)
ax.set_xlim(0, 2.35)
ax.set_xlabel("1승당 연봉 (억원)")
ax.set_title("1승당 연봉, 4시즌 합산", fontsize=12)
ax.spines[["top", "right"]].set_visible(False)

fig.suptitle("돈 쓴 만큼 이겼을까? 키움을 빼면 연봉과 승률의 관계는 약해진다", fontsize=14)
fig.text(0.99, 0.01, "데이터: KBO 구단별 연봉 상위 40명 합계(외국인·신인 제외), KBO 기록실 · 2023~2026 정규시즌", ha="right", fontsize=8, color="#666")
fig.tight_layout(rect=[0, 0.03, 1, 0.97])
fig.savefig(Path(__file__).parent / "chart_payroll_wins.png")
