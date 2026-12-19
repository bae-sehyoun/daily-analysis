# 실행: python make_chart.py -> chart_gwak_vs_kim.png
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from gwak_vs_kim import KIM_2027, PRED, TEAMS, runs, simulate, team_value

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False
C = {"곽빈": "#1f2a5a", "김도영": "#C8102E"}
fig, axes = plt.subplots(1, 3, figsize=(15, 5.4), dpi=150)

ax = axes[0]
sim = simulate()
for n, dx in (("곽빈", -0.06), ("김도영", 0.06)):
    ax.plot(runs.index, runs[n], color=C[n], marker="o", lw=2.2)
    lo, hi = np.percentile(sim[n], [10, 90])
    ax.plot([2026, 2027 + dx], [runs.loc[2026, n], PRED[n]], color=C[n], lw=1.5, ls=":")
    ax.errorbar(2027 + dx, PRED[n], yerr=[[PRED[n] - lo], [hi - PRED[n]]], color=C[n], marker="o", mfc="white", capsize=4)
    ax.text(2027.16, PRED[n], f"{n}\n{PRED[n]:.0f}점", color=C[n], va="center", fontsize=11, fontweight="bold")
    for y, v in runs[n].items():
        up = v == runs.loc[y].max()
        ax.text(y + (0.07 if y == 2026 and not up else 0), v + (2.5 if up else -10 if y == 2026 else -5), f"{v:.0f}", color=C[n], ha="center", fontsize=10)
ax.axhline(0, color="#888", lw=1, ls="--")
ax.set_xlim(2022.7, 2027.95)
ax.set_ylim(-8, 68)
ax.set_xticks(range(2023, 2028), ["2023", "2024", "2025", "2026", "2027\n(예상)"])
ax.set_ylabel("리그 평균 선수보다 더 막은/더 낸 점수")
ax.set_title("① 한 시즌과 내년 기대치: 김도영 우세", fontsize=12)

ax = axes[1]
x = np.linspace(3.05, 10, 200)
eff = PRED["김도영"] / KIM_2027
cross = PRED["곽빈"] / eff
ax.plot(x, PRED["곽빈"] / x, color=C["곽빈"], lw=2.2)
ax.axhline(eff, color=C["김도영"], lw=2.2)
ax.plot([cross] * 2, [0, eff], color="#666", ls="--", lw=1)
ax.plot(cross, eff, "o", color="#222")
ax.text(cross + 0.15, eff + 0.35, f"{cross:.1f}억 원에서 같아진다", fontsize=11, fontweight="bold")
ax.text(9.9, eff - 0.6, f"김도영 (연봉 8억 원) {eff:.1f}점", color=C["김도영"], ha="right", fontsize=10)
ax.text(3.6, PRED["곽빈"] / 3.6 + 0.2, "곽빈 (2027년 연봉 미확인)", color=C["곽빈"], fontsize=10)
ax.set_ylim(0, 9.5)
ax.set_xlabel("곽빈의 2027년 연봉 가정 (억 원, 왼쪽 끝 = 2026년 연봉)")
ax.set_ylabel("2027년 연봉 1억 원당 기대 점수")
ax.set_title("② 연봉 대비: 곽빈 연봉에 달렸다", fontsize=12)

ax = axes[2]
for i, (label, t) in enumerate(TEAMS.items()):
    for n, dx in (("곽빈", -0.19), ("김도영", 0.19)):
        v = team_value(t)[n][1]
        ax.bar(i + dx, v, 0.36, color=C[n], label=n if i == 0 else None)
        ax.text(i + dx, v + 1.5, f"{v:.0f}", ha="center", fontsize=11, fontweight="bold", color=C[n])
ax.set_xticks(range(3), list(TEAMS))
ax.set_ylim(0, 95)
ax.set_ylabel("다른 국내 선수가 대신 뛸 때보다 많은 점수")
ax.legend(frameon=False, loc="upper right")
ax.set_title("③ 팀별 가치(2026): 세 경우 모두 김도영", fontsize=12)

for ax in axes:
    ax.spines[["top", "right"]].set_visible(False)
fig.suptitle("곽빈 vs 김도영, 한 명을 데려온다면 누가 더 효율적일까?", fontsize=14)
fig.text(0.99, 0.01, "데이터: KBO 기록실 2023~2026, 김도영 2027년 연봉은 언론 보도 · 2027년 세로선은 80% 구간 · 수비·포지션·구장 미반영", ha="right", fontsize=8, color="#666")
fig.tight_layout(rect=[0, 0.03, 1, 0.97])
fig.savefig(Path(__file__).parent / "chart_gwak_vs_kim.png")
