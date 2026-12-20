"""Baseball Savant에서 2026 MLB 정규시즌 전체 투구를 하루씩 받아 필요한 열만 저장한다. 중단돼도 이어받는다."""
import io
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
import requests

OUT = Path(__file__).parent / "data" / "days"
URL = "https://baseballsavant.mlb.com/statcast_search/csv"
COLS = ["game_date", "game_pk", "at_bat_number", "pitch_number", "pitcher", "batter", "player_name", "pitch_type",
        "release_speed", "stand", "p_throws", "balls", "strikes", "plate_x", "plate_z", "sz_top", "sz_bot",
        "description", "events", "zone", "launch_speed", "estimated_woba_using_speedangle", "delta_run_exp"]

def day(dt):
    f = OUT / f"{dt}.csv"
    if f.exists():
        return
    q = {"all": "true", "type": "details", "player_type": "pitcher", "hfSea": "2026|", "hfGT": "R|",
         "game_date_gt": dt, "game_date_lt": dt}
    for k in range(4):
        try:
            r = requests.get(URL, params=q, timeout=120); r.raise_for_status()
            t = r.content.decode("utf-8-sig")
            if not t.strip():
                d = pd.DataFrame(columns=COLS)
            else:
                d = pd.read_csv(io.StringIO(t), low_memory=False)[COLS]
            if len(d) >= 25000:
                raise RuntimeError("행 수 한도에 걸림")
            d.to_csv(f, index=False); print(dt, len(d), flush=True); return
        except Exception as e:
            err = e; time.sleep(5*(k+1))
    print("실패", dt, repr(err)[:200], flush=True)

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    days = pd.date_range("2026-03-20", "2026-10-02").strftime("%Y-%m-%d")
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(day, days))
