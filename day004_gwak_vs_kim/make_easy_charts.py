# 야구나 통계를 몰라도 읽을 수 있는 그림 3장
# 실행: python make_easy_charts.py -> easy_1_wins.png, easy_2_salary.png, easy_3_runners.png
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from gwak_vs_kim import KIM_2027, PRED, SALARY_2026, TEAMS, WIN, runs, team_value

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False
BLUE, RED, GRAY = "#2a5caa", "#C8102E", "#c3c6ca"
C = {"곽빈": BLUE, "김도영": RED}
INK, SUB = "#222", "#666"
HERE = Path(__file__).parent


def finish(fig, title, sub, note, name):
    fig.text(0.04, 0.93, title, fontsize=18, fontweight="bold", color=INK, va="center")
    fig.text(0.04, 0.855, sub, fontsize=11.5, color=SUB, va="center")
    fig.text(0.04, 0.03, note, fontsize=8.5, color=SUB, va="center")
    fig.savefig(HERE / name, facecolor="white")
    plt.close(fig)


def clean(ax):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_yticks([])
    ax.tick_params(axis="x", length=0, labelsize=12)


# 1. 몇 승을 더 벌어 주나
fig, axes = plt.subplots(1, 2, figsize=(11, 6), dpi=150, sharey=True, gridspec_kw={"width_ratios": [2, 3]})
fig.subplots_adjust(left=0.04, right=0.97, top=0.71, bottom=0.14, wspace=0.08)
left = {"2026년 실제": runs.loc[2026].to_dict(), "2027년 예상": PRED}
right = {k: {n: v[1] for n, v in team_value(t).items()} for k, t in TEAMS.items()}
for ax, data, head in ((axes[0], left, "리그 평균 선수 대신 뛰면"), (axes[1], right, "같은 팀의 다른 국내 선수 대신 뛰면 (2026년)")):
    for i, (label, d) in enumerate(data.items()):
        for n, dx in (("곽빈", -0.2), ("김도영", 0.2)):
            w = d[n] * WIN
            ax.bar(i + dx, w, 0.37, color=C[n], label=n if i == 0 else None)
            ax.text(i + dx, w + 0.12, f"{w:.1f}승", ha="center", fontsize=13, fontweight="bold", color=INK)
    ax.set_xticks(range(len(data)), list(data))
    ax.set_ylim(0, 8)
    ax.set_title(head, fontsize=12.5, color=INK, loc="left")
    clean(ax)
axes[0].legend(frameon=False, loc="upper right", fontsize=12, ncol=2)
finish(fig, "김도영이 한 시즌에 약 1승을 더 벌어 준다", "한 선수가 팀에 더해 주는 승수. 막대가 길수록 팀에 도움이 된다.",
       "KBO 기록실 2023~2026 기록으로 직접 계산 · 10점 = 약 0.9승으로 환산 · 수비와 구장은 빠짐 · 2027년 예상은 오차가 크다", "easy_1_wins.png")

# 2. 연봉이 얼마면 누가 이득인가
cross = PRED["곽빈"] / (PRED["김도영"] / KIM_2027)
fig, ax = plt.subplots(figsize=(11, 4.6), dpi=150)
fig.subplots_adjust(left=0.04, right=0.96, top=0.74, bottom=0.2)
lo, hi = 2, 10
ax.barh(0, cross - lo - 0.02, left=lo, height=0.5, color=BLUE)
ax.barh(0, hi - cross - 0.02, left=cross + 0.02, height=0.5, color=RED)
ax.text((lo + cross) / 2, 0, "곽빈이 이득", color="white", ha="center", va="center", fontsize=16, fontweight="bold")
ax.text((cross + hi) / 2, 0, "김도영이 이득", color="white", ha="center", va="center", fontsize=16, fontweight="bold")
for x, s in ((SALARY_2026["곽빈"], "곽빈의 2026년 연봉\n3억 500만 원"), (cross, f"기준선\n약 {cross:.1f}억 원")):
    ax.plot([x, x], [0.25, 0.42], color=INK, lw=1.5)
    ax.text(x, 0.46, s, ha="center", va="bottom", fontsize=11.5, color=INK, fontweight="bold")
ax.set_xlim(lo, hi)
ax.set_ylim(-0.3, 0.95)
ax.set_xticks(range(lo, hi + 1), [f"{x}억" for x in range(lo, hi + 1)])
ax.set_xlabel("곽빈의 2027년 연봉 (아직 확인되지 않음)", fontsize=11.5, color=INK)
clean(ax)
ax.spines["bottom"].set_visible(False)
finish(fig, "같은 돈이라면? 곽빈의 연봉에 달렸다", "2027년 예상 성적을 연봉으로 나눠 비교. 김도영의 2027년 연봉은 8억 원(언론 보도).",
       "", "easy_2_salary.png")

# 3. 홈런 1위인데 타점은 왜 적을까 (result_runners.txt의 값)
RUN = {"김도영": (45, 269, 118), "힐리어드": (44, 339, 139), "오스틴": (41, 349, 127)}
fig, axes = plt.subplots(1, 3, figsize=(11, 4.8), dpi=150)
fig.subplots_adjust(left=0.09, right=0.96, top=0.69, bottom=0.11, wspace=0.12)
for j, (ax, head) in enumerate(zip(axes, ("① 홈런은 가장 많이 쳤는데", "② 앞에 주자가 있던 타석이 적었고", "③ 타점은 셋 중 가장 적었다"))):
    v = [r[j] for r in RUN.values()]
    ax.barh(range(3), v, 0.6, color=[RED, GRAY, GRAY])
    for i, x in enumerate(v):
        ax.text(x + max(v) * 0.03, i, f"{x}{('개', '번', '타점')[j]}", va="center", fontsize=13, fontweight="bold", color=INK)
    ax.set_xlim(0, max(v) * 1.25)
    ax.invert_yaxis()
    ax.set_title(head, fontsize=12.5, color=INK, loc="left")
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.set_xticks([])
    ax.set_yticks(range(3), list(RUN) if j == 0 else [""] * 3, fontsize=12.5)
    ax.tick_params(length=0)
finish(fig, "홈런 1위 김도영, 타점이 적은 이유", "타점은 앞 타자가 출루해 있어야 많이 쌓인다. 2026년 홈런 상위 3명 비교.",
       "KBO 기록실 주자 상황별 기록 · 타석은 타수+볼넷+몸에 맞는 공으로 어림", "easy_3_runners.png")
