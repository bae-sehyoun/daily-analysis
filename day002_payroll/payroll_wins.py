# KBO 구단별 연봉 상위 40명 합계 vs 승률 (2023~2026)
# 데이터: KBO 발표 자료 + KBO 기록실 팀 순위 -> payroll_wins.csv
# 실행: python payroll_wins.py
from pathlib import Path
import numpy as np
import pandas as pd

df = pd.read_csv(Path(__file__).parent / "payroll_wins.csv")
df["억원"] = df.payroll_manwon / 10000
df["승률"] = df.win / (df.win + df.loss)  # KBO 기준: 무승부 제외
# 해마다 연봉 수준과 산정 방식이 달라서 '그해 리그 평균 = 100'으로 맞춰 비교
df["연봉지수"] = df.억원 / df.groupby("season").억원.transform("mean") * 100
df["1승당_억원"] = df.억원 / df.win

# 입력 검산
assert (df.win + df.loss + df.draw == 144).all()
assert (df.groupby("season").size() == 10).all()
assert (df.groupby("season").win.sum() == df.groupby("season").loss.sum()).all()


def corr(d):
    """시즌 평균을 뺀 연봉지수와 승률의 상관계수(같은 해 구단끼리만 비교)."""
    x = d.연봉지수 - d.groupby("season").연봉지수.transform("mean")
    y = d.승률 - d.groupby("season").승률.transform("mean")
    return np.corrcoef(x, y)[0, 1]


def team_bootstrap(d, n=10000, seed=42):
    """같은 구단의 4시즌은 서로 닮아 있으므로 구단 단위로 다시 뽑아 95% 구간을 구한다."""
    rng = np.random.default_rng(seed)
    teams = d.team.unique()
    blocks = {t: d[d.team == t].sort_values("season")[["연봉지수", "승률"]].to_numpy() for t in teams}
    out = []
    for _ in range(n):
        s = np.stack([blocks[t] for t in rng.choice(teams, len(teams))])  # 구단 x 시즌 x 2
        s = s - s.mean(axis=0)
        x, y = s[..., 0].ravel(), s[..., 1].ravel()
        if x.std() > 0 and y.std() > 0:
            out.append(np.corrcoef(x, y)[0, 1])
    return np.percentile(out, [2.5, 97.5])


if __name__ == "__main__":
    no_k = df[df.team != "키움"]
    print(f"{len(df)}개 구단-시즌, {df.season.min()} ~ {df.season.max()}")
    print("\n[시즌별 상관계수]")
    for s, g in df.groupby("season"):
        k = g[g.team != "키움"]
        print(f"{s}  전체 {g.억원.corr(g.승률):+.2f} (순위상관 {g.억원.corr(g.승률, method='spearman'):+.2f})"
              f" | 키움 제외 {k.억원.corr(k.승률):+.2f}")
    print("\n[4시즌 합산]")
    for name, d in [("전체", df), ("키움 제외", no_k)]:
        lo, hi = team_bootstrap(d)
        r = corr(d)
        print(f"{name}: r = {r:+.2f} (95% 구간 {lo:+.2f} ~ {hi:+.2f}), 설명력 r² = {r*r:.2f}")
    print("\n[한 구단씩 뺐을 때 상관계수]")
    print(", ".join(f"{t} {corr(df[df.team != t]):+.2f}" for t in df.team.unique()))
    print("\n[전년 대비 변화: 연봉지수 변화 vs 승률 변화]")
    p = df.sort_values("season").set_index(["team", "season"])[["연봉지수", "승률"]].groupby("team").diff().dropna()
    print(f"r = {p.연봉지수.corr(p.승률):+.2f} (n = {len(p)})")
    print("\n[구단별 4시즌 합계]")
    t = df.groupby("team").agg(연봉합계=("억원", "sum"), 평균연봉지수=("연봉지수", "mean"), 승=("win", "sum"), 패=("loss", "sum"))
    t["승률"] = t.승 / (t.승 + t.패)
    t["1승당_억원"] = t.연봉합계 / t.승
    print(t.sort_values("1승당_억원").round(3).to_string())
    print("\n[시즌별 상세]")
    print(df[["season", "team", "억원", "연봉지수", "win", "승률", "1승당_억원"]].round(3).to_string(index=False))
    print("\n[시즌별 선수당 평균(억원) 검산]", (df.groupby("season").억원.sum() / 400).round(4).to_dict())
