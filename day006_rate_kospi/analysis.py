"""Day 6: 기준금리를 바꾼 날, 코스피는 어떻게 움직였나 (2000~2026)

데이터
- 기준금리 변경 이력: 한국은행 홈페이지 기준금리 추이 표 (data/bok_raw.html)
- 코스피 일별 종가: FinanceDataReader 'KS11' (data/kospi.csv)

질문
1) 발표 당일: 올린 날 / 내린 날 / 평범한 날의 코스피 등락률 비교
2) 발표 전후 20거래일: 시장이 미리 움직였나
3) 긴 흐름: 인상기 vs 인하기 동안 코스피 수익률
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(6)

# ---------- 1. 기준금리 변경 이력 ----------
raw = pd.read_html("data/bok_raw.html")[0]
raw.columns = ["year", "md", "rate"]
raw["date"] = pd.to_datetime(
    raw["year"].astype(str) + "-" + raw["md"].str.replace("월 ", "-").str.replace("일", ""),
    format="%Y-%m-%d",
)
rates = raw[["date", "rate"]].sort_values("date").reset_index(drop=True)
rates["change"] = rates["rate"].diff()          # 직전 대비 변화폭(%p)
ev = rates[(rates["date"] >= "2000-01-01") & rates["change"].notna()].copy()
ev["type"] = np.where(ev["change"] > 0, "인상", "인하")

# ---------- 2. 코스피 ----------
k = pd.read_csv("data/kospi.csv", index_col=0, parse_dates=True)[["Close"]]
k["ret"] = k["Close"].pct_change() * 100       # 일간 등락률(%)
k = k.loc["2000-01-01":]
days = k.index

def pos(d):
    """발표일이 휴장일이면 다음 거래일로 (한은 발표는 장중 오전이라 당일 종가에 반영)."""
    return days.searchsorted(d)

ev["i"] = ev["date"].map(pos)
ev["day_ret"] = ev["i"].map(lambda i: k["ret"].iloc[i])
# 위기 때 긴급 인하 (2001.9 테러, 2008 금융위기, 2020 코로나) 표시
ev["crisis"] = ev["date"].dt.strftime("%Y-%m").isin(
    ["2001-09", "2008-10", "2008-11", "2008-12", "2009-01", "2009-02", "2020-03", "2020-05"])

normal = k["ret"].drop(k.index[ev["i"]])

out = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)

def boot_ci(x, n=10000):
    x = np.asarray(x)
    m = rng.choice(x, (n, len(x))).mean(1)
    return np.percentile(m, [2.5, 97.5])

p("=== 데이터 ===")
p(f"기간 {days[0].date()} ~ {days[-1].date()}, 거래일 {len(k)}일")
p(f"금리 변경 {len(ev)}회: 인상 {(ev.type=='인상').sum()}회, 인하 {(ev.type=='인하').sum()}회")
p(f"금리 {ev.rate.iloc[0]}% (2000) -> 최저 {rates.rate.min()}% -> 현재 {rates.rate.iloc[-1]}%")

p("\n=== 1) 발표 당일 코스피 등락률 ===")
p(f"평범한 날     평균 {normal.mean():+.2f}%  (오른 날 비율 {(normal>0).mean():.0%}, n={len(normal)})")
for t in ["인상", "인하"]:
    x = ev.loc[ev.type == t, "day_ret"]
    lo, hi = boot_ci(x)
    p(f"{t}한 날     평균 {x.mean():+.2f}%  95%CI[{lo:+.2f}, {hi:+.2f}]  중앙값 {x.median():+.2f}%  오른 날 {(x>0).mean():.0%}  n={len(x)}")
x = ev.loc[(ev.type == "인하") & ~ev.crisis, "day_ret"]
p(f"인하(위기 제외) 평균 {x.mean():+.2f}%  오른 날 {(x>0).mean():.0%}  n={len(x)}")
x = ev.loc[(ev.type == "인하") & ev.crisis, "day_ret"]
p(f"인하(위기 때)   평균 {x.mean():+.2f}%  오른 날 {(x>0).mean():.0%}  n={len(x)}")
p(f"평범한 날 하루 변동 크기(절댓값 평균) {normal.abs().mean():.2f}%  / 발표일 {ev.day_ret.abs().mean():.2f}%")

p("\n발표일 등락률 큰 순 (절댓값 상위 8)")
for _, r in ev.reindex(ev.day_ret.abs().sort_values(ascending=False).index).head(8).iterrows():
    p(f"  {r.date.date()} {r.type} {r.change:+.2f}%p -> {r.rate}%  코스피 {r.day_ret:+.2f}%{'  (위기)' if r.crisis else ''}")

p("\n=== 2) 발표 전후 20거래일 누적 등락 (발표 전날 종가 = 0) ===")
W = 20
paths = {}
for t in ["인상", "인하"]:
    rows = []
    for i in ev.loc[ev.type == t, "i"]:
        if i - W - 1 < 0 or i + W >= len(k):
            continue
        base = k["Close"].iloc[i - 1]
        rows.append(k["Close"].iloc[i - W - 1:i + W + 1].values / base * 100 - 100)
    paths[t] = np.array(rows)
# 비교 기준: 아무 날이나 고른 평범한 경로 (무작위 2000개)
rows = []
for i in rng.integers(W + 1, len(k) - W, 2000):
    base = k["Close"].iloc[i - 1]
    rows.append(k["Close"].iloc[i - W - 1:i + W + 1].values / base * 100 - 100)
paths["평범"] = np.array(rows)
rel = np.arange(-W - 1, W + 1)
for t, a in paths.items():
    m = a.mean(0)
    p(f"{t}: 20일 전 {m[0]:+.2f}%  발표 당일 {m[rel==0][0]:+.2f}%  20일 뒤 {m[-1]:+.2f}%  (n={len(a)})")
pd.DataFrame({t: a.mean(0) for t, a in paths.items()}, index=rel).to_csv("data/event_paths.csv")

p("\n=== 3) 인상기 vs 인하기 (마지막 결정 기준으로 구간 나눔) ===")
k2 = k.copy()
k2["phase"] = pd.Series(ev.set_index("date")["type"]).reindex(k2.index, method="ffill")
k2 = k2.dropna(subset=["phase"])
for t in ["인상", "인하"]:
    r = k2.loc[k2.phase == t, "ret"]
    ann = ((1 + r / 100).prod() ** (252 / len(r)) - 1) * 100
    p(f"{t}기: {len(r)}거래일, 연 환산 수익률 {ann:+.1f}%, 하루 변동 {r.std():.2f}%")

# 구간별 표
p("\n구간별 (같은 방향 결정이 이어진 기간)")
ev["grp"] = (ev["type"] != ev["type"].shift()).cumsum()
seg = []
for g, d in ev.groupby("grp"):
    start = d.date.iloc[0]
    nxt = ev.loc[ev.grp == g + 1, "date"]
    end = nxt.iloc[0] if len(nxt) else days[-1]
    c0 = k["Close"].iloc[pos(start) - 1]
    c1 = k["Close"].iloc[min(pos(end), len(k) - 1) - (1 if len(nxt) else 0)]
    seg.append(dict(type=d.type.iloc[0], start=start.date(), end=end.date(), n=len(d),
                    rate_from=d.rate.iloc[0] - d.change.iloc[0], rate_to=d.rate.iloc[-1],
                    kospi_chg=(c1 / c0 - 1) * 100))
seg = pd.DataFrame(seg)
for _, s in seg.iterrows():
    p(f"  {s.start} ~ {s.end} {s.type} {s.n}회 {s.rate_from}%->{s.rate_to}%  코스피 {s.kospi_chg:+.0f}%")
seg.to_csv("data/segments.csv", index=False)
ev.to_csv("data/events.csv", index=False)

open("result.txt", "w", encoding="utf-8").write("\n".join(out))
