"""내 의견에서 나온 질문 확인: 왜 바깥쪽인가, 바깥쪽 다음 가운데, 초반 바깥쪽, 류현진."""
import numpy as np
import pandas as pd
from league import HERE, SIDES, effect, load

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30); pd.set_option("display.unicode.east_asian_width", True)
d = load(); d["one"] = 1; d["count"] = d.balls.astype(str) + "-" + d.strikes.astype(str)
d["x"] = d.estimated_woba_using_speedangle.where(d.description == "hit_into_play")
d["hard"] = (d.launch_speed >= 95).where(d.x.notna())
d["hr"] = (d.events == "home_run").where(d.description == "hit_into_play")
d["called"] = d.description == "called_strike"

def table(x, by):
    g = x.groupby(by); o = pd.DataFrame({"투구": g.size(), "스윙률": g.swing.mean()*100, "헛스윙률": x[x.swing].groupby(by).whiff.mean()*100,
        "타구기대wOBA": g.x.mean()*1000, "강한타구%": g.hard.mean()*100, "타구중홈런%": g.hr.mean()*100, "루킹%": g.called.mean()*100, "투구100개당실점가치": g.delta_run_exp.mean()*100})
    return o.round(2)

print("[A] 위치별 결과"); print(table(d, "side").loc[SIDES])
print("스트라이크존 높이·폭 안의 공만"); z = d[(d.inside.abs() <= .83) & d.plate_z.between(d.sz_bot, d.sz_top)]; print(table(z, "side").loc[SIDES])
zp = z[z.side != "가운데"]; c = zp[zp.x.notna()]
print("존 안 타구 기대wOBA*100 차이(바깥쪽-몸쪽), 구종·손 맞춤", effect(c, c.side == "바깥쪽", c.x, ["pitch_type", "stand", "p_throws"]))

print("\n[B] 가운데 공, 직전 위치별"); m = d[(d.side == "가운데") & d.prev_side.isin(["몸쪽", "바깥쪽"])]; print(table(m, "prev_side"))
t = m.prev_side == "바깥쪽"; k = ["pitch_type", "stand", "p_throws", "count"]
for n, sel, y in (("헛스윙", m.swing, "whiff"), ("루킹스트라이크", m.one == 1, "called"), ("타구기대wOBA*100", m.x.notna(), "x"), ("강한타구", m.hard.notna(), "hard")):
    print(n, effect(m[sel], t[sel], m[sel][y], k))
i = d[(d.side == "몸쪽") & d.prev_side.isin(["몸쪽", "바깥쪽"])]; t = i.prev_side == "바깥쪽"
print("몸쪽 공, 직전 바깥쪽-직전 몸쪽:", "타구기대wOBA*100", effect(i[i.x.notna()], t[i.x.notna()], i[i.x.notna()].x, k), "강한타구", effect(i[i.x.notna()], t[i.x.notna()], i[i.x.notna()].hard, k))

print("\n[C] 선발투수의 상대 타자 순서별 바깥쪽 비율(%)")
def order(x):
    pa = x[["game_pk", "pitcher", "at_bat_number"]].drop_duplicates(); pa["bf"] = pa.groupby(["game_pk", "pitcher"]).cumcount() + 1
    return x.merge(pa)
o = order(d); n = o.groupby(["game_pk", "pitcher"]).agg(bf=("bf", "max"), first=("at_bat_number", "min")).reset_index()
o = o.merge(n[(n.bf >= 15) & (n["first"] <= 9)][["game_pk", "pitcher"]])
o["구간"] = pd.cut(o.bf, [0, 3, 9, 18, 99], labels=["첫 3명", "4~9번째", "10~18번째", "19번째~"])
print(pd.crosstab(o["구간"], o.side, normalize="index").mul(100).round(1)[SIDES].assign(투구=o.groupby("구간", observed=True).size()))
e = o[o.bf <= 18]; print("첫 3명 - 4~18번째, 같은 투수·타자방향·카운트", effect(e, e.bf <= 3, e.side == "바깥쪽", ["pitcher", "stand", "count"]))

print("\n[D] 류현진 MLB"); r = pd.concat([pd.read_csv(f, low_memory=False) for f in sorted((HERE/"ryu/data").glob("*.csv")) if f.stat().st_size > 1000], ignore_index=True)
years = r.groupby("game_year").size().to_dict(); inn = r[["game_pk", "at_bat_number", "inning"]].drop_duplicates(["game_pk", "at_bat_number"])
r = load(r).drop(columns="inning").merge(inn, on=["game_pk", "at_bat_number"]); r["count"] = r.balls.astype(str) + "-" + r.strikes.astype(str); print(years, "경기", r.game_pk.nunique())
r["이닝"] = np.where(r.inning >= 4, "4회~", r.inning.astype(str) + "회")
print(pd.crosstab(r["이닝"], r.side, normalize="index").mul(100).round(1)[SIDES].assign(투구=r.groupby("이닝").size()))
print("1회 - 나머지, 타자방향·카운트 맞춤", effect(r, r.inning == 1, r.side == "바깥쪽", ["stand", "count"]))
f = r[r["count"] == "0-0"]; print("초구만, 1회/나머지 바깥쪽 %", (f[f.inning == 1].side == "바깥쪽").mean()*100, (f[f.inning > 1].side == "바깥쪽").mean()*100, (f.inning == 1).sum())

print("\n[E] MLB 2026"); pa = d[d.events.notna()]; so = pa.events.isin(["strikeout", "strikeout_double_play"]).sum()
print("투구당 스윙률 %.1f%%, 스윙 중 컨택 %.1f%%" % (d.swing.mean()*100, 100 - d[d.swing].whiff.mean()*100), "| 삼진/타석 %.1f%% (%d/%d)" % (so/len(pa)*100, so, len(pa)))
walk = pa.events.isin(["walk"]).sum(); hr = (pa.events == "home_run").sum(); print("볼넷/타석 %.1f%%, 홈런/타석 %.1f%%" % (walk/len(pa)*100, hr/len(pa)*100))
k = pd.read_csv(HERE.parent/"day003_foreign/data/hitters.csv", encoding="utf-8-sig")
k = k[k.season == 2026]; t = pd.read_csv(HERE.parent/"day003_foreign/data/team_hitter.csv", encoding="utf-8-sig"); t = t[t.season == 2026]
print("KBO 2026: 선수 합계 타석 %d, 팀 합계 타석 %d (같아야 정상), 중복 %d" % (k.PA.sum(), t.PA.sum(), k.duplicated(["playerId", "팀명"]).sum()))
print("KBO 2026: 삼진/타석 %.1f%% (%d/%d), 볼넷/타석 %.1f%%, 홈런/타석 %.1f%%" % (k.SO.sum()/k.PA.sum()*100, k.SO.sum(), k.PA.sum(), (k.BB.sum()-k.IBB.sum())/k.PA.sum()*100, k.HR.sum()/k.PA.sum()*100))
