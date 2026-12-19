# 외국인 선수는 팀 성적에 얼마나 기여했을까? (KBO 2023~2026 정규시즌)
# 데이터: python collect.py 로 받은 data/*.csv
# 실행: python foreign.py
import re
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).parent / "data"
KEY = ["season", "팀명"]


def outs(ip):
    """'146 1/3' -> 아웃카운트 439"""
    m = re.match(r"^\s*(\d+)?\s*(?:(\d)/3)?\s*$", str(ip))
    return int(m.group(1) or 0) * 3 + int(m.group(2) or 0)


def load(name):
    d = pd.read_csv(DATA / name, dtype={"playerId": str})
    if "IP" in d:
        d["outs"] = d.IP.map(outs)
    else:
        d["BBHBP"] = d.PA - d.AB - d.SAC - d.SF  # 볼넷 + 몸에 맞는 공
    return d


P_COLS = ["outs", "R", "G"]
H_COLS = ["PA", "AB", "H", "2B", "3B", "HR", "BBHBP"]
W = {"1B": 0.47, "2B": 0.78, "3B": 1.09, "HR": 1.40, "BBHBP": 0.33}  # Palmer 배팅런 가중치

p, h = load("pitchers.csv"), load("hitters.csv")
tp, th = load("team_pitcher.csv"), load("team_hitter.csv")

# ---------- 외국인 선수 구분: 달러 계약, 외국인선수·아시아쿼터 지명 ----------
prof = pd.read_csv(DATA / "profiles.csv", dtype={"playerId": str}).fillna("")
prof["foreign"] = prof["연봉"].str.contains("달러") | prof["입단 계약금"].str.contains("달러") | prof["지명순위"].str.contains("외국인선수|아시아쿼터")
FOREIGN = set(prof.loc[prof.foreign, "playerId"])
PITCHER = set(prof.loc[prof["포지션"].str.startswith("투수"), "playerId"])


# ---------- 시즌 중 팀을 옮긴 외국인 3명의 기록을 팀별로 나누기 ----------
# KBO 선수 기록표는 1년 기록 전부를 마지막 팀에 적는다. 아래 팀에서는 이 선수가 유일한 이적 선수라
# '팀 공식 기록 - 선수 합계'가 곧 이 선수의 그 팀 기록이다.
def split(players, teams, cols, season, name, old, new, sole):
    i = players.index[(players.season == season) & (players.선수명 == name) & (players.팀명 == new)]
    assert len(i) == 1, (season, name)
    total = players.loc[i[0], cols].astype(float)
    gap = teams[(teams.season == season) & (teams.팀명 == sole)].iloc[0][cols] - players[(players.season == season) & (players.팀명 == sole)][cols].sum()
    gap = gap.astype(float)
    if "G" in cols:  # 팀 경기 수는 선수 등판 수의 합이 아니므로 쓰지 않는다
        gap["G"] = 0
    part_old = gap if sole == old else -gap
    row = players.loc[i[0]].copy()
    row["팀명"] = old
    for c in cols:
        players[c] = players[c].astype(float)
        row[c] = part_old[c]
        players.loc[i[0], c] = total[c] - part_old[c]
    print(f"이적 분리: {season} {name} {old} {part_old.iloc[0]:.0f} / {new} {total.iloc[0] - part_old.iloc[0]:.0f}") if __name__ == "__main__" else None
    return pd.concat([players, row.to_frame().T], ignore_index=True)


full_p = p.copy()  # 선수 개인 비교(1선발, 개인 순위)는 나누기 전 1년 기록을 쓴다
full_h = h.copy()
p = split(p, tp, P_COLS, 2023, "와이드너", "NC", "삼성", sole="NC")
p = split(p, tp, P_COLS, 2024, "시라카와", "SSG", "두산", sole="두산")
h = split(h, th, H_COLS, 2026, "데이비슨", "NC", "키움", sole="NC")

# ---------- 리그 평균 대비 점수 ----------
lg = tp.groupby("season")[["R", "outs"]].sum()
LG_RA = lg.R / lg.outs  # 아웃 1개당 실점


def pitch_runs(d):
    """+면 리그 평균 투수가 같은 이닝을 던졌을 때보다 덜 내준 점수"""
    return d.season.map(LG_RA) * d.outs.astype(float) - d.R.astype(float)


def raw(d):
    one = d.H - d["2B"] - d["3B"] - d.HR
    return (one * W["1B"] + d["2B"] * W["2B"] + d["3B"] * W["3B"] + d.HR * W["HR"] + d.BBHBP * W["BBHBP"]).astype(float)


_t = th.assign(raw=raw(th), o=th.AB - th.H).groupby("season")[["raw", "o"]].sum()
OUT_VAL = _t.raw / _t.o  # 리그 평균 타자 = 0점이 되도록 시즌마다 정한 아웃 1개의 값


def bat_runs(d):
    """+면 리그 평균 타자가 같은 타석에 섰을 때보다 더 낸 점수"""
    return raw(d) - d.season.map(OUT_VAL) * (d.AB - d.H).astype(float)


for d in (p, full_p, tp):
    d["runs"] = pitch_runs(d)
for d in (h, full_h, th):
    d["runs"] = bat_runs(d)
fp = p[p.playerId.isin(FOREIGN)]
fh = h[h.playerId.isin(FOREIGN - PITCHER)]

# ---------- 팀 단위: 국내 = 팀 공식 기록 - 외국인 ----------
team = tp[KEY + ["W", "L", "R", "runs", "outs"]].rename(columns={"R": "실점", "runs": "투수"}).merge(
    th[KEY + ["R", "runs", "PA"]].rename(columns={"R": "득점", "runs": "타자"}), on=KEY)
team["승률"] = team.W / (team.W + team.L)
team["득실차"] = team.득점 - team.실점
for name, d in [("외국인투수", fp), ("외국인타자", fh)]:
    team = team.merge(d.groupby(KEY).runs.sum().rename(name).reset_index(), on=KEY, how="left").fillna({name: 0})
team["국내투수"], team["국내타자"] = team.투수 - team.외국인투수, team.타자 - team.외국인타자
team["외국인"], team["국내"] = team.외국인투수 + team.외국인타자, team.국내투수 + team.국내타자
team["합계"] = team.외국인 + team.국내
PARTS = ["외국인", "국내", "외국인투수", "외국인타자", "국내투수", "국내타자"]


def cen(d, c):
    return d[c] - d.groupby("season")[c].transform("mean")


def share(d, part):
    """팀 간 전력 차이 중 이 부분의 몫 = cov(part, 합계) / var(합계). 부분들의 몫을 더하면 100%."""
    x, y = cen(d, part), cen(d, "합계")
    return (x * y).sum() / (y * y).sum()


def r_win(d, part):
    return np.corrcoef(cen(d, part), cen(d, "승률"))[0, 1]


def boot(func, n=5000, seed=42):
    """같은 구단의 4시즌은 서로 닮아 있으므로 구단 단위로 다시 뽑는다. func은 {열: 값 배열}을 받는다."""
    rng = np.random.default_rng(seed)
    cols = PARTS + ["합계", "승률"]
    cube = np.stack([g.sort_values("season")[cols].to_numpy(float) for _, g in team.groupby("팀명")])  # 구단 x 시즌 x 열
    out = []
    for _ in range(n):
        s = cube[rng.integers(0, len(cube), len(cube))]
        c = (s - s.mean(axis=0)).reshape(-1, len(cols))  # 시즌 평균 제거
        raw_mean = s.reshape(-1, len(cols)).mean(axis=0)
        out.append(func(dict(zip(cols, c.T)), dict(zip(cols, raw_mean))))
    return np.percentile(out, [2.5, 97.5], axis=0)


def b_share(c, part):
    return c[part] @ c["합계"] / (c["합계"] @ c["합계"])


def b_r(c, part):
    return c[part] @ c["승률"] / np.sqrt((c[part] @ c[part]) * (c["승률"] @ c["승률"]))


# ---------- 1선발: 경기당 4이닝 이상, 50이닝 이상 던진 투수 중 막은 점수 최다 ----------
st = full_p[(full_p.outs / 3 / full_p.G >= 4) & (full_p.outs >= 150)].copy()
st["foreign"] = st.playerId.isin(FOREIGN)
st["RA9"] = st.R / st.outs * 27
ace = st.sort_values("runs", ascending=False).groupby(KEY + ["foreign"]).head(1).pivot(index=KEY, columns="foreign", values=["선수명", "runs", "ERA"])

if __name__ == "__main__":
    pd.set_option("display.width", 220)
    print(f"\n외국인 선수 {len(FOREIGN)}명, 팀-시즌 {len(team)}개")
    print(f"외국인 비중: 이닝 {fp.outs.sum() / tp.outs.sum():.1%}, 타석 {fh.PA.sum() / th.PA.sum():.1%}")
    print(f"[검산] 투타 점수 합계 vs 실제 득실차 r = {np.corrcoef(cen(team, '합계'), cen(team, '득실차'))[0, 1]:.3f}, vs 승률 r = {r_win(team, '합계'):.3f}")
    print(f"[검산] 타자 점수 vs 실제 팀 득점 r = {np.corrcoef(cen(team, '타자'), cen(team, '득점'))[0, 1]:.3f}")

    print("\n[가설 1] 팀 간 전력 차이에서 차지하는 몫 / 승률과의 상관")
    lo, hi = boot(lambda c, m: [b_share(c, k) for k in PARTS])
    rl, rh = boot(lambda c, m: [b_r(c, k) for k in PARTS])
    for i, c in enumerate(PARTS):
        r = r_win(team, c)
        print(f"{c}: 몫 {share(team, c):.0%} ({lo[i]:.0%} ~ {hi[i]:.0%}) | 승률과 r = {r:.2f} ({rl[i]:.2f} ~ {rh[i]:.2f}), r² = {r * r:.2f}")
    print("시즌별 외국인 몫:", {int(s): f"{share(d, '외국인'):.0%}" for s, d in team.groupby("season")})
    print("구단을 하나씩 뺐을 때 외국인 몫:", {k: f"{share(team[team.팀명 != k], '외국인'):.0%}" for k in team.팀명.unique()})

    asia = set(prof.loc[prof["지명순위"].str.contains("아시아쿼터"), "playerId"])
    t2 = team.copy()
    moved = pd.concat([fp, fh])[lambda d: d.playerId.isin(asia)].groupby(KEY).runs.sum()
    t2["외국인"] -= t2.set_index(KEY).index.map(moved).to_series().fillna(0).to_numpy()
    print(f"아시아쿼터 {len(asia)}명을 국내로 옮겼을 때 외국인 몫: {share(t2, '외국인'):.0%}")
    hw = team[team.팀명 == "한화"].set_index("season")[["합계", "외국인", "외국인투수", "국내"]].loc[[2025, 2026]]
    print("한화 2025 -> 2026 변화:", hw.diff().iloc[1].round(1).to_dict())
    print("\n[가설 2] 팀별 외국인 1선발 vs 국내 1선발")
    both = ace.dropna()
    win = both[both[("runs", True)].astype(float) < both[("runs", False)].astype(float)]
    print(f"국내 1선발이 더 나은 팀-시즌: {len(win)} / {len(both)} (한쪽 선발이 기준 미달인 팀-시즌 {len(ace) - len(both)}개 제외)")
    print(win.to_string())
    top = st.sort_values("runs", ascending=False).groupby("season").head(10)
    print("시즌별 선발 상위 10명 중 외국인:", {int(k): int(v) for k, v in top.groupby("season").foreign.sum().items()}, f"합계 {top.foreign.sum()}/40")

    print("\n[가설 3] 외국인 투수 vs 외국인 타자")
    print("팀-시즌 평균 점수: 투수", round(team.외국인투수.mean(), 1), "/ 타자", round(team.외국인타자.mean(), 1))
    print("투수 합 > 타자 합:", int((team.외국인투수 > team.외국인타자).sum()), "/ 40")
    reg_p = full_p[full_p.playerId.isin(FOREIGN) & (full_p.outs >= 300)]
    reg_h = full_h[full_h.playerId.isin(FOREIGN - PITCHER) & (full_h.PA >= 400)]
    print(f"주전급 1인당 평균: 투수(100이닝+) {reg_p.runs.mean():.1f}점 (n={len(reg_p)}) / 타자(400타석+) {reg_h.runs.mean():.1f}점 (n={len(reg_h)})")
    d = boot(lambda c, m: [b_share(c, "외국인투수") - b_share(c, "외국인타자"), b_r(c, "외국인투수") - b_r(c, "외국인타자"), m["외국인투수"] - m["외국인타자"]])
    print(f"투수-타자 차이 95% 구간: 몫 {d[0][0]:.0%} ~ {d[1][0]:.0%}, 승률 상관 {d[0][1]:.2f} ~ {d[1][1]:.2f}, 평균 점수 {d[0][2]:.1f} ~ {d[1][2]:.1f}")

    ind = pd.concat([full_p[full_p.playerId.isin(FOREIGN)].assign(역할="투수"), full_h[full_h.playerId.isin(FOREIGN - PITCHER)].assign(역할="타자")])
    ind["runs"] = ind.runs.round(1)
    c = ["season", "팀명", "선수명", "역할", "runs", "ERA", "IP", "OPS", "HR", "PA"]
    print("\n[외국인 선수 상위 20]\n" + ind.sort_values("runs", ascending=False).head(20)[c].to_string(index=False))
    print("\n[외국인 선수 하위 8]\n" + ind.sort_values("runs").head(8)[c].to_string(index=False))
    names = ["네일", "폰세", "와이스", "디아즈", "오스틴", "힐리어드", "카스트로"]
    print("\n[관심 선수]\n" + ind[ind.선수명.isin(names)].sort_values(["선수명", "season"])[c].to_string(index=False))
    print("\n[팀-시즌]\n" + team.sort_values(["season", "승률"], ascending=[True, False])[KEY + ["승률", "득실차", "합계", "외국인", "외국인투수", "외국인타자", "국내"]].round(3).round({k: 1 for k in ["합계", "외국인", "외국인투수", "외국인타자", "국내"]}).to_string(index=False))
