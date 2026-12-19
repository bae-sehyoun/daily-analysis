# KBO 기록실 수비 기록(2023~2026 정규시즌) 중 내야수 전체와 KIA 전체를 data/defense.csv 로 저장
# 실행: python collect_defense.py
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "day003_foreign"))
import collect as c

c.CUR = f"{c.BASE}/Record/Player/Defense/Basic.aspx"
rows = []
for y in c.SEASONS:
    for suffix, label in (("ddlPos", "내야수"), ("ddlTeam", "KIA")):
        t = c.get(c.CUR)
        t = c.pick(t, c.form(t), "ddlSeason", value=str(y))
        t = c.pick(t, c.form(t), suffix, label=label)
        got = c.pages(t)
        print(y, label, len(got))
        rows += [dict(g, season=y) for g in got]
(HERE / "data").mkdir(exist_ok=True)
pd.DataFrame(rows).drop(columns="순위").drop_duplicates().to_csv(HERE / "data" / "defense.csv", index=False, encoding="utf-8-sig")
