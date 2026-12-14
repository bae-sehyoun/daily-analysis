# 크리스 페덱 2025 MLB 정규시즌: 볼카운트별 구종 비율과 헛스윙률
# 데이터: Baseball Savant Statcast Search (투수 ID 663978) -> data/paddack_2025_statcast.csv
# 실행: python paddack_count.py
from pathlib import Path
import numpy as np
import pandas as pd

df = pd.read_csv(Path(__file__).parent / "data" / "paddack_2025_statcast.csv")
df = df.dropna(subset=["pitch_name"]).copy()

# 1) 볼카운트 구분: 스트라이크가 많으면 투수 유리, 볼이 많으면 타자 유리
df["count_group"] = np.select(
    [df.strikes > df.balls, df.balls > df.strikes],
    ["투수유리", "타자유리"],
    default="동률",
)

# 2) 스윙과 헛스윙 정의: Baseball Savant와 같게 파울팁을 헛스윙에 포함, 번트는 제외
WHIFF = ["swinging_strike", "swinging_strike_blocked", "foul_tip"]
SWING = WHIFF + ["foul", "hit_into_play"]
df["swing"] = df.description.isin(SWING)
df["whiff"] = df.description.isin(WHIFF)


def wilson(k, n, z=1.96):
    """비율의 95% 신뢰구간(Wilson). 표본이 작을수록 구간이 넓어진다."""
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z**2 / n
    c = (p + z**2 / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / d
    return (c - h, c + h)


def whiff_table(data, by):
    g = data.groupby(by).agg(투구=("swing", "size"), 스윙=("swing", "sum"), 헛스윙=("whiff", "sum"))
    g["헛스윙률"] = (g.헛스윙 / g.스윙 * 100).round(1)
    ci = [wilson(k, n) for k, n in zip(g.헛스윙, g.스윙)]
    g["구간하한"] = [round(lo * 100, 1) for lo, _ in ci]
    g["구간상한"] = [round(hi * 100, 1) for _, hi in ci]
    return g


print(f"투구 {len(df)}개, 경기 {df.game_pk.nunique()}개, {df.game_date.min()} ~ {df.game_date.max()}")
print("\n[카운트별 구종 비율 %]")
print((pd.crosstab(df.count_group, df.pitch_name, normalize="index") * 100).round(1).to_string())
print("\n[타자 좌우 x 카운트별 구종 비율 %]")
print((pd.crosstab([df.stand, df.count_group], df.pitch_name, normalize="index") * 100).round(1).to_string())
print("\n[구종별 헛스윙률]")
print(whiff_table(df, "pitch_name").to_string())
print("\n[타자 좌우 x 구종별 헛스윙률]")
print(whiff_table(df, ["stand", "pitch_name"]).to_string())
print("\n[2스트라이크 구종별 비율과 헛스윙률]")
two = df[df.strikes == 2]
t = whiff_table(two, "pitch_name")
t["구사율"] = (t.투구 / len(two) * 100).round(1)
print(t.to_string())
