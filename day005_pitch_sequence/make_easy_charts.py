# 비전공자용 그림 3장(2026 MLB 전체): python make_easy_charts.py
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from league import HERE, load

plt.rcParams["font.family"] = "Malgun Gothic"
BLUE, GRAY, INK, SUB = "#2a5caa", "#c3c6ca", "#222", "#666"
SRC = "Baseball Savant, 2026 MLB 정규시즌 2,429경기"
d = load()

def chart(name, title, sub, note, rows, unit, xmax):
    """rows: (이름, 값, 투구 수, 강조 여부)"""
    fig, ax = plt.subplots(figsize=(11, 1.9 + 0.88*len(rows)), dpi=150)
    H = fig.get_figheight()
    fig.subplots_adjust(left=0.2, right=0.95, top=1 - 1.25/H, bottom=0.55/H)
    for y, s, size, c, w in ((0.4, title, 18, INK, "bold"), (0.82, sub, 11.5, SUB, "normal"), (H - 0.22, note, 8.5, SUB, "normal")):
        fig.text(0.04, 1 - y/H, s, fontsize=size, color=c, fontweight=w, va="center")
    for i, (lab, v, n, hot) in enumerate(rows):
        ax.barh(i, v, 0.55, color=BLUE if hot else GRAY)
        ax.text(v + xmax*0.012, i, f"{v:.0f}{unit}", va="center", fontsize=15, fontweight="bold", color=INK)
        ax.text(v + xmax*0.085, i, n, va="center", fontsize=10, color=SUB)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows]); ax.invert_yaxis(); ax.set_xlim(0, xmax); ax.set_xticks([])
    ax.spines[["top", "right", "bottom", "left"]].set_visible(False); ax.tick_params(axis="y", length=0, labelsize=13)
    fig.savefig(HERE / name, facecolor="white"); plt.close(fig)

two = d[d.strikes == 2]
rows = [(l, (x.group == "빠른 공").mean()*100, f"(투구 {len(x):,}개)", b == 3)
        for b, l in enumerate(["볼 0개", "볼 1개", "볼 2개", "볼 3개\n(풀카운트)"]) for x in [two[two.balls == b]]]
chart("easy_1_count.png", "볼에 여유가 없어지면 빠른 공을 던진다", "2스트라이크에서 던진 공 100개 중 빠른 공의 수",
      f"{SRC} · 빠른 공 = 직구(포심), 싱커, 커터", rows, "개", 85)

x = d[d.prev_side == "바깥쪽"]
rows = [(l, (x.side == s).mean()*100, f"(투구 {(x.side == s).sum():,}개)", s == "바깥쪽") for s, l in (("바깥쪽", "또 바깥쪽"), ("몸쪽", "몸쪽"), ("가운데", "가운데"))]
chart("easy_2_next.png", "바깥쪽 다음에도 절반은 또 바깥쪽이다", "바깥쪽 공을 던진 다음, 공 100개가 간 곳",
      f"{SRC} · 노린 곳이 아니라 공이 실제로 간 곳", rows, "개", 68)

s = d[d.swing & (d.side == "몸쪽")]
rows = [(l, x.whiff.mean()*100, f"(스윙 {len(x):,}번)", p == "바깥쪽") for p, l in (("바깥쪽", "바깥쪽 다음"), ("몸쪽", "몸쪽 다음")) for x in [s[s.prev_side == p]]]
chart("easy_3_whiff.png", "바깥쪽을 보여준 뒤 몸쪽에 던져도 헛스윙은 거의 같다", "몸쪽 공에 타자가 100번 휘둘렀을 때 헛친 횟수",
      f"{SRC} · 구종, 타자 방향, 볼카운트를 맞춰 비교해도 차이가 거의 없음", rows, "번", 32)

z = d[(d.inside.abs() <= .83) & d.plate_z.between(d.sz_bot, d.sz_top) & (d.description == "hit_into_play")]
fig, ax = plt.subplots(figsize=(11, 3.66), dpi=150)
fig.subplots_adjust(left=0.2, right=0.95, top=0.66, bottom=0.15)
fig.text(0.04, 0.89, "바깥쪽 공은 홈런을 절반만 맞는다", fontsize=18, color=INK, fontweight="bold", va="center")
fig.text(0.04, 0.776, "스트라이크존 안의 공을 타자가 쳐서 나온 타구 100개 중 홈런의 수", fontsize=11.5, color=SUB, va="center")
fig.text(0.04, 0.06, f"{SRC} · 파울은 제외", fontsize=8.5, color=SUB, va="center")
for i, p in enumerate(["바깥쪽", "몸쪽"]):
    x = z[z.side == p]; v = (x.events == "home_run").mean()*100
    ax.barh(i, v, 0.55, color=BLUE if i == 0 else GRAY)
    ax.text(v + .1, i, f"{v:.1f}개", va="center", fontsize=15, fontweight="bold", color=INK)
    ax.text(v + .85, i, f"(타구 {len(x):,}개)", va="center", fontsize=10, color=SUB)
ax.set_yticks([0, 1], ["바깥쪽", "몸쪽"]); ax.invert_yaxis(); ax.set_xlim(0, 8.5); ax.set_xticks([])
ax.spines[["top", "right", "bottom", "left"]].set_visible(False); ax.tick_params(axis="y", length=0, labelsize=13)
fig.savefig(HERE / "easy_4_homerun.png", facecolor="white")
