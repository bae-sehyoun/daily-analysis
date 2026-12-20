"""예상 3가지 검증: 카운트별 구종, 바깥쪽 다음 위치, 바깥쪽->몸쪽 헛스윙."""
import numpy as np
import pandas as pd
from prepare import load

SWING = {"swinging_strike", "swinging_strike_blocked", "foul_tip", "foul", "hit_into_play"}
WHIFF = {"swinging_strike", "swinging_strike_blocked", "foul_tip"}  # 번트 시도는 제외
NAMES = {"FF": "직구", "CH": "체인지업", "CU": "커브", "SL": "슬라이더", "SI": "싱커"}
SIDES = ["몸쪽", "가운데", "바깥쪽"]

def wilson(k, n, z=1.96):
    if n == 0:
        return np.nan, np.nan
    p = k / n
    c, h = p + z*z/(2*n), z*np.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return (c-h)/(1+z*z/n)*100, (c+h)/(1+z*z/n)*100

def data():
    d = load()
    d["pitch"] = d.pitch_type.map(NAMES)
    d["swing"] = d.description.isin(SWING)
    d["whiff"] = d.description.isin(WHIFF)
    return d

def whiff_row(x):
    s = x[x.swing]; k, n = int(s.whiff.sum()), len(s)
    lo, hi = wilson(k, n)
    return pd.Series({"투구": len(x), "스윙": n, "헛스윙": k, "헛스윙률": k/n*100 if n else np.nan, "하한": lo, "상한": hi})

def adjusted(d, keys, rng=None):
    """몸쪽 공에서 (직전 바깥쪽 - 직전 몸쪽) 헛스윙률 차이를 keys 조합별로 구해 가중평균."""
    s = d[d.swing & (d.side == "몸쪽") & d.prev_side.isin(["바깥쪽", "몸쪽"])]
    t = s.assign(a=s.prev_side == "바깥쪽").groupby(keys + ["a"]).whiff.agg(["sum", "size"]).unstack("a").dropna()
    n1, n0 = t["size"][True], t["size"][False]
    w = n1*n0/(n1+n0)
    return ((t["sum"][True]/n1 - t["sum"][False]/n0)*w).sum()/w.sum()*100, int((n1+n0).sum())

def game_boot(d, f, B=2000):
    rng = np.random.default_rng(5); parts = [x for _, x in d.groupby("game_pk")]
    v = [f(pd.concat([parts[i] for i in rng.integers(0, len(parts), len(parts))])) for _ in range(B)]
    return np.nanpercentile(v, [2.5, 97.5])

def mix(d, key):
    t = pd.crosstab(d[key], d.pitch)
    out = (t.div(t.sum(axis=1), axis=0)*100).round(1); out["투구"] = t.sum(axis=1)
    return out[[c for c in NAMES.values() if c in out] + ["투구"]]

if __name__ == "__main__":
    pd.set_option("display.width", 200); pd.set_option("display.unicode.east_asian_width", True)
    d = data(); p = d[d.prev_side.notna() & d.side.notna()]
    print("[1] 카운트별 구종 비율(%)"); print(mix(d, "count")); print(mix(d, "state"))
    for h in "RL": print("2스트라이크, 타자", h); print(mix(d[(d.strikes == 2) & (d.stand == h)], "count"))
    print("\n[2] 직전 위치(행) -> 이번 위치(열), %")
    for lab, x in [("전체", p), ("우타", p[p.stand == "R"]), ("좌타", p[p.stand == "L"])]:
        t = pd.crosstab(x.prev_side, x.side).loc[SIDES, SIDES]
        print(lab); print((t.div(t.sum(axis=1), axis=0)*100).round(1).assign(투구=t.sum(axis=1)))
    def gap(x):
        i = x.side == "몸쪽"; a = x.prev_side == "바깥쪽"
        return (i[a].mean() - i[~a].mean())*100
    print("몸쪽 비율 차이(직전 바깥쪽 - 그 외) %.1f%%p, 95%% 구간" % gap(p), game_boot(p, gap).round(1))
    print("\n[3] 몸쪽 공의 헛스윙률, 직전 위치별")
    ins = p[p.side == "몸쪽"]
    for lab, x in [("전체", ins), ("우타", ins[ins.stand == "R"]), ("좌타", ins[ins.stand == "L"])]:
        print(lab); print(x.groupby("prev_side")[x.columns].apply(whiff_row).round(1))
    print("직전 위치별 몸쪽 공의 구종"); print(mix(ins, "prev_side"))
    print("몸쪽 공 구종별"); print(ins.groupby(["pitch", "prev_side"])[ins.columns].apply(whiff_row).round(1))
    for keys in (["game_year"], ["pitch"], ["pitch", "stand"], ["pitch", "stand", "strikes"]):
        e, n = adjusted(p, keys)
        print("보정", keys, "차이 %.1f%%p (스윙 %d)" % (e, n), game_boot(p, lambda x: adjusted(x, keys)[0], 1000).round(1))
    print("\n[4] 참고: 구종 변화와 헛스윙(모든 위치)")
    q = p[p.prev_type.notna()].assign(변화=lambda x: np.where(x.prev_type == x.pitch_type, "같은 구종", "다른 구종"))
    print(q.groupby("변화")[q.columns].apply(whiff_row).round(1))
    print(d.groupby("pitch")[d.columns].apply(whiff_row).round(1))
    print(d.groupby("side")[d.columns].apply(whiff_row).round(1))
    print("description:", d.description.value_counts().to_dict())
