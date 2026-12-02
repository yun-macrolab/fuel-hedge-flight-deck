# Fuel Hedge Flight Deck

비행기 조종석 컨셉의 항공유 헤지 시뮬레이터입니다. 국내 LCC(제주항공 공시 기준)가 유류할증료로 막지 못하는 항공유 가격 위험을 "얼마를 내고 어디까지 막을 것인가"로 보여 주고, 공개 데이터(미국 EIA·연준 H.10)로 항공유 시세를 주 1회 갱신합니다.

> 교육용 예시 · 투자 권유 아님 · 제주항공과 무관

**사이트:** https://yun-macrolab.github.io/fuel-hedge-flight-deck/

## 한눈에 보기

- **무엇을 하나** — 맨 위 시뮬레이터(준비 중)가 헤지 구조별로 "낸 비용과 막은 범위"를 보여 주고, 그 아래 상태 바와 차트가 항공유·Brent 시세, 둘의 차이, 원/달러, 항공유 원화 환산(원/L)을 관측일과 함께 보여 줍니다. 두 자료 모두 주 1회 공표라 정상 지연이 있어, 그보다 늦은 값(관측일이 EIA는 10일, H.10은 14일 넘게 지남 — 수집이 멈췄다는 뜻)에 '오래됨'이 붙습니다.
- **어떻게 도나** — Python 표준 라이브러리 스크립트(`pipeline/`)가 EIA·H.10을 받아 `site/public/data/market.json`을 만들고, React 정적 페이지(`site/`)가 그 파일을 읽습니다. GitHub Actions가 매주 목요일 08:00 KST(EIA 수요일 공표 뒤)에 갱신·테스트·권리 검사·배포를 한 번에 돌립니다. 갱신이 실패하면 직전 시세를 그대로 두고 `status.json`에 실패를 적습니다.
- **데이터 권리** — 재배포가 허용된 공개 자료(EIA, 연준)만 저장합니다. MOPS(Platts)·CME·ICE·FRED·IndexMundi 값은 싣지 않고, `pipeline/rights_check.py`가 커밋 전(git 훅)과 배포 전(CI)마다 저장소 전체와 데이터 폴더를 검사합니다. 스프레드시트 같은 모델 입력 파일은 저장소에 올리지 않습니다. IATA 자료는 서면 동의를 받기 전까지 링크만 둡니다.
- **AI와 나눈 일** — 무엇을 보여 줄지(시뮬레이터를 맨 위에, 제주항공 실명, IATA는 동의 전 꺼둠), 공개 범위와 결과 검수는 운영자가 정했고, 설계 문서·코드·테스트는 주로 Claude Code로 작성했습니다. 시뮬레이터 모델은 팀 피치북에서 운영자가 맡은 부분을 옮겨 올 예정입니다.
- **바로가기** — [데이터 출처](#데이터-출처) · [IATA 스위치](#iata-스위치) · [직접 돌려 보기](#직접-돌려-보기) · [설계 문서](docs/superpowers/specs/2026-12-02-fuel-hedge-flight-deck-design.md) · [제3자 고지](THIRD_PARTY_NOTICES.md)

## 데이터 출처

| 화면 값 | 자료 | 주기 | 권리 |
|---|---|---|---|
| 항공유(¢/gal, $/bbl) | EIA 미국 걸프연안 항공유 현물 `EER_EPJK_PF4_RGC_DPG` | 일간 값, 주 1회 공표 | 퍼블릭 도메인, 출처 표기 |
| Brent | EIA Brent 현물 `RBRTE` | 일간 값, 주 1회 공표 | 퍼블릭 도메인, 출처 표기 |
| 항공유−Brent | 같은 날 항공유($/bbl) − Brent($/bbl) | 이 사이트의 계산 | — |
| 원/달러 | 연준 H.10 정오 매입률(뉴욕) `RXI_N.B.KO` | 일간 값, 주 1회 공표 | 공개 통계, 출처 표기 |
| 항공유 원화(원/L) | 항공유 $/gal × 원/달러 ÷ 3.785411784 L/gal. 환율은 항공유 관측일까지의 마지막 값 | 이 사이트의 계산 | — |
| 지역별 주간 가격 | IATA Jet Fuel Price Monitor(데이터 © S&P Global Platts) | 주간 | 동의 전 링크만 |

배럴 환산은 1 bbl = 42 gal. 실제 항공사 매입가는 아시아(싱가포르) 시장가와 운임·수수료가 붙어 이 값과 다릅니다.

## IATA 스위치

IATA는 다른 웹사이트에서 자료를 쓰려면 사전 서면 동의를 요구합니다. 그래서 수집·파싱·화면 칸은 만들어 두되 **기본은 꺼짐**입니다.

- 꺼져 있으면 자동 실행이 IATA 사이트에 접속하지 않고, 저장소에 숫자를 쓰지 않으며, 남아 있던 `iata.json`도 지웁니다. 화면에는 링크 카드만 나옵니다.
- 동의를 받은 뒤 켜는 법: 저장소 Settings → Secrets and variables → Actions → Variables에 `IATA_ENABLED` = `true`를 만들고, Actions에서 `pages` 워크플로를 수동 실행합니다.
- 테스트 자료는 지어낸 숫자만 씁니다.

## 직접 돌려 보기

필요한 것: Python 3.13, Node.js 26, EIA API 키(https://www.eia.gov/opendata/ 에서 무료 발급).

```bash
# 파이프라인 테스트와 시세 갱신
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt   # Windows: .venv\Scripts\pip
python -m pytest -q
EIA_API_KEY=<내 키> python -m pipeline.update --out site/public/data
python -m pipeline.rights_check site/public/data
python -m pipeline.rights_check --repo     # 저장소 전체(git ls-files)
git config core.hooksPath .githooks        # 커밋 전마다 저장소 전체 권리 검사(한 번만)

# 화면
npm --prefix site ci
npm --prefix site test -- --run
npm --prefix site run dev      # http://localhost:5173/fuel-hedge-flight-deck/
```

배포용 키는 저장소 Secret `EIA_API_KEY`에 둡니다(`gh secret set EIA_API_KEY`). 키는 커밋하지 않습니다.

## 진행 상황

- 계획 1(기반): 저장소·시세 수집·상태 바·시세 차트·IATA 모듈(꺼짐)·권리 검사·자동 배포 — 완료
- 계획 2(시뮬레이터): 팀 모델 확정 뒤 이식 — 예정
- 계획 3(설명 섹션: 유류할증료 단계, 2026 분기 재현, 이륙 전 체크리스트) — 예정

## 크레딧

HYFE 파생팀 FICC 피치북(2026.12, 3인)에서 출발 · 본인 역할: 모델·시나리오·가격·취합

## 면책

교육용 예시 · 투자 권유 아님 · 제주항공과 무관. 제주항공에 관한 내용은 공시(DART)·항공사 공지·공개 통계에 나온 사실만 씁니다. 이 저장소의 숫자는 공개 자료와 가정으로 만든 예시이며, 어떤 회사의 실제 헤지 계획이나 손익을 나타내지 않습니다.

## 라이선스

코드는 [MIT](LICENSE). 데이터와 라이브러리 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)를 따릅니다.
