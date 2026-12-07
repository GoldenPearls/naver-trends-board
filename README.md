# 📈 naver-trends-board

네이버 블로그 **트렌드 분석기** — 네이버 크리에이터 어드바이저에서 수집한 날짜별 스냅샷을
한 화면에서 읽고, 다음 글감을 고르는 데 쓰는 미니앱입니다.

**바로 보기: https://naver-trends-board.vercel.app** (Vercel, GitHub 연결로 push마다 자동 배포)

예비 주소: https://goldenpearls.github.io/naver-trends-board/ (GitHub Pages, 역시 push마다 자동 반영)

- 프런트: `index.html` (의존성 없는 단일 파일, 모바일 우선 반응형)
- 백엔드: `app.py` (Flask + SQLite, 날짜별 스냅샷 업서트/조회 API)
- 시드 데이터: `seed_data.py` (앱을 처음 띄울 때 넣는 기본 스냅샷)
- 예시 스냅샷: `data/2026-12-03.json` (수집 결과 JSON 한 건)

## 화면 구성

| 탭 | 내용 |
| --- | --- |
| 글쓰기 가이드 | 오늘 뜬 키워드·연령/성별 반응을 묶어 바로 쓸 수 있는 포스팅 글감과 제목·구성 팁 |
| 검색 유입 | 주제(맛집·패션·뷰티·여행·상품리뷰 등)별 검색 키워드 순위, 신규/상승 표시, 연령·성별 인구통계별 키워드 |
| 메인 유입 | 메인 노출 비중(모바일 홈판/PC/모바일)과 메인에서 유입된 인기 글 목록 |
| 주제별 비교 | 주제별 지표(유입 지수·체류 시간 등)를 지표를 골라 비교 |
| 주제별 트렌드 | 날짜별 주제 점수 추이를 선 그래프로 비교 |

상단에는 그날의 핵심 인사이트 카드가 먼저 뜨고, 헤더의 날짜 칩으로 저장된 스냅샷 날짜를
오갑니다. 하단 버튼은 지금 화면의 트렌드로 글감 추천을 요청하는 바로가기입니다.

## 파일 구조

```
index.html          화면 (정적 파일)
app.py              API 서버 (Flask)
seed_data.py        기본 스냅샷 데이터
data/2026-12-03.json  수집 스냅샷 예시
```

## 로컬 실행

```bash
pip install flask
```

`index.html`은 `api/load`, `api/snapshot`을 **같은 오리진**에서 상대 경로로 호출합니다.
그래서 프런트와 API를 한 서버에서 함께 띄워서 봅니다.

```bash
python app.py          # http://localhost:5000 — API만 제공
```

화면까지 같이 보려면 아래처럼 루트 경로에서 `index.html`을 함께 서빙합니다.

```bash
python -c "
from flask import send_from_directory
import app as m
m.app.add_url_rule('/', 'root_index', lambda: send_from_directory('.', 'index.html'))
m.app.run(port=5000)
"
```

브라우저에서 http://localhost:5000 을 열면 됩니다. 데이터는 `data/trends.db`(SQLite)에
쌓이고, 없으면 `seed_data.py`의 기본 스냅샷이 자동으로 들어갑니다.
저장 위치를 바꾸려면 `DATA_DIR` 환경변수를 지정하세요.

## API

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| GET | `/api/load` | 저장된 날짜 목록 + 최신 스냅샷 |
| GET | `/api/snapshot?date=YYYY-MM-DD` | 특정 날짜 스냅샷 (없으면 404) |
| POST | `/api/ingest` | 스냅샷 업서트 — 정기 수집 루틴이 호출 |

수집한 JSON을 그대로 올리면 됩니다.

```bash
curl -X POST -H 'Content-Type: application/json' \
  --data-binary @data/2026-12-03.json \
  http://localhost:5000/api/ingest
```

`{"snapshot": {...}}` 형태로 감싸 보내도 되고, `date`는 `YYYY-MM-DD` 형식이어야 합니다.

## 데이터

스냅샷은 네이버 크리에이터 어드바이저(`creator-advisor.naver.com`)의 블로그 트렌드 화면에서
수집합니다. 스냅샷 구조는 대략 다음과 같습니다.

- `search`: 주제별 검색 키워드(`categories`)와 인구통계별 키워드(`demographics`)
- `main`: 메인 노출 비율(`rate`)과 메인 유입 글(`contents`)
- `compare`: 주제별 비교 지표
- `trend`: 날짜별 주제 점수
- `insights`: 요약 인사이트 문장

`data/2026-12-03.json`은 형식을 보여 주는 예시 스냅샷입니다. 자기 블로그 ID로 쓰려면
`seed_data.py`와 스냅샷의 `source`에 있는 `YOUR_BLOG_ID`를 실제 블로그 ID로 바꾸면 됩니다.
