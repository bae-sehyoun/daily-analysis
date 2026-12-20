"""2026 MLB 정규시즌 전체 투구로 보는 카운트별 구종, 안팎 볼배합, 헛스윙."""
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
THIRD = 17 / 12 / 6  # 홈플레이트 3등분 경계(피트)
SIDES = ["바깥쪽", "가운데", "몸쪽"]
GROUP = {**dict.fromkeys(["FF", "SI", "FC"], "빠른 공"), **dict.fromkeys(["SL", "ST", "CU", "KC", "SV", "CS"], "휘는 공"),
         **dict.fromkeys(["CH", "FS", "FO", "SC"], "느린 공"), "KN": "너클볼"}
WHIFF = {"swinging_strike", "swinging_strike_blocked", "foul_tip"}
SWING = WHIFF | {"foul", "hit_into_play"}  # 번트 시도 제외

def raw():
    fs = sorted((HERE / "data" / "days").glob("*.csv"))
    return pd.concat([x for x in (pd.read_csv(f, low_memory=False) for f in fs) if len(x)], ignore_index=True)

def side(v, t=THIRD):
    return np.select([v.isna(), v > t, v < -t], [None, "몸쪽", "바깥쪽"], "가운데")

def load(d=None):
    d = raw() if d is None else d.copy()
    d = d.sort_values(["game_pk", "at_bat_number", "pitch_number"]).reset_index(drop=True)
    d["group"] = d.pitch_type.map(GROUP)  # 야수 등판 때의 느린 공(FA, EP) 등은 빈 값
    d["inside"] = np.where(d.stand == "R", -d.plate_x, d.plate_x)  # +가 타자 몸쪽
    d["side"] = side(d.inside)
    same = (d.game_pk.eq(d.game_pk.shift()) & d.at_bat_number.eq(d.at_bat_number.shift())
            & d.pitcher.eq(d.pitcher.shift()) & d.pitch_number.diff().eq(1))
    for c in ("inside", "side", "group"):
        d["prev_" + c] = d[c].shift().where(same)
    d["swing"], d["whiff"] = d.description.isin(SWING), d.description.isin(WHIFF)
    return d[d.group.notna() & d.side.notna() & d.balls.lt(4) & d.strikes.lt(3)].reset_index(drop=True)

def effect(x, treat, y, keys, B=300):
    """같은 조건(keys)끼리만 비교한 차이(%p)와 경기 단위 부트스트랩 95% 구간."""
    s = x.groupby(keys, observed=True).ngroup().to_numpy(); m = s.max() + 1
    a, y = treat.to_numpy(bool), y.to_numpy(float)
    g, games = pd.factorize(x.game_pk); rng = np.random.default_rng(5)
    def est(w):
        n1, n0 = np.bincount(s, w*a, m), np.bincount(s, w*~a, m)
        y1, y0 = np.bincount(s, w*a*y, m), np.bincount(s, w*~a*y, m)
        ok = (n1 > 0) & (n0 > 0); n1, n0, y1, y0 = n1[ok], n0[ok], y1[ok], y0[ok]
        k = n1*n0/(n1+n0); return ((y1/n1 - y0/n0)*k).sum()/k.sum()*100
    b = [est(rng.multinomial(len(games), np.full(len(games), 1/len(games)))[g].astype(float)) for _ in range(B)]
    return "%+.1f%%p [%+.1f, %+.1f]" % (est(np.ones(len(x))), *np.percentile(b, [2.5, 97.5]))

def pct(a, b):
    t = pd.crosstab(a, b); return (t.div(t.sum(axis=1), axis=0)*100).round(1).assign(투구=t.sum(axis=1))

if __name__ == "__main__":
    pd.set_option("display.width", 200); pd.set_option("display.unicode.east_asian_width", True)
    r = raw(); key = ["game_pk", "at_bat_number", "pitch_number"]
    print("[0] 검사: 투구 %d, 경기 %d, 투수 %d, 중복 %d, %s~%s" % (len(r), r.game_pk.nunique(), r.pitcher.nunique(), r.duplicated(key).sum(), r.game_date.min(), r.game_date.max()))
    per = r.groupby("game_pk").size(); print("경기당 투구 최소/중앙/최대", per.min(), per.median(), per.max())
    d = load(r); hb = d[d.description == "hit_by_pitch"]
    print("분석 대상 %d (%.1f%%), 몸에 맞는 공 %d개 중 몸쪽 %.1f%%" % (len(d), len(d)/len(r)*100, len(hb), (hb.side == "몸쪽").mean()*100))
    d["count"] = d.balls.astype(str) + "-" + d.strikes.astype(str); d["fast"] = d.group == "빠른 공"; d["ff"] = d.pitch_type == "FF"

    print("\n[1] 카운트별 구종(%)"); print(pct(d["count"], d.group).join((d.groupby("count").ff.mean()*100).round(1).rename("그중 포심")))
    two = d[d.strikes == 2]; full = two.balls == 3
    print("2스트라이크 빠른 공: 풀카운트 %.1f%%, 나머지 %.1f%%" % (two[full].fast.mean()*100, two[~full].fast.mean()*100))
    print("같은 투수·타자방향끼리 차이", effect(two, full, two.fast, ["pitcher", "stand"]))

    p = d[d.prev_side.notna()].copy()
    print("\n[2] 직전 위치(행) -> 이번 위치(열), %%, 직전 공이 있는 투구 %d" % len(p)); print(pct(p.prev_side, p.side).loc[SIDES, SIDES + ["투구"]])
    for h in "RL": print("타자", h); print(pct(p[p.stand == h].prev_side, p[p.stand == h].side).loc[SIDES, SIDES + ["투구"]])
    q = p[p.prev_side != "가운데"].assign(one=1); t = q.prev_side == "바깥쪽"
    print("이번 공이 몸쪽일 확률, 직전 바깥쪽 - 직전 몸쪽:", effect(q, t, q.side == "몸쪽", ["one"]))
    print("  같은 투수·타자방향·카운트끼리:", effect(q, t, q.side == "몸쪽", ["pitcher", "stand", "count"]))

    s = p[p.swing].copy()
    print("\n[3] 헛스윙률(%), 행=직전 위치, 열=이번 위치")
    print((s.pivot_table(index="prev_side", columns="side", values="whiff", aggfunc="mean")*100).round(1).loc[SIDES, SIDES])
    print(s.pivot_table(index="prev_side", columns="side", values="whiff", aggfunc="size").loc[SIDES, SIDES])
    s["xb"], s["zb"] = (s.inside*4).round().clip(-8, 8), (s.plate_z*3).round().clip(0, 14)
    base = ["pitch_type", "stand", "p_throws", "count"]
    for now, other in (("몸쪽", "바깥쪽"), ("바깥쪽", "몸쪽")):
        x = s[(s.side == now) & s.prev_side.isin(["몸쪽", "바깥쪽"])]; t = x.prev_side == other
        print(f"{other} 다음 {now} vs {now} 다음 {now}: {x[t].whiff.mean()*100:.1f}% ({t.sum()}) vs {x[~t].whiff.mean()*100:.1f}% ({(~t).sum()})")
        print("  그냥 비교", effect(x, t, x.whiff, ["side"]))
        print("  구종·손·카운트 맞춤", effect(x, t, x.whiff, base))
        print("  + 공이 온 자리까지 맞춤", effect(x, t, x.whiff, ["pitch_type", "stand", "p_throws", "strikes", "xb", "zb"]))
        print("  같은 투수·구종·타자방향·스트라이크", effect(x, t, x.whiff, ["pitcher", "pitch_type", "stand", "strikes"]))
        for g in ("빠른 공", "휘는 공", "느린 공"):
            m = x.group == g; print("   ", g, f"{x[m & t].whiff.mean()*100:.1f}% vs {x[m & ~t].whiff.mean()*100:.1f}%", effect(x[m], t[m], x[m].whiff, base))
    print("\n[4] 몸쪽/바깥쪽 경계를 바꿨을 때, 바깥쪽 다음 몸쪽의 효과(구종·손·카운트 맞춤)")
    for n, c in (("절반", 0.0), ("3등분(기본)", THIRD), ("플레이트 가장자리", 17/24)):
        x = s[(s.inside > c) & (s.prev_inside.abs() > c)]; t = x.prev_inside < 0
        print(n, f"{x[t].whiff.mean()*100:.1f}% vs {x[~t].whiff.mean()*100:.1f}%", effect(x, t, x.whiff, base))
