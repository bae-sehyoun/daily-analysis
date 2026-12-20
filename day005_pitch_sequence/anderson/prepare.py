"""투구 위치를 타자 기준 몸쪽/가운데/바깥쪽으로 나누고, 같은 타석의 직전 공을 붙인다."""
from pathlib import Path
import numpy as np
import pandas as pd

DATA = Path(__file__).parent / "data" / "anderson_statcast.csv"
THIRD = 17 / 12 / 6  # 홈플레이트(17인치)를 3등분한 경계, 피트

def load(year=2026):
    d = pd.read_csv(DATA)
    d = d[d.game_year == year].sort_values(["game_pk", "at_bat_number", "pitch_number"]).copy()
    # plate_x는 포수 시점(오른쪽이 +). 우타자는 왼쪽(-)에 서므로 부호를 뒤집어 +를 몸쪽으로 통일
    d["inside"] = np.where(d.stand == "R", -d.plate_x, d.plate_x)
    d["side"] = np.select([d.inside.isna(), d.inside > THIRD, d.inside < -THIRD],
                          [None, "몸쪽", "바깥쪽"], "가운데")
    d["count"] = d.balls.astype(str) + "-" + d.strikes.astype(str)
    d["state"] = np.select([d.strikes > d.balls, d.strikes < d.balls], ["투수유리", "타자유리"], "동률")
    g = d.groupby(["game_pk", "at_bat_number"])
    d["prev_side"], d["prev_type"] = g.side.shift(), g.pitch_type.shift()
    # 중간에 빠진 투구가 있으면 직전 공으로 보지 않는다
    gap = g.pitch_number.diff() != 1
    d.loc[gap, ["prev_side", "prev_type"]] = None
    return d

if __name__ == "__main__":
    d = load()
    print("투구", len(d), "경기", d.game_pk.nunique(), d.game_date.min(), d.game_date.max())
    print("위치 결측", d.plate_x.isna().sum(), "구종 결측", d.pitch_type.isna().sum())
    print("몸에 맞는 공의 위치(+여야 정상):", d[d.description == "hit_by_pitch"].inside.round(2).tolist())
    print(d.groupby(["stand", "side"]).size().unstack())
    print(d["count"].value_counts().sort_index().to_string())
    print("직전 공 있음", d.prev_side.notna().sum())
    print(d.groupby(["stand", "prev_side"]).size().unstack())
