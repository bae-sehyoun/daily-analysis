# 결과를 보고 생긴 질문 3개: 출전 시간당 기여, 한화의 하락, 투수 vs 타자
# 실행: python follow_up.py
import numpy as np
import pandas as pd
from foreign import FOREIGN, KEY, PITCHER, cen, fh, fp, full_h, full_p, h, p, prof, team, th, tp

pos = prof.set_index("playerId")["포지션"].str.extract(r"^(투수|포수|내야수|외야수)")[0]
isf = lambda d: d.playerId.isin(FOREIGN)
bat = h[~h.playerId.isin(PITCHER)]

print("[질문 1] 같은 시간을 뛰었을 때 누가 더 기여했나")
fo, fr, fpa, fb = fp.outs.sum(), fp.runs.sum(), fh.PA.sum(), fh.runs.sum()
do, dr, dpa, db = tp.outs.sum() - fo, tp.runs.sum() - fr, th.PA.sum() - fpa, th.runs.sum() - fb
print(f"투수 100이닝당: 외국인 {fr / fo * 300:+.1f}점 / 국내 {dr / do * 300:+.1f}점")
print(f"타자 500타석당: 외국인 {fb / fpa * 500:+.1f}점 / 국내 {db / dpa * 500:+.1f}점")
t = team.merge(fp.groupby(KEY).outs.sum().rename("fo").reset_index(), on=KEY).merge(fh.groupby(KEY).PA.sum().rename("fpa").reset_index(), on=KEY)
t = t.astype({"fo": float, "fpa": float})
rp = (t.외국인투수 / t.fo > t.국내투수 / (t.outs - t.fo)).sum()
rb = (t.외국인타자 / t.fpa > t.국내타자 / (t.PA - t.fpa)).sum()
print(f"외국인이 국내보다 나은 팀-시즌: 투수 {rp}/40, 타자 {rb}/40")
# 팀 전체 기여 중 비중: '대체 선수(2군급)'보다 얼마나 나은가로 바꿔야 합계가 0이 되지 않는다
for wp in (0.25, 0.30, 0.35):
    pool = (0.5 - wp) * 144 * 10  # 팀당 대체 수준 대비 점수 (10점 = 1승)
    f_val = t.외국인.mean() + pool * (0.43 * fo / tp.outs.sum() + 0.57 * fpa / th.PA.sum())
    print(f"대체 선수 팀 승률 {wp:.2f} 가정: 팀 기여 중 외국인 {f_val / pool:.0%}")
both = pd.concat([full_p[KEY + ["선수명", "playerId", "runs"]], full_h[~full_h.playerId.isin(PITCHER)][KEY + ["선수명", "playerId", "runs"]]])
top = both.sort_values("runs", ascending=False).groupby(KEY).head(1)
print(f"팀에서 기여 1위가 외국인: {isf(top).sum()}/40")
reg = pd.concat([full_p[full_p.outs >= 300], full_h[(full_h.PA >= 400) & ~full_h.playerId.isin(PITCHER)]])
print("주전급 한 시즌 평균:", {("외국인" if k else "국내"): round(v, 1) for k, v in reg.groupby(isf(reg)).runs.mean().items()})

print("\n[질문 2] 한화 2025 -> 2026")
x = t[t.팀명 == "한화"].set_index("season").drop(columns="팀명").astype(float).loc[[2025, 2026]]
share_time = (x.fo / x.outs + x.fpa / x.PA) / 2
n = lambda s, f: len(set(both[(both.season == s) & (both.팀명 == "한화") & (isf(both) == f)].playerId))
print("뛴 선수 수:", {s: f"외국인 {n(s, True)} / 국내 {n(s, False)}" for s in (2025, 2026)})
print("외국인 출전 비중(이닝과 타석 비중의 평균):", share_time.round(3).to_dict())
d = x.loc[2026] - x.loc[2025]
print(f"하락 {d.합계:.0f}점 = 외국인 {d.외국인:.0f} + 국내 {d.국내:.0f}")
sf = share_time.mean()
print(f"출전 비중 {sf:.0%}인 외국인이 하락의 {d.외국인 / d.합계:.0%} -> 같은 출전 시간당 국내의 {(d.외국인 / sf) / (d.국내 / (1 - sf)):.1f}배")
print("국내:", {"투수": round(float(d.국내투수), 1), "타자": round(float(d.국내타자), 1)}, "| 외국인:", {"투수": round(float(d.외국인투수), 1), "타자": round(float(d.외국인타자), 1)})
hw = both[both.팀명 == "한화"].pivot_table(index=["playerId", "선수명"], columns="season", values="runs", aggfunc="sum")[[2025, 2026]].fillna(0)
hw["변화"] = hw[2026] - hw[2025]
hw["외국인"] = hw.index.get_level_values(0).isin(FOREIGN)
print(hw.sort_values("변화").head(10).round(1).to_string())

print("\n[질문 3] 리그 전체: 투수 vs 타자")
def stats(d):
    c = {k: cen(d, k).to_numpy(float) for k in ("투수", "타자", "합계", "승률", "득점", "실점")}
    r = lambda a, b: c[a] @ c[b] / np.sqrt((c[a] @ c[a]) * (c[b] @ c[b]))
    s = lambda a: c[a] @ c["합계"] / (c["합계"] @ c["합계"])
    return [s("투수"), s("타자"), r("투수", "승률"), r("타자", "승률"), s("투수") - s("타자"), r("투수", "승률") - r("타자", "승률")]
rng = np.random.default_rng(42)
bl = [g for _, g in team.groupby("팀명")]
bs = np.percentile([stats(pd.concat([bl[i] for i in rng.integers(0, 10, 10)])) for _ in range(1000)], [2.5, 97.5], axis=0)
for k, v, a, b in zip(["투수 몫(수비 포함)", "타자 몫", "투수-승률 r", "타자-승률 r", "몫 차이", "r 차이"], stats(team), *bs):
    print(f"{k}: {v:.2f} ({a:.2f} ~ {b:.2f})")
X = np.column_stack([cen(team, "투수"), cen(team, "타자")]).astype(float)
b = np.linalg.lstsq(X, (cen(team, "승률") * 144).to_numpy(float), rcond=None)[0]
print(f"10점의 가치: 투수 쪽 {b[0] * 10:.2f}승, 타자 쪽 {b[1] * 10:.2f}승")

print("\n포지션별 몫과 승률 상관 (타격·투구만, 수비 제외 / 시즌 중 이적한 국내 선수는 마지막 팀에 포함)")
p2 = p.copy()
p2["구분"] = np.where(p2.outs.astype(float) / 3 / full_p.G.reindex(p2.index).fillna(5) >= 4, "선발", "구원")
h2 = bat.assign(구분=bat.playerId.map(pos))
for name, g in pd.concat([p2, h2]).groupby("구분"):
    m = team[KEY + ["합계", "승률"]].merge(g.groupby(KEY).runs.sum().astype(float).reset_index(), on=KEY, how="left").fillna(0)
    a, tot, w = cen(m, "runs"), cen(m, "합계"), cen(m, "승률")
    print(f"{name}: 몫 {(a * tot).sum() / (tot ** 2).sum():.0%}, 승률과 r = {np.corrcoef(a, w)[0, 1]:.2f}, 팀 간 표준편차 {a.std():.0f}점")

print("\n개인 1명: 주전급 전체(국내+외국인)")
for name, d in [("투수 100이닝+", full_p[full_p.outs >= 300]), ("타자 400타석+", full_h[(full_h.PA >= 400) & ~full_h.playerId.isin(PITCHER)])]:
    print(f"{name}: {len(d)}개, 평균 {d.runs.mean():.1f}, 표준편차 {d.runs.std():.1f}, 시즌별 상위 10명 평균 {d.sort_values('runs').groupby('season').tail(10).runs.mean():.1f}")

print("\n올해 성적으로 다음 해 승률을 예측할 수 있나 (30쌍)")
s = team.assign(투=cen(team, "투수"), 타=cen(team, "타자"), 승=cen(team, "승률")).set_index(KEY)
nx = s.reset_index().assign(season=lambda d: d.season - 1).set_index(KEY)[["투", "타", "승"]].add_prefix("다음")
j = s.join(nx, how="inner")
print(f"올해 투수 -> 내년 승률 r = {j.투.corr(j.다음승):.2f}, 올해 타자 -> 내년 승률 r = {j.타.corr(j.다음승):.2f}")
print(f"해마다 유지되는 정도: 투수 r = {j.투.corr(j.다음투):.2f}, 타자 r = {j.타.corr(j.다음타):.2f}")

print("\n[질문 4] 외국인 한 자리: 투수 vs 타자, 그리고 곽빈")
rp = full_p[isf(full_p) & (full_p.outs >= 300)]
rh = full_h[isf(full_h) & ~full_h.playerId.isin(PITCHER) & (full_h.PA >= 400)]
for name, d in [("투수", rp), ("타자", rh)]:
    print(f"주전급 외국인 {name}: 평균 {d.G.mean():.0f}경기, 나온 경기당 {d.runs.sum() / d.G.sum():+.2f}점, 시즌 {d.runs.mean():+.1f}점 (중앙값 {d.runs.median():+.1f})")
from foreign import st
for y, g in st.groupby("season"):
    g = g.sort_values("runs", ascending=False).reset_index(drop=True)
    k = g[g.선수명 == "곽빈"]
    if len(k):
        r = k.iloc[0]
        print(f"{y} 곽빈: {r.runs:+.1f}점, ERA {r.ERA}, 선발 {len(g)}명 중 {k.index[0] + 1}위 (국내 {int((~g.foreign[:k.index[0] + 1]).sum())}위)")
