# KBO 기록실에서 2023~2026 정규시즌 선수별 기록과 팀 기록을 받아 data/에 저장한다.
# 실행: python collect.py   (약 5~10분, 요청 사이에 쉬어 가며 받음)
import re
import time
from pathlib import Path

import pandas as pd
import requests
from lxml import html as H

BASE = "https://www.koreabaseball.com"
SEASONS = [2023, 2024, 2025, 2026]
TEAMS = ["삼성", "KT", "KIA", "LG", "두산", "SSG", "롯데", "NC", "한화", "키움"]
DATA = Path(__file__).parent / "data"
DATA.mkdir(exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0"


def get(url, data=None):
    time.sleep(0.4)
    r = S.post(url, data=data, timeout=30) if data else S.get(url, timeout=30)
    r.raise_for_status()
    return H.fromstring(r.text)


def form(t):
    d = {i.get("name"): i.get("value", "") for i in t.xpath("//input[@type='hidden']") if i.get("name")}
    for s in t.xpath("//select"):
        v = s.xpath("./option[@selected]/@value") or s.xpath("./option/@value")
        d[s.get("name")] = v[0] if v else ""
    return d


def pick(t, d, suffix, label=None, value=None):
    name = [n for n in d if n.endswith(suffix)][0]
    if label is not None:
        value = [o.get("value") for o in t.xpath(f"//select[@name='{name}']/option") if o.text.strip() == label][0]
    d[name] = value
    d["__EVENTTARGET"], d["__EVENTARGUMENT"] = name, ""
    return get(CUR, d)


def table(t):
    rows = t.xpath("(//table)[1]//tr")
    head = [c.text_content().strip() for c in rows[0].xpath("./th|./td")]
    out = []
    for r in rows[1:]:
        cells = [c.text_content().strip() for c in r.xpath("./th|./td")]
        if len(cells) != len(head):
            continue
        rec = dict(zip(head, cells))
        a = r.xpath(".//a[contains(@href,'playerId=')]/@href")
        rec["playerId"] = re.search(r"playerId=(\d+)", a[0]).group(1) if a else None
        out.append(rec)
    return out


def pages(t):
    """페이지가 여러 개면 모두 돌며 행을 모은다."""
    out = table(t)
    n = len(t.xpath("//div[contains(@class,'paging')]//a[contains(@id,'btnNo')]"))
    for p in range(2, n + 1):
        d = form(t)
        d["__EVENTTARGET"] = [a.get("href") for a in t.xpath(f"//a[contains(@id,'btnNo{p}')]")][0].split("'")[1]
        t2 = get(CUR, d)
        out += table(t2)
    return out


CUR = ""


def player_tables(kind, page):
    """kind: Hitter/Pitcher, page: Basic1/Basic2 -> 시즌 x 팀 전체 선수"""
    global CUR
    CUR = f"{BASE}/Record/Player/{kind}Basic/{page}.aspx"
    rows = []
    for y in SEASONS:
        t = get(CUR)
        t = pick(t, form(t), "ddlSeason", value=str(y))
        for team in TEAMS:
            t2 = pick(t, form(t), "ddlTeam", label=team)
            got = pages(t2)
            for g in got:
                g["season"] = y
            rows += got
            print(kind, page, y, team, len(got))
    return pd.DataFrame(rows)


def team_table(kind):
    global CUR
    CUR = f"{BASE}/Record/Team/{kind}/Basic1.aspx"
    rows = []
    for y in SEASONS:
        t = get(CUR)
        t = pick(t, form(t), "ddlSeason", value=str(y))
        for g in table(t):
            g["season"] = y
            rows.append(g)
    return pd.DataFrame(rows)


def profile(pid, kind):
    for path in (f"/Record/Player/{kind}Detail/Basic.aspx", f"/Record/Retire/{kind}.aspx"):
        t = get(f"{BASE}{path}?playerId={pid}")
        info = {}
        for li in t.xpath("//div[contains(@class,'player_info')]//li"):
            s = re.sub(r"\s+", " ", li.text_content()).strip()
            if ":" in s:
                k, v = s.split(":", 1)
                info[k.strip()] = v.strip()
        if info.get("선수명"):
            info["playerId"] = pid
            return info
    return {"playerId": pid}


def collect_records():
    for kind in ("Hitter", "Pitcher"):
        a, b = player_tables(kind, "Basic1"), player_tables(kind, "Basic2")
        keep = ["season", "playerId"] + [c for c in b.columns if c not in a.columns]
        # 시즌 중 이적한 선수는 팀이 다른 행이 있을 수 있어 팀명까지 맞춰 합친다
        m = a.merge(b[["팀명"] + keep], on=["season", "playerId", "팀명"], how="left")
        m.to_csv(DATA / f"{kind.lower()}s.csv", index=False, encoding="utf-8-sig")
        team_table(kind).to_csv(DATA / f"team_{kind.lower()}.csv", index=False, encoding="utf-8-sig")


def collect_profiles():
    """선수 프로필(국적 구분용). 50명마다 저장하고, 중간에 끊기면 이어받는다."""
    out = DATA / "profiles.csv"
    prof = pd.read_csv(out, dtype=str).to_dict("records") if out.exists() else []
    seen = {r["playerId"] for r in prof}
    todo = []
    for kind in ("Pitcher", "Hitter"):
        for i in pd.read_csv(DATA / f"{kind.lower()}s.csv", dtype={"playerId": str}).playerId.dropna().unique():
            if i not in seen:
                seen.add(i)
                todo.append((i, kind))
    print("남은 프로필", len(todo), flush=True)
    for n, (i, kind) in enumerate(todo, 1):
        for attempt in range(3):
            try:
                prof.append(profile(i, kind))
                break
            except requests.RequestException:
                time.sleep(5 * (attempt + 1))
        else:
            raise SystemExit(f"프로필 {i} 실패: 다시 실행하면 이어받습니다")
        if n % 50 == 0 or n == len(todo):
            pd.DataFrame(prof).to_csv(out, index=False, encoding="utf-8-sig")
            print("프로필", n, "/", len(todo), flush=True)


if __name__ == "__main__":
    if not (DATA / "team_pitcher.csv").exists():
        collect_records()
    collect_profiles()
    print("done")
