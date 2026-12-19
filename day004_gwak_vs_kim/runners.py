# 김도영의 타점은 왜 홈런에 비해 적을까? 2026년 홈런 상위 8명의 주자 상황별 기록 (KBO 기록실)
# 실행: python runners.py  (현재 시즌 페이지를 읽으므로 2026시즌 기준. 다음 시즌에는 값이 바뀐다)
import io
import time

import pandas as pd
import requests
from gwak_vs_kim import full_h

URL = "https://www.koreabaseball.com/Record/Player/HitterDetail/Situation.aspx?playerId="
rows = {}
for r in full_h[full_h.season == 2026].sort_values("HR", ascending=False).head(8).itertuples():
    time.sleep(0.4)
    x = requests.get(URL + r.playerId, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
    x.raise_for_status()
    t = pd.read_html(io.StringIO(x.text))[0].set_index("구분")
    a, b = t.loc["주자없음"], t.loc["주자있음"]
    pa = t.AB + t.BB + t.HBP  # 타석은 타수+볼넷+사구로 어림
    assert a.HR + b.HR == r.HR, r.선수명
    rows[r.선수명] = {"팀": r.팀명, "홈런": r.HR, "솔로": int(a.HR), "타점": r.RBI, "주자있는타석": int(pa["주자있음"]), "주자있는타석당타점": b.RBI / pa["주자있음"]}
d = pd.DataFrame(rows).T
d["솔로비율"] = (d.솔로 / d.홈런).astype(float).round(2)
d["주자있는타석당타점"] = d.주자있는타석당타점.astype(float).round(3)
print(d.to_string())
k = d.loc["김도영"]
for n in ("힐리어드", "오스틴"):
    print(f"김도영이 {n}만큼 주자 있는 타석({d.주자있는타석[n]})에 섰다면 타점 약 {k.솔로 + k.주자있는타석당타점 * d.주자있는타석[n]:.0f}개 (실제 {k.타점}개, 단순 계산)")
