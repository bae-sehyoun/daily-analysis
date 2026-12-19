# 김도영의 3루 수비까지 넣으면 결론이 바뀔까? (대략적인 추정)
# 데이터: python collect_defense.py / 실행: python defense.py
from pathlib import Path

import numpy as np
import pandas as pd
from gwak_vs_kim import KIM, fip_runs, gwak, runs
from foreign import outs

d = pd.read_csv(Path(__file__).parent / "data" / "defense.csv", dtype={"playerId": str}).drop_duplicates(["season", "playerId", "팀명", "POS"])
d["inn"] = d.IP.map(outs) / 3
t = d[d.POS == "3루수"].copy()
t["plays"] = t.PO + t.A
lg = t.groupby("season")[["plays", "E", "inn"]].sum()
for c in ("plays", "E"):
    t[c + "_diff"] = t[c] - t.season.map(lg[c] / lg.inn) * t.inn
# 점수 환산값은 MLB에서 흔히 쓰는 어림값: 아웃 1개 더 = 0.8점, 실책 1개 = 0.5점, 3루수 포지션 = 162경기당 2.5점
t["범위점수"], t["실책점수"], t["포지션"] = t.plays_diff * 0.8, -t.E_diff * 0.5, t.inn / (162 * 9) * 2.5

if __name__ == "__main__":
    k = t[t.playerId == KIM].set_index("season")
    print("[김도영 3루 수비] 같은 이닝의 리그 평균 3루수와 비교\n" + k[["inn", "plays", "plays_diff", "E", "E_diff", "범위점수", "실책점수", "포지션"]].round(1).to_string())
    o = t[(t.팀명 == "KIA") & (t.playerId != KIM)].groupby("season")[["plays", "inn"]].sum()
    print("9이닝당 처리(자살+보살):", {int(y): f"김도영 {k.plays[y] / k.inn[y] * 9:.2f} / KIA 다른 3루수 {o.plays[y] / o.inn[y] * 9:.2f} / 리그 {lg.plays[y] / lg.inn[y] * 9:.2f}" for y in k.index})
    r = t[t.inn >= 400].assign(rf=lambda x: x.plays_diff / x.inn, er=lambda x: x.E_diff / x.inn)
    n = r.assign(season=r.season - 1)[["season", "playerId", "rf", "er"]]
    j = r.merge(n, on=["season", "playerId"], suffixes=("", "_n"))
    print(f"믿을 만한가: 3루수 400이닝 이상 {len(j)}쌍의 이듬해 상관 - 처리 r = {j.rf.corr(j.rf_n):.2f}, 실책 r = {j.er.corr(j.er_n):.2f}")
    print(f"주전 3루수(400이닝+) 범위점수 표준편차 {r.범위점수.std():.0f}점, 최소 {r.범위점수.min():.0f}, 최대 {r.범위점수.max():.0f}")
    print("\n[2026년 종합] 곽빈", round(runs.loc[2026, "곽빈"], 1), "/ 수비 영향을 줄인 곽빈", round(fip_runs(gwak.reset_index()).iloc[-1], 1))
    b, x = runs.loc[2026, "김도영"], k.loc[2026]
    print(f"김도영 타격만 {b:.1f} / 실책+포지션 {b + x.실책점수 + x.포지션:.1f} / 범위까지(과대평가 가능) {b + x.범위점수 + x.포지션:.1f}")
    print(f"곽빈이 앞서려면 김도영의 수비가 {b - runs.loc[2026, '곽빈']:.1f}점 넘게 손해여야 한다")
    print("\n[4시즌 실책+포지션 점수]", (k.실책점수 + k.포지션).round(1).to_dict())
