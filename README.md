<img src="docs/readme/banner.png" width="100%" alt="ai-daily-trends — 매일 모아 한국어로 훑는 AI 소식 피드. 1인 개인 자동화 프로젝트, 2026.06 ~ 12, AI 코딩 도구(Claude)로 구현. 194일 중 189일 갱신, 요약 0건이던 44일을 고친 뒤 82일 치 발행분에서 0일, 자동 테스트 32개. 오른쪽은 2026-12-23 발행분 화면">

<div align="center">

[![Daily AI Trends](https://github.com/MoriochoRadio/ai-daily-trends/actions/workflows/daily.yml/badge.svg)](https://github.com/MoriochoRadio/ai-daily-trends/actions/workflows/daily.yml) ![Python](https://img.shields.io/badge/Python-표준_라이브러리-3776AB?logo=python&logoColor=white) ![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-하루_한_번-2088FF?logo=githubactions&logoColor=white) ![GitHub Pages](https://img.shields.io/badge/GitHub_Pages-정적_사이트-222222?logo=githubpages&logoColor=white) ![Groq](https://img.shields.io/badge/Groq-한국어_요약-F55036)

**바로 보기 → [moriochoradio.github.io/ai-daily-trends](https://moriochoradio.github.io/ai-daily-trends/)**

**한국어** | [English](README.en.md)

</div>

> [!IMPORTANT]
> AI 코딩 도구(Claude)로 만든 개인 자동화 프로젝트입니다. 수집 · 번역 · 요약 · 발행이 모두 자동이고 사람이 고르거나 고치지 않으므로, 한국어 제목과 요약은 틀릴 수 있고 원문은 항목마다 달린 링크에서 확인해야 합니다. 내가 한 일과 AI가 한 일은 [아래](#ai와-나눈-일)에 나눠 적었습니다.

## 한눈에 보기

<table>
<tr><th width="110" align="left">기획 의도</th><td>여러 곳에 흩어진 그날의 AI 소식을 한국어 제목과 한 줄 요약으로 한 화면에서 훑어보자</td></tr>
<tr><th align="left">기간 · 인원</th><td>2026.06 ~ 12 · 1인 · 개인 자동화 프로젝트 (2026-06-13 첫 커밋, 그 뒤 하루 한 번 자동 발행)</td></tr>
<tr><th align="left">기술</th><td>Python 3(표준 라이브러리만) · GitHub Actions · GitHub Pages · Groq API(한국어 제목 · 요약을 만드는 LLM 서비스) · HTML/CSS · JavaScript(프레임워크 없음)</td></tr>
<tr><th align="left">내 역할</th><td><b>주제와 요구사항을 정함, AI 코딩 도구(Claude)가 만든 코드를 실행해 확인한 뒤 반영, 요약 서비스(Groq) 키 등록과 GitHub Pages 배포 설정</b></td></tr>
<tr><th align="left">주요 결과</th><td>194일 중 <b>189일</b> 사이트 갱신 (2026-06-13 ~ 12-23)<br>한국어 요약이 44일 동안 0건이던 문제를 고친 뒤 발행분 <b>82일 치 모두</b> 전 항목 요약 (2026-10-01 ~ 12-23)<br>자동 테스트 <b>32개</b> 통과 · 마지막 실패 뒤 워크플로 실행 109회 모두 성공 (2026-09-11 ~ 12-23)</td></tr>
</table>

<p align="center">
<a href="#1-왜-만들었나">왜 만들었나</a> ·
<a href="#2-무엇을-하나">무엇을 하나</a> ·
<a href="#3-어떻게-만들었나">어떻게 만들었나</a> ·
<a href="#4-결과와-한계">결과와 한계</a> ·
<a href="#5-리뷰">리뷰</a> ·
<a href="#코드와-실행">코드와 실행</a>
</p>

## 1. 왜 만들었나

AI 소식은 GitHub Trending · Hacker News · Reddit · 유튜브 · X에 나뉘어 올라오고 제목은 대부분 영어입니다. 이 저장소는 그날 치를 하루 한 번 모아 한국어 제목과 한 줄 요약을 붙이고, 페이지 하나로 만들어 올립니다.

| 문제 | 지금은 | 이 프로젝트는 |
|---|---|---|
| **흩어진&nbsp;출처** | 다섯 곳을 따로 열어야 그날 치를 볼 수 있음 | 한 화면에 소스별로 모으고, 먼저 볼 만한 것 3건을 위에 둠 |
| **영어&nbsp;제목** | 제목과 본문이 대부분 영어 | 한국어 제목과 한 줄 요약을 붙이고 원문 제목 · 링크를 함께 둠 |
| **매일&nbsp;반복** | 같은 확인을 사람이 매일 되풀이 | GitHub Actions가 예약 실행하고, 요약이 실패한 날은 원문 그대로 발행 |

## 2. 무엇을 하나

GitHub Actions가 하루 한 번 다섯 곳(GitHub Trending · Hacker News · Reddit 게시판 2곳 · AI 유튜브 채널 13곳 · Hacker News에 공유된 X 글)에서 AI 관련 항목을 모읍니다. 제목을 한국어로 옮기고 한 줄 요약을 붙여 `index.html` 하나로 만든 뒤 GitHub Pages에 올립니다.

<img src="docs/readme/screens.png" width="100%" alt="2026-12-23 발행분의 실제 화면 네 장(2026-12-24 캡처). 1 넓은 화면: 왼쪽에 소스 목록(전체 29 · GitHub 트렌딩 12 · Hacker News 8 · AI 유튜브 9)과 오늘 비어 있는 소스(Reddit · X), 오른쪽에 날짜 제목과 먼저 볼 만한 것 3건, 그 아래 GitHub 트렌딩 목록. 2 휴대폰: 소스 목록이 위쪽 탭으로 바뀐 같은 화면. 3 글 한 줄: 한국어 제목, 원문 제목, 한 줄 요약, 점수와 댓글 수. 4 빈 소스: Reddit과 X가 0건인 이유를 적은 맨 아래 칸. 1 · 2번에 보이는 1위 저장소 openhackai/OpenHack의 요약(&quot;AI 해커톤 플랫폼&quot;)은 이름만 보고 만들어진 것으로 GitHub에 적힌 설명(침투 테스트 도구)과 다름">

| 쓰는 사람 | 할 수 있는 일 |
|---|---|
| **그날 소식을 훑는 사람** | 먼저 볼 만한 것 3건과 소스별 목록을 한국어 제목 · 요약으로 읽고 원문으로 이동 |
| **찾는 주제가 있는 사람** | `/` 키로 제목 · 요약 검색, 소스 하나만 골라 보기 (그 상태가 주소에 남음) |
| **저장소를 운영하는 사람** | 0건인 소스와 이유를 화면에서 확인, 손봐야 할 때만 워크플로가 실패하도록 해 둔 상태 점검 |

## 3. 어떻게 만들었나

스크립트 세 개(수집 · 요약 · 화면 만들기)를 GitHub Actions가 하루 한 번 차례로 돌리고, 결과를 커밋한 뒤 GitHub Pages에 올립니다. 외부 패키지 없이 Python 표준 라이브러리만 쓰고, 서버와 데이터베이스는 없습니다.

```mermaid
flowchart LR
    R[주제 · 요구사항<br/>출처 5곳 · 한국어 요약] --> C
    K[키 등록 · 배포 설정<br/>Groq · GitHub Pages] --> S
    A[예약 실행<br/>GitHub Actions] --> C[수집<br/>collect.py]
    C --> S[한국어 제목 · 요약<br/>summarize.py · Groq]
    S --> B[화면 만들기<br/>build.py]
    B --> P[커밋 · 배포<br/>GitHub Pages]
    K --> P
    P --> H[상태 점검<br/>health 잡]
    classDef mine fill:#FFFFFF,stroke:#C8322B,stroke-width:3px,color:#C8322B
    classDef plain fill:#FFFFFF,stroke:#9AA0A8,stroke-width:1px,color:#2B3038
    class R,K mine
    class A,C,S,B,P,H plain
```

<p align="center"><sub>빨간 굵은 테두리 = 내가 정하거나 직접 설정한 부분 · 회색 = AI 코딩 도구로 만든 자동 단계</sub></p>

### AI와 나눈 일

| | 맡은 일 |
|---|---|
| **AI&nbsp;코딩&nbsp;도구** | 수집 · 요약 · 화면 생성 코드, 워크플로, 테스트, 화면 규칙 문서, 고장 원인 분석과 수정 (자동 갱신 봇이 아닌 커밋 27개 중 26개에 `Co-Authored-By: Claude` 표기, 나머지 1개는 병합 커밋) |
| **나** | 주제와 요구사항을 정함, AI가 만든 코드를 실행해 확인한 뒤 반영, Groq 키 발급과 저장소 비밀 값(시크릿) 등록, GitHub Pages 배포 설정 |

<img src="docs/readme/history.png" width="100%" alt="발행 기록 194일(2026-06-13 ~ 12-23)을 날짜별 칸으로 그린 그림. 예약 실행 줄은 192회 중 실패 4회(07-04 ~ 06, 09-10)만 빨갛다. 한국어 요약 줄은 07-31 ~ 08-13의 14일과 08-18 ~ 09-30 오전의 44일(발행분 42일 치)이 비어 있고 그 뒤는 모두 채워져 있다. 유튜브 영상 줄은 10-27 ~ 11-16의 21일이 하루 0 ~ 5건이고 11-17부터 35일은 매일 9건이다. Reddit 글 줄은 11-18부터 0건이다. 아래에 고친 날 08-14(Groq로 옮김), 09-30(모델 자동 선택 · 상태 점검), 11-16(채널 ID 교정 · 재시도 · 이월)이 표시돼 있다">

<p align="center"><sub>맨 윗줄(실행 결과)이 성공인 날에도 아랫줄(실제로 채워진 내용)은 비어 있을 수 있습니다 · 2026-12-23 발행분과 실행까지 센 값</sub></p>

<table>
<tr><th width="70" align="left">상황</th><td>쓰던 무료 요약 모델이 종료되면서 2026-08-18부터 09-30 오전까지 44일 동안 한국어 요약이 0건이었습니다. 요약이 실패해도 원문 그대로 발행하게 해 둔 터라, 그 사이 예약 실행 44회 중 43회가 성공으로 끝났습니다.</td></tr>
<tr><th align="left">한 일</th><td>AI 코딩 도구로 다음과 같이 고쳤습니다. 모델 이름을 고정하지 않고 실행할 때마다 쓸 수 있는 모델을 조회해 고르게 하고, 요약이 며칠째 비었는지 <code>data/health.json</code>에 남기며, 요약 3일 연속 0건 · 키 거부 · 쓸 모델 없음일 때 실패하는 상태 점검 단계(<code>health</code> 잡)를 더했습니다(2026-11-16에 유튜브 전 채널 3일 연속 실패도 조건에 추가).</td></tr>
<tr><th align="left">결과</th><td>2026-10-01 ~ 12-23 발행분 <b>82일 치 모두</b> 전 항목에 요약이 붙었습니다. <code>health</code> 잡이 실제로 실패해 알린 적은 아직 없어, 알림이 오는지는 확인되지 않았습니다.</td></tr>
</table>

## 4. 결과와 한계

| 항목 | 결과 |
|---|---|
| 사이트 갱신 | 194일 중 **189일** (2026-06-13 ~ 12-23). 빠진 5일은 배포 실패 2일 · 커밋 실패 1일 · 예약 실행이 늦어 날짜가 넘어간 2일 |
| 워크플로 실행 | 예약 192회 중 188회 성공 · 수동 18회 모두 성공 (2026-12-23 실행까지). 마지막 실패(2026-09-10) 뒤 109회 모두 성공 |
| 한국어 요약 | 0건이던 날은 07-03 하루 · 07-31 ~ 08-13의 14일 · 08-18 ~ 09-30 오전의 44일(달력 기준, 그 사이 발행분 42일 치 모두 0건) → 고친 뒤 **82일 치 모두** 전 항목 요약 |
| 유튜브 영상 | 채널 13곳 중 8곳이 다른 채널의 ID로 들어가 있던 것을 바로잡고, 실패한 채널만 다시 시도 · 못 받은 채널은 7일 안에 받아 둔 영상을 싣게(이월) 한 뒤 35일 치 모두 9건 (그 전 21일은 하루 0 ~ 5건) |
| 자동 테스트 | **32개** 통과 (화면 12 · 수집 재시도 · 이월 · 상태 기록 20), 네트워크 없이 실행 |

> [!WARNING]
> **한계** — 모은 항목과 한국어 요약을 사람이 확인하지 않습니다. GitHub 저장소는 설명 글이 한 번도 수집되지 않아(읽는 규칙이 지금 GitHub 화면과 맞지 않음) 이름만 보고 요약이 만들어집니다(배너와 위 화면의 1위 openhackai/OpenHack은 "AI 해커톤 플랫폼"으로 요약됐지만, GitHub에 적힌 설명은 2026-12-24 조회 기준 침투 테스트 도구). AI 관련 여부는 낱말 20개가 글자열에 들어 있는지로만 가려 'paint'의 'ai' 같은 것도 통과하고, Reddit은 2026-11-18부터 12-23까지 34일 치가 모두 0건인데 이를 알리는 점검은 없으며, 예약은 05:23(한국 시간)이지만 2026-12-23까지 최근 30회의 실제 시작은 중앙값 11:40입니다. 위 표의 '실행 성공'은 워크플로가 끝까지 돌았다는 뜻이지 모든 소스와 요약이 채워졌다는 뜻이 아닙니다.

## 5. 리뷰

요약이 실패해도 발행은 이어지게 한 설계가 같은 실패를 44일 동안 가렸고, 그 뒤로는 **실행이 성공했는지와 내용이 채워졌는지를 따로 기록**하게 했습니다. 2026-12-23 기준으로 같은 종류의 빈칸이 저장소 설명(한 번도 수집되지 않음)과 Reddit(34일 치 0건)에 남아 있습니다.

**다시 한다면** 소스별 건수와 설명 · 요약이 비었는지를 발행 전에 검사하는 점검을 처음부터 모든 소스에 두겠습니다.

## 코드와 실행

| 위치 | 내용 |
|---|---|
| [`scripts/collect.py`](scripts/collect.py) | 다섯 곳에서 수집 → `data/data.json` |
| [`scripts/summarize.py`](scripts/summarize.py) | 한국어 제목 · 요약 (Groq, 키가 없으면 건너뜀) |
| [`scripts/build.py`](scripts/build.py) | `data/data.json` → `index.html` 하나 (CSS · JS 포함) |
| [`tests/`](tests/) | 화면 · 수집 재시도 · 이월 · 상태 기록 테스트 32개 |
| [`.github/workflows/daily.yml`](.github/workflows/daily.yml) | 예약 실행 · 커밋 · 배포 · 상태 점검 |
| [`data/`](data/) · [`index.html`](index.html) | 워크플로가 매일 다시 쓰는 수집 결과 · 상태 기록 · 발행된 화면 |

```bash
python3 scripts/collect.py              # 수집 (인터넷 필요)
python3 scripts/summarize.py            # 한국어 제목 · 요약 (GROQ_API_KEY가 없으면 건너뜀)
python3 scripts/build.py                # index.html 생성
python3 -m unittest discover -s tests   # 테스트 (네트워크 불필요)
```

Python 3만 있으면 되고 설치할 패키지는 없습니다(Windows에서는 `python3` 대신 `py -3`). 한국어 제목 · 요약에만 Groq 키(`GROQ_API_KEY`)가 필요합니다.

## 더 보기

| 문서 | 내용 |
|---|---|
| [프로젝트&nbsp;기록&nbsp;전체](docs/프로젝트_기록.md) | 이전 README 전체 (소스별 수집 방식 · 기술 선택 Q&A · 포크해서 운영하는 법) |
| [화면&nbsp;규칙](design-system/ai-daily-trends/MASTER.md) | 색 · 글꼴 · 구조 · 상태 표시 규칙과 점검표 |
| [이전&nbsp;화면&nbsp;세&nbsp;판](https://github.com/MoriochoRadio/ai-daily-trends/tags) | 2026-12-16 ~ 17에 화면을 다시 짜기 전 상태를 남긴 태그 3개 |

<sub>데이터 출처: GitHub Trending · Hacker News(Algolia API) · Reddit RSS · YouTube 채널 RSS · Hacker News에 공유된 X 글 · 한국어 제목과 요약은 LLM이 만든 것이라 틀릴 수 있음 · MIT License</sub>
