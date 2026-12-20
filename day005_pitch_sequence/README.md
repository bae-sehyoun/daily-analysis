# Day 005 · 바깥쪽을 보여주고 몸쪽에 던지면 정말 헛스윙이 늘어날까?

2026년 MLB 정규시즌 전체 투구 약 71만 개로 카운트별 구종과 안팎 볼배합을 확인했습니다.

![2스트라이크에서 빠른 공 비율](easy_1_count.png)
![바깥쪽 다음 공의 위치](easy_2_next.png)
![몸쪽 공의 헛스윙](easy_3_whiff.png)
![위치별 홈런](easy_4_homerun.png)

## ❓ 질문 (분석 전 예상)
1. 풀카운트면 직구, 볼에 여유가 있으면 변화구 → **맞음** (빠른 공 63% 대 45%)
2. 바깥쪽 다음은 몸쪽 → **아님** (또 바깥쪽 50%, 몸쪽 28%)
3. 바깥쪽 다음 몸쪽이면 헛스윙 증가 → **확인되지 않음** (22.6% 대 23.2%, 조건을 맞춘 차이 +0.1%p, 95% 구간 -0.6 ~ +0.6)

## 📦 데이터
- [Baseball Savant](https://baseballsavant.mlb.com/statcast_search) 2026 정규시즌 2,429경기, 716,792구 (분석 대상 712,150구)
- 류현진 MLB 투구(2013~2023): 같은 곳에서 투수 ID 547943, 시즌별 CSV를 `ryu/data/`에 저장
- KBO 2026 타자 기록: [Day 003](../day003_foreign/)에서 수집

## 🛠 방법
- 홈플레이트를 3등분하고 타자 방향에 맞춰 몸쪽/가운데/바깥쪽으로 구분
- 같은 타석의 바로 앞 공과 연결
- 구종, 투타 방향, 볼카운트가 같은 공끼리 비교하고 경기 단위 부트스트랩으로 95% 구간 계산

```bash
pip install pandas numpy matplotlib requests
python collect.py            # 하루씩 수집, 약 12분. 중단돼도 이어받음
python league.py             # result.txt
python follow_up.py          # result_follow_up.txt
python make_easy_charts.py   # easy_*.png
```

## 🤔 한계
- 공이 실제로 간 곳만 알 수 있고, 노린 곳은 알 수 없다.
- 바로 앞 공의 좌우 위치만 봤다. 높낮이는 보지 않았다.
- MLB 결과이며 KBO에 그대로 적용할 수 없다.

`anderson/`은 처음에 드류 앤더슨 한 명으로 해 본 분석입니다. 리그 전체 결과와 비교하려고 남겨 두었습니다.
