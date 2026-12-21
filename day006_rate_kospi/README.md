# Day 006 · 금리를 올리면 코스피는 정말 떨어질까?

2000~2026년 한국은행 기준금리 변경 61번(올림 31번, 내림 30번)과 코스피 일별 종가를 비교했습니다.

![발표 당일](easy_1_day.png)
![발표 전후 20거래일](easy_2_before_after.png)
![인상기와 인하기](easy_3_cycles.png)

## ❓ 질문 (분석 전 예상)
1. 금리를 올리면 코스피는 떨어진다 → **방향만 맞음** (올린 날 -0.28%, 평범한 날 +0.04%, 95% 구간 -0.86 ~ +0.21)
2. 미리 움직이지만 발표 날에도 영향이 있다 → **맞음** (발표 전 20일 동안 내리기 전 -3.2%, 올리기 전 -1.3%)
3. 올릴 때 반응이 더 크다 → **맞음** (올림 -0.28%, 내림 -0.07%)

긴 흐름: 금리를 내리던 6번의 시기에는 코스피가 모두 올랐고, 올리던 7번의 시기에는 2번만 올랐다.

## 📦 데이터
- [한국은행 기준금리 추이](https://www.bok.or.kr/portal/singl/baseRate/list.do?dataSeCd=01&menuNo=200643): 페이지를 `data/bok_raw.html`로 저장
- 코스피(KS11) 일별 종가: [FinanceDataReader](https://github.com/FinanceData/FinanceDataReader)로 받아 `data/kospi.csv`로 저장

## 🛠 방법
- 발표일 등락률(한은은 장중 오전 발표라 당일 종가에 반영) vs 금리를 바꾸지 않은 날
- 발표 전날 종가를 0으로 놓은 전후 20거래일 평균 경로, 무작위 2,000개 날짜와 비교
- 같은 방향 결정이 이어진 구간별 코스피 변화
- 발표일 평균의 95% 구간은 부트스트랩(1만 번)

```bash
pip install pandas numpy matplotlib lxml finance-datareader
python analysis.py           # result.txt, data/*.csv
python make_easy_charts.py   # easy_*.png
```

## 🤔 한계
- 금리와 코스피가 함께 움직였다고 해서 금리가 원인이라고 할 수는 없다(경기가 둘 다에 영향).
- 동결 결정과 시장의 사전 예상치는 반영하지 못했다.
- 2026-07-16(인상, 코스피 -6.37%)은 반도체주 급락이 겹친 날이다. 빼면 올린 날 평균은 -0.14%.
