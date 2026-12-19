# 곽빈과 김도영 중 누구를 영입하는 게 더 효율적일까? (KBO 2023~2026 정규시즌)
# 데이터: day003_foreign/collect.py 로 받은 day003_foreign/data/*.csv
# 실행: python gwak_vs_kim.py
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "day003_foreign"))
from foreign import FOREIGN, PITCHER, full_h, full_p, prof

GWAK, KIM = "68220", "52605"
WIN = 0.09  # Day 3: 10점 = 약 0.9승
SALARY_2026 = {"곽빈": 3.05, "김도영": 2.5}  # 억 원, KBO 선수 프로필
KIM_2027 = 8.0  # 억 원, 세계일보 2026-12-13 보도. 곽빈의 2027년 연봉은 보도를 찾지 못함

P = full_p.assign(vol=full_p.outs / 3)  # vol = 이닝
H = full_h[~full_h.playerId.isin(PITCHER)].assign(vol=lambda d: d.PA)  # vol = 타석
pos = prof.set_index("playerId")["포지션"].str.extract(r"^(투수|포수|내야수|외야수)")[0]

# ---------- 1. 한 시즌 ----------
gwak, kim = P[P.playerId == GWAK].set_index("season"), H[H.playerId == KIM].set_index("season")
runs = pd.DataFrame({"곽빈": gwak.runs, "김도영": kim.runs}).astype(float)


def fip_runs(d):
    """투수가 직접 통제하는 홈런·사사구·삼진만으로 다시 계산한 점수 (수비와 타구 운의 영향을 줄임)"""
    core = lambda x: (13 * x.HR + 3 * (x.BB + x.HBP) - 2 * x.SO).astype(float)
    s = full_p.groupby("season")[["HR", "BB", "HBP", "SO", "outs"]].sum()
    return (d.season.map(core(s) / s.outs) * d.outs - core(d)) / 9


# ---------- 3. 2027년 기대치: Marcel 방식 ----------
# 최근 3년을 가중 평균하고, 리그 평균(0점) 기록을 섞어 한 해 반짝한 성적을 깎는다. 출전량도 최근 2년으로 예상한다.
# 가중치와 상수는 Tom Tango의 Marcel 값(MLB 기준) 그대로. 나이 보정은 넣지 않았다.
MARCEL = {"투수": dict(w=(3, 2, 1), mix=134, base=60), "타자": dict(w=(5, 4, 3), mix=1200, base=200)}


def marcel(d, year, role):
    """year 직전 3년 기록으로 year의 점수와 출전량을 예측. 기록이 없는 해는 0으로 둔다."""
    c = MARCEL[role]
    r, v = (d.pivot(index="playerId", columns="season", values=k).astype(float).reindex(columns=range(year - 3, year)).fillna(0) for k in ("runs", "vol"))
    num = sum(w * r[year - 1 - i] for i, w in enumerate(c["w"]))
    den = sum(w * v[year - 1 - i] for i, w in enumerate(c["w"])) + c["mix"]
    play = 0.5 * v[year - 1] + 0.1 * v[year - 2] + c["base"]
    return pd.DataFrame({"pred": num / den * play, "play": play})


def backtest(d, role, cut):
    """2025년 주전이던 국내 선수의 2026년을 예측해 실제와 비교. 2026년 기록이 없는 선수는 뺀다."""
    reg = d[(d.season == 2025) & (d.vol >= cut) & ~d.playerId.isin(FOREIGN)].playerId
    m = marcel(d, 2026, role).loc[reg].join(d[d.season == 2026].set_index("playerId").runs.astype(float))
    return m.dropna(), int(m.runs.isna().sum())


mp, mh = marcel(P, 2027, "투수").loc[GWAK], marcel(H, 2027, "타자").loc[KIM]
PRED = {"곽빈": mp.pred, "김도영": mh.pred}
bp, np_out = backtest(P, "투수", 100)
bh, nh_out = backtest(H, "타자", 300)


def simulate(n=100_000, seed=42):
    rng = np.random.default_rng(seed)
    e = lambda b: (b.runs - b.pred).to_numpy()
    return {"곽빈": mp.pred + rng.choice(e(bp), n), "김도영": mh.pred + rng.choice(e(bh), n)}


# ---------- 4. 팀별 가치: 이 선수가 있을 때 - 같은 팀의 다른 국내 선수가 그 자리를 채울 때 ----------
Y = 2026
SP = P[(P.season == Y) & (P.vol / P.G >= 3) & (P.vol >= 30) & ~P.playerId.isin(FOREIGN | {GWAK})]
INF = H[(H.season == Y) & (H.playerId.map(pos) == "내야수") & ~H.playerId.isin(FOREIGN | {KIM})]


def team_value(team=None, worst=False):
    out = {}
    for name, d, me, cut in [("곽빈", SP, gwak.loc[Y], 50), ("김도영", INF, kim.loc[Y], 200)]:
        d = d if team is None else d[d.팀명 == team]
        if worst:  # 주전급(50이닝/200타석 이상) 중 가장 부진한 선수를 대신한다고 가정
            d = d[d.vol >= cut].assign(rate=lambda x: x.runs.astype(float) / x.vol.astype(float))
            fill = d.groupby("팀명").rate.min().mean() * me.vol
        else:
            fill = d.runs.sum() / d.vol.sum() * me.vol
        out[name] = (fill, me.runs - fill)
    return out


TEAMS = {"평균적인 팀": None, "KIA": "KIA", "두산": "두산"}

if __name__ == "__main__":
    print("[1] 한 시즌: 리그 평균 대비 점수\n" + runs.round(1).to_string())
    g, k = runs.loc[Y]
    print(f"2026년: 곽빈 {g:+.1f}점(약 {g * WIN:.1f}승), 김도영 {k:+.1f}점(약 {k * WIN:.1f}승), 차이 {k - g:.1f}점(약 {(k - g) * WIN:.1f}승)")
    print(f"나온 경기당: 곽빈 {g / gwak.G[Y]:.2f}점, 김도영 {k / kim.G[Y]:.2f}점")
    print("4시즌 합계:", runs.sum().round(1).to_dict())
    print("곽빈을 홈런·사사구·삼진만으로 계산:", fip_runs(gwak.reset_index()).round(1).tolist(), "(2023~2026)")

    print("\n[2] 연봉 1억 원당 점수")
    for n in runs:
        print(f"2026년 {n}: {runs.loc[Y, n]:.1f}점 / {SALARY_2026[n]}억 = {runs.loc[Y, n] / SALARY_2026[n]:.1f}점")
    eff = PRED["김도영"] / KIM_2027
    print(f"2027년 김도영: 기대 {PRED['김도영']:.1f}점 / {KIM_2027:.0f}억 = {eff:.1f}점")
    print(f"2027년 곽빈: 연봉이 {PRED['곽빈'] / eff:.1f}억 원보다 적으면 김도영보다 가성비가 좋다 (기대 {PRED['곽빈']:.1f}점 기준)")
    print(f"   2026년 성적을 둘 다 그대로 반복하면 기준선은 {g / (k / KIM_2027):.1f}억 원")

    print("\n[3] 2027년 기대치 (Marcel 방식)")
    print(f"곽빈 {mp.pred:.1f}점 (예상 {mp.play:.0f}이닝), 김도영 {mh.pred:.1f}점 (예상 {mh.play:.0f}타석)")
    for n, b, o in [("투수", bp, np_out), ("타자", bh, nh_out)]:
        e = b.runs - b.pred
        print(f"검증 {n}: 2025년 주전 국내 {len(b)}명(2026년 기록 없는 {o}명 제외), 예측-실제 r = {b.pred.corr(b.runs):.2f}, 평균 오차 {e.mean():+.1f}, RMSE {np.sqrt((e ** 2).mean()):.1f} (모두 0점으로 예측하면 {np.sqrt((b.runs ** 2).mean()):.1f})")
    s = simulate()
    d = s["김도영"] - s["곽빈"]
    for n in s:
        print(f"{n} 80% 구간: {np.percentile(s[n], 10):.0f} ~ {np.percentile(s[n], 90):.0f}점")
    print(f"2027년 김도영이 앞설 확률 {np.mean(d > 0):.0%}, 차이 80% 구간 {np.percentile(d, 10):.0f} ~ {np.percentile(d, 90):.0f}점")
    print("김도영이 매년 2025년처럼 다칠 확률을 p로 두면 (건강: 2024·2026 평균, 부상: 2025년 기록)")
    fit, hurt = runs.김도영[[2024, 2026]].mean(), runs.김도영[2025]
    gm = runs.곽빈[[2024, 2025, 2026]].mean()
    for q in (0, 1 / 3, 0.5):
        print(f"   p={q:.0%}: {fit * (1 - q) + hurt * q:.1f}점")
    print(f"   곽빈 최근 3년 평균 {gm:.1f}점 -> p가 {(fit - gm) / (fit - hurt):.0%}를 넘어야 곽빈이 앞선다")
    print("해외 진출 전까지 쓸 수 있는 시즌(보도 기준): 곽빈 2027 (1년), 김도영 2027~2028 또는 2029 (2~3년)")
    print(f"   2027년 기대치를 그대로 곱하면 곽빈 {mp.pred:.0f}점(FA까지 2년이면 {mp.pred * 2:.0f}점), 김도영 {mh.pred * 2:.0f} ~ {mh.pred * 3:.0f}점")

    print("\n[4] 팀별 가치: 2026년 성적 - 같은 팀의 다른 국내 선발/내야수가 같은 이닝/타석을 채웠을 때")
    for w in (False, True):
        print("(민감도) 주전급 중 가장 부진한 선수를 대신하면" if w else "(기본) 다른 국내 선수들의 평균으로 채우면")
        for label, t in TEAMS.items():
            v = team_value(t, w)
            print(f"{label}: " + ", ".join(f"{n} {b:+.1f}점(약 {b * WIN:.1f}승, 대신 채우는 선수 {a:+.1f})" for n, (a, b) in v.items()) + f" | 김도영-곽빈 {v['김도영'][1] - v['곽빈'][1]:+.1f}")
    for t in ("KIA", "두산"):
        a, b = SP[SP.팀명 == t], INF[INF.팀명 == t]
        print(f"{t} 비교 대상: 선발 {', '.join(a.선수명)} ({a.vol.sum():.0f}이닝) / 내야수 {len(b)}명 ({b.vol.sum():.0f}타석)")
