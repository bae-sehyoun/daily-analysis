# 비전공자용 그림 3장: python make_easy_charts.py
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from analyze import data, wilson

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False
BLUE, GRAY, INK, SUB = "#2a5caa", "#c3c6ca", "#222", "#666"
HERE = Path(__file__).parent
SRC = "Baseball Savant, 드류 앤더슨 2026 MLB 정규시즌"
d = data(); p = d[d.prev_side.notna() & d.side.notna()]

def canvas(title, sub, note):
    fig, ax = plt.subplots(figsize=(11, 5.4), dpi=150)
    fig.subplots_adjust(left=0.18, right=0.95, top=0.76, bottom=0.14)
    fig.text(0.04, 0.93, title, fontsize=18, fontweight="bold", color=INK, va="center")
    fig.text(0.04, 0.855, sub, fontsize=11.5, color=SUB, va="center")
    fig.text(0.04, 0.04, note, fontsize=8.5, color=SUB, va="center")
    ax.spines[["top", "right", "bottom", "left"]].set_visible(False)
    ax.set_xticks([]); ax.tick_params(axis="y", length=0, labelsize=13, labelcolor=INK)
    return fig, ax

def save(fig, name):
    fig.savefig(HERE / name, facecolor="white"); plt.close(fig)

# 1. 2스트라이크 이후 직구 비율
two = d[(d.strikes == 2) & d.pitch.notna()]
fig, ax = canvas("풀카운트가 되면 직구를 더 던진다", "2스트라이크에서 던진 공 100개 중 직구의 수", f"{SRC} · 나머지는 대부분 체인지업과 커브")
for i, b in enumerate([0, 1, 2, 3]):
    x = two[two.balls == b]; v = (x.pitch == "직구").mean()*100
    ax.barh(i, v, 0.55, color=BLUE if b == 3 else GRAY)
    ax.text(v + 0.8, i, f"{v:.0f}개", va="center", fontsize=15, fontweight="bold", color=INK)
    ax.text(v + 5.2, i, f"(실제 투구 {len(x)}개)", va="center", fontsize=10, color=SUB)
ax.set_yticks(range(4), ["볼 0개", "볼 1개", "볼 2개", "볼 3개\n(풀카운트)"]); ax.invert_yaxis(); ax.set_xlim(0, 65)
save(fig, "easy_1_count.png")

# 2. 바깥쪽 다음 공의 위치
x = p[p.prev_side == "바깥쪽"]
fig, ax = canvas("바깥쪽 다음에는 또 바깥쪽이 가장 많다", "바깥쪽 공을 던진 다음, 공 100개가 간 곳", f"{SRC} · 바깥쪽 다음 공 {len(x)}개 · 노린 곳이 아니라 실제로 간 곳")
for i, s in enumerate(["바깥쪽", "몸쪽", "가운데"]):
    v = (x.side == s).mean()*100
    ax.barh(i, v, 0.55, color=BLUE if i == 0 else GRAY)
    ax.text(v + 0.8, i, f"{v:.0f}개", va="center", fontsize=15, fontweight="bold", color=INK)
ax.set_yticks(range(3), ["또 바깥쪽", "몸쪽", "가운데"]); ax.invert_yaxis(); ax.set_xlim(0, 60)
save(fig, "easy_2_next.png")

# 3. 몸쪽 공의 헛스윙, 직전 위치별
fig, ax = canvas("바깥쪽을 보여준 뒤 몸쪽에 던져도 헛스윙은 늘지 않았다", "몸쪽 공에 타자가 100번 휘둘렀을 때 헛친 횟수", f"{SRC} · 가는 선은 우연으로 흔들릴 수 있는 범위(95%) · 스윙 수가 적어 참고용")
for i, s in enumerate(["바깥쪽", "몸쪽", "가운데"]):
    w = p[(p.side == "몸쪽") & (p.prev_side == s) & p.swing]; k, n = int(w.whiff.sum()), len(w)
    v = k/n*100; lo, hi = wilson(k, n)
    ax.barh(i, v, 0.5, color=BLUE if i == 0 else GRAY)
    ax.plot([lo, hi], [i, i], color=INK, lw=1.5)
    ax.text(hi + 1.2, i, f"{v:.0f}번", va="center", fontsize=15, fontweight="bold", color=INK)
    ax.text(hi + 7, i, f"(스윙 {n}번 중 {k}번)", va="center", fontsize=10, color=SUB)
ax.set_yticks(range(3), ["바깥쪽 다음", "몸쪽 다음", "가운데 다음"]); ax.invert_yaxis(); ax.set_xlim(0, 80)
save(fig, "easy_3_whiff.png")
