"""예상과 반대로 나온 결과가 기준을 바꿔도 남는지 확인."""
import numpy as np
import pandas as pd
from analyze import adjusted, data, game_boot, wilson
from prepare import THIRD

d = data()
g = d.groupby(["game_pk", "at_bat_number"])
d["prev_inside"] = g.inside.shift().where(g.pitch_number.diff() == 1)

print("[A] 몸쪽/바깥쪽 경계를 바꿨을 때, 바깥쪽 다음 몸쪽 vs 몸쪽 다음 몸쪽 헛스윙률")
for name, t in [("3등분(기본)", THIRD), ("절반", 0.0), ("플레이트 가장자리", 17/24)]:
    s = d[d.swing & (d.inside > t)]
    a, b = s[s.prev_inside < -t], s[s.prev_inside > t]
    print(f"{name}: {a.whiff.mean()*100:.1f}% ({a.whiff.sum()}/{len(a)}) vs {b.whiff.mean()*100:.1f}% ({b.whiff.sum()}/{len(b)})")

p = d[d.prev_side.notna() & d.side.notna()]
ins = p[p.side == "몸쪽"]
print("\n[B] 바깥쪽 다음 vs 그 외(몸쪽+가운데) 다음 몸쪽 공")
def diff(x):
    s = x[x.swing & (x.side == "몸쪽")]; a = s.prev_side == "바깥쪽"
    return (s[a].whiff.mean() - s[~a].whiff.mean())*100
print("차이 %.1f%%p" % diff(p), game_boot(p, diff).round(1))

print("\n[C] 몸쪽 공의 다른 결과, 직전 위치별 (%)")
print(ins.groupby("prev_side")[ins.columns].apply(lambda x: pd.Series({
    "투구": len(x), "스윙률": x.swing.mean()*100, "루킹스트라이크": (x.description == "called_strike").mean()*100,
    "헛스윙/투구": x.whiff.mean()*100, "평균 몸쪽거리(ft)": x.inside.mean(), "평균 높이(ft)": x.plate_z.mean()})).round(1))

print("\n[D] 2스트라이크: 풀카운트와 나머지의 직구 비율")
two = d[(d.strikes == 2) & d.pitch.notna()]
for n, x in [("풀카운트", two[two.balls == 3]), ("0-2, 1-2, 2-2", two[two.balls < 3])]:
    k = (x.pitch == "직구").sum(); print(n, f"{k}/{len(x)} = {k/len(x)*100:.1f}%", np.round(wilson(k, len(x)), 1))
f = lambda x: ((x[x.balls == 3].pitch == "직구").mean() - (x[x.balls < 3].pitch == "직구").mean())*100
print("차이 %.1f%%p" % f(two), game_boot(two, f).round(1))
