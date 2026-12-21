# 비전공자용 그림 3장: python make_easy_charts.py  (analysis.py 먼저 실행)
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).parent
plt.rcParams["font.family"] = "Malgun Gothic"
UP, DOWN, GRAY, INK, SUB = "#d0632b", "#2a5caa", "#c3c6ca", "#222", "#666"   # 올림=주황, 내림=파랑
SRC = "한국은행 기준금리 변경 61회(2000~2026), 코스피 일별 종가(FinanceDataReader)"

ev = pd.read_csv(HERE / "data/events.csv", parse_dates=["date"])
paths = pd.read_csv(HERE / "data/event_paths.csv", index_col=0)
seg = pd.read_csv(HERE / "data/segments.csv")
k = pd.read_csv(HERE / "data/kospi.csv", index_col=0, parse_dates=True)["Close"].loc["2000":]
normal = k.pct_change().mul(100).drop(ev["date"], errors="ignore").dropna()

def frame(fig, H, title, sub, note):
    for y, s, size, c, w in ((0.4, title, 18, INK, "bold"), (0.82, sub, 11.5, SUB, "normal"), (H - 0.22, note, 8.5, SUB, "normal")):
        fig.text(0.04, 1 - y/H, s, fontsize=size, color=c, fontweight=w, va="center")

def clean(ax):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0, labelsize=12)

# 1) 발표 당일
rows = [("평범한 날", normal.mean(), len(normal), GRAY),
        ("금리 올린 날", ev.loc[ev.type == "인상", "day_ret"].mean(), (ev.type == "인상").sum(), UP),
        ("금리 내린 날", ev.loc[ev.type == "인하", "day_ret"].mean(), (ev.type == "인하").sum(), DOWN)]
fig, ax = plt.subplots(figsize=(11, 4.6), dpi=150); H = 4.6
fig.subplots_adjust(left=0.2, right=0.93, top=1 - 1.35/H, bottom=0.6/H)
frame(fig, H, "금리를 올린 날, 코스피는 평소보다 조금 더 떨어졌다",
      "발표 당일 코스피 평균 등락률(%)",
      f"{SRC} · 차이가 작아서 '우연일 수도 있다'는 범위 안에 있음")
for i, (lab, v, n, c) in enumerate(rows):
    ax.barh(i, v, 0.55, color=c)
    ax.text(v + (0.012 if v >= 0 else -0.012), i, f"{v:+.2f}%", va="center", ha="left" if v >= 0 else "right",
            fontsize=15, fontweight="bold", color=INK)
    ax.text(0.2, i, f"({n:,}일)", va="center", fontsize=10, color=SUB)
ax.axvline(0, color="#999", lw=1)
ax.set_yticks(range(3), [r[0] for r in rows]); ax.invert_yaxis(); ax.set_xlim(-0.42, 0.3); ax.set_xticks([])
clean(ax); ax.spines["bottom"].set_visible(False)
fig.savefig(HERE / "easy_1_day.png", facecolor="white"); plt.close(fig)

# 2) 발표 전후 20거래일
fig, ax = plt.subplots(figsize=(11, 5.6), dpi=150); H = 5.6
fig.subplots_adjust(left=0.09, right=0.86, top=1 - 1.35/H, bottom=0.95/H)
frame(fig, H, "금리를 내리기 전, 코스피는 이미 떨어지고 있었다",
      "발표 전날 코스피를 0으로 놓았을 때, 발표 전후 20거래일의 평균 움직임(%)",
      f"{SRC} · 회색 = 아무 날이나 2,000번 골라 본 평범한 흐름")
x = paths.index.values
for col, c, lab, dy in (("평범", GRAY, "평범한 날", 0.22), ("인상", UP, "금리 올림", 0), ("인하", DOWN, "금리 내림", -0.22)):
    ax.plot(x, paths[col], color=c, lw=2.5 if col != "평범" else 2)
    ax.text(x[-1] + 0.6, paths[col].iloc[-1] + dy, lab, color=INK, fontsize=12, va="center", fontweight="bold" if col != "평범" else "normal")
ax.axvline(0, color="#999", lw=1, ls="--"); ax.axhline(0, color="#ddd", lw=1)
ax.text(0.4, ax.get_ylim()[1] * 0.92, "발표일", fontsize=10, color=SUB)
ax.set_xticks([-20, -10, 0, 10, 20], ["20일 전", "10일 전", "발표일", "10일 뒤", "20일 뒤"])
ax.yaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%"); ax.grid(axis="y", color="#eee"); clean(ax)
fig.savefig(HERE / "easy_2_before_after.png", facecolor="white"); plt.close(fig)

# 3) 긴 흐름: 구간별 코스피 변화
n = len(seg); fig, ax = plt.subplots(figsize=(11, 1.9 + 0.5*n), dpi=150); H = fig.get_figheight()
fig.subplots_adjust(left=0.27, right=0.9, top=1 - 1.35/H, bottom=0.55/H)
up_n = (seg[seg.type == "인상"].kospi_chg > 0).sum(); dn_n = (seg[seg.type == "인하"].kospi_chg > 0).sum()
frame(fig, H, "금리를 내리던 시기엔 코스피가 매번 올랐다",
      f"같은 방향으로 금리를 움직인 기간 동안 코스피 변화 · 내리던 시기 {dn_n}/{(seg.type=='인하').sum()}번 상승, 올리던 시기 {up_n}/{(seg.type=='인상').sum()}번 상승",
      f"{SRC} · 2026년 하반기 구간은 진행 중")
for i, s in seg.iterrows():
    c = UP if s.type == "인상" else DOWN
    ax.barh(i, s.kospi_chg, 0.62, color=c)
    ax.text(s.kospi_chg + (3 if s.kospi_chg >= 0 else -3), i, f"{s.kospi_chg:+.0f}%", va="center",
            ha="left" if s.kospi_chg >= 0 else "right", fontsize=11, fontweight="bold", color=INK)
lab = [f"{s.start[:7].replace('-', '.')}~{s.end[:7].replace('-', '.')}  {'올림 ▲' if s.type == '인상' else '내림 ▼'}" for _, s in seg.iterrows()]
ax.set_yticks(range(n), lab); ax.invert_yaxis(); ax.axvline(0, color="#999", lw=1)
ax.set_xlim(-75, 215); ax.set_xticks([]); clean(ax); ax.spines["bottom"].set_visible(False)
fig.savefig(HERE / "easy_3_cycles.png", facecolor="white"); plt.close(fig)
print("ok")
