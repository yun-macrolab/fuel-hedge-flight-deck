# Fuel Hedge Flight Deck — 계획 3: 설명 섹션

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 시뮬레이터 아래에 공개 사실만으로 만든 설명 섹션 다섯 개 — 고도계(유류할증료 단계), 항로(시차 빔), 블랙박스(2026 분기 재현), 이륙 전 체크리스트, 크레딧·출처 — 를 붙이고, 시세 차트 색(스펙 #6)을 마무리해 v1.0 판으로 낸다.

**Architecture:** 공개 원자료(제주항공 할증료 공지 금액, DART 분기 매입액, 항공정보포털 여객, EIA 월평균, H.10 환율)는 `model/data/`에 고정 스냅숏으로 두고, `pipeline/surcharge.py`·`pipeline/replay.py`가 그것으로 `site/public/data/surcharge.json`·`replay_2026.json`을 만든다(같은 입력이면 같은 출력, CI에서 다시 만들어 비교). 프런트는 섹션마다 컴포넌트 하나와 로더 하나.

**Tech Stack:** 계획 1·2와 같음. Magic UI Animated Beam(레지스트리 복사, MIT).

**Spec:** `docs/superpowers/specs/2026-12-02-fuel-hedge-flight-deck-design.md` (5-1 #3·#4·#5·#6·#7·#9, 5-2, 5-3 update 흐름, 6 검증, 10 일정).

## Global Constraints

- 제주항공에 관해서는 공시(DART)·항공사 공지·공개 통계에 나온 사실만, 회사의 의도·계획 추측 금지. 각 섹션에 출처 링크. "교육용 예시 · 투자 권유 아님 · 제주항공과 무관"은 화면 하단과 시뮬레이터 옆(계획 1·2에서 이미 있음).
- MOPS·CME·ICE·FRED 값 금지. 팀 폴더의 MOPS가 든 파일(시차 재현 CSV, 조사 C의 MOPS 표)은 읽지도 옮기지도 않는다. 팀원 실명(파일 이름 포함) 금지.
- 2026 재현은 "가정 기반 재현이지 실제 손익 아님"을 표에 붙이고, "A안이었다면" 수취액은 걸프연안 + 아시아 프리미엄 0/+20/+40 범위로만, "추정" 표기.
- `prefers-reduced-motion`이면 빔·숫자 애니메이션 없음. 360px에서 가로 스크롤 없음. 첫 화면 JS gzip ≤ 250KB. 한국어, 다크 단일 테마, 제주항공 로고·오렌지 없음.
- 원자료 스냅숏은 `model/data/`(권리 검사 `--repo`가 봄), 생성물은 `site/public/data/`. 생성기는 스냅숏만 읽는다(네트워크는 `--refresh-*` 옵션에서만).
- 로컬 명령은 `IATA_ENABLED=true`(저장소 IATA가 켜져 있음).
- 공항 출발 전광판 스타일은 **두 표에만**(사용자 결정 2026-12-03): 할증료 월별표(Task 2)와 2026 분기표(Task 5). 시뮬레이터·상태 바는 지금 조종석 스타일 유지. 검은 바탕 + 앰버 고정폭 글자(기존 `--color-amber`), 처음 화면에 들어올 때만 글자 칸이 뒤집히는 효과(외부 라이브러리 없음), `canAnimate()`가 false면 정지 화면.

## Review Focus

1. 이번 달 공지가 아직 CSV에 없음(예: 2027-01 발권월은 12월 중순 공지) — 고도계는 "최신 공지 2026-12"로 표시하고 이번 달인 척하지 않는다. → Task 2 `latest notice is labeled when this month is missing`.
2. CSV 금액이 알려진 단계표와 안 맞음(새 단계·오타) — 생성기가 어느 달·어느 구간인지 밝히며 실패, CI도 실패. → Task 1 `test_unknown_amounts_fail_loudly`.
3. 거리구간이 비어 있는 노선(분류 불가) — 재현 수입 계산에서 빠지고 그 여객 수가 조건 문장에 나온다. → Task 4 `test_unclassified_routes_are_excluded_and_counted`.
4. 분기 매입액 합 ≠ 9M 공시 — 테스트로 막는다(스펙 6). → Task 4 `test_quarters_sum_to_9m_disclosure`.
5. `surcharge.json`·`replay_2026.json` 404·깨짐 — 그 섹션만 "자료를 불러오지 못했습니다", 페이지는 유지. → Task 2·5 각 컴포넌트 테스트.

---

### Task 1: 할증료 공지 스냅숏과 단계 자료

**Files:**
- Create: `model/data/surcharge_notices.csv`, `pipeline/surcharge.py`, `site/public/data/surcharge.json`, `tests/test_surcharge.py`
- Modify: `.github/workflows/pages.yml`(build job 판 검사 뒤 `python -m pipeline.surcharge --check`)

**Interfaces:**
- Produces:
  - CSV 열: `issue_month,zone1_usd,zone2_usd,zone3_usd,zone4_usd,zone5_usd,zone6_usd,dom_krw_vat,dom_krw_net,notice_intl,notice_dom`. 행: 2025-09 ~ 2026-12(16개월), 팀 `06_제주항공/실증자료`의 2023-2026 공식요율·2026 발권월별 공식요율에서 **한국 출발 6구간 USD·국내선 금액·공지 URL만** 옮긴다.
  - `stage_of(zone_usd: list[float], table: dict[int, tuple]) -> int`: `params_v4c.json`의 `jeju_table_known`(None 칸은 비교에서 제외)에서 6구간이 모두 같은 단계. 없으면 `ValueError("2026-04 한국 출발 금액이 알려진 단계표와 맞지 않음: [..]")`.
  - `build_surcharge(csv_path, params) -> dict` → `{"schema": 1, "months": [{"month", "stage", "zone_usd": [6], "dom_krw_net", "notice": url}], "latest": month, "rule": {"start_cents": 150, "step_cents": 10, "max_stage": 33, "cap_usd_bbl": 197.4, "window": "전전월 16일~전월 15일"}, "sources": [...]}`.
  - CLI: `python -m pipeline.surcharge` → `site/public/data/surcharge.json` 쓰기; `--check` → 다시 만들어 파일과 다르면 종료코드 1(스펙 5-3 "이번 달 할증료 단계(수동 CSV를 검증)").

- [ ] **Step 1: 실패하는 테스트**
  - `test_stage_of_matches_known_rows`: (11,14,17,20,22,25) → 7, (52,66,80,95,107,126) → 33, (40,51,61,73,82,95) → 25.
  - `test_unknown_amounts_fail_loudly`: (11,14,17,20,22,26) → `ValueError`이고 메시지에 금액.
  - `test_build_from_repo_csv`: 실제 CSV로 16개월, 2026-05 단계 33, 2026-12 단계 25, `latest == "2026-12"`, 모든 `notice`가 `https://www.jejuair.net/`로 시작.
  - `test_check_detects_stale_json`(tmp): 파일 숫자 하나 바꾸면 `--check` 종료코드 1.
- [ ] **Step 2:** FAIL → **Step 3:** 구현·CSV 작성·JSON 생성 → **Step 4:** `IATA_ENABLED=true .venv/Scripts/python -m pytest -q` PASS, `python -m pipeline.surcharge --check` 0, `python -m pipeline.rights_check --repo` 0
- [ ] **Step 5: Commit** — `feat(data): 제주항공 유류할증료 공지 스냅숏과 단계 자료`

### Task 2: 고도계 — 유류할증료 단계

**Files:** Create `site/src/lib/surcharge.ts`, `site/src/components/board/DepartureBoard.tsx`, `site/src/components/board/DepartureBoard.test.tsx`, `site/src/components/Altimeter.tsx`, `site/src/components/Altimeter.test.tsx`; Modify `site/src/App.tsx`(시뮬레이터 바로 아래)

**Interfaces:**
- Consumes: Task 1 JSON.
- Produces: `loadSurcharge(base)`/`parseSurcharge(raw)`(계획 1 로더와 같은 규칙, 실패 → `null`), `Altimeter({ today?: Date })`(자체 로딩), 공용 `DepartureBoard({ title, columns, rows, caption? })` — `columns: { key; label; chars: number; align?: "left" | "right"; phone?: "hide" | "only" }[]`, `rows: { id: string; status?: "cap" | "now" | "up" | "down"; cells: Record<string, string> }[]`. `<table>`로 그려(머리 `<th scope="col">`), 칸마다 `chars` 폭 고정폭 글자 칸, `status`는 행 `data-status`와 비고 색(cap·up 앰버, down 민트, now 테두리). `phone: "hide"` 열은 sm 미만에서 숨기고 `"only"` 열은 sm 미만에서만 보인다(360px 가로 스크롤 없음). 글자 뒤집기는 `canAnimate()`일 때 처음 보일 때 한 번(행마다 짧은 지연), 아니면 정지.
- 화면: 반원 계기판 SVG(0~33, 33 = 천장 "33단계 · MOPS 470¢/gal ≈ $197.4/bbl" 앰버), 바늘 = 표시 달의 단계. 표시 달 = 오늘(KST)의 연-월이 자료에 있으면 그 달("이번 달 발권분 N단계"), 없으면 `latest`("최신 공지 YYYY-MM · N단계"). 단계 규칙 한 줄("MOPS 월평균 150¢/gal부터 10¢마다 1단계, 최대 33단계")과 표시 달 공지 링크. 그 옆(모바일은 아래)에 전광판 "DEPARTURES · 유류할증료(한국 출발)": 2026년 발권월 12행, 열 발권월 · 단계 · 1구간 · 6구간(`phone: "hide"`) · 금액 `$9~22`(`phone: "only"`) · 비고(33단계 "CAP", 표시 달 "NOW", 전월 대비 "▲+12"/"▼−4").
- 섹션 제목 "고도계 — 유류할증료 단계", `aria-labelledby`.

- [ ] **Step 1: 실패하는 테스트**: `DepartureBoard` — 열 머리·행 수·`data-status`, `phone` 열 클래스(`hidden sm:table-cell`/`sm:hidden`), `canAnimate` false면 글자가 바로 최종값. `Altimeter` — 오늘 2026-12-03 → "이번 달 발권분 25단계"와 2026-12 행 `data-status="now"`; 오늘 2027-01-05 → "최신 공지 2026-12"; 전광판 12행 중 2026-05 행만 "CAP"; 2026-04 행 비고 "▲+12"; 404 → "할증료 자료를 불러오지 못했습니다".
- [ ] **Step 2:** FAIL → **Step 3:** 구현 → **Step 4:** `npm --prefix site test -- --run` PASS
- [ ] **Step 5: Commit** — `feat(site): 고도계(유류할증료 단계)`

### Task 3: 항로 — 시차 빔

**Files:** Create `site/src/components/magicui/animated-beam.tsx`(레지스트리 `animated-beam.json` 복사, MIT 머리말), `site/src/components/LagRoute.tsx`, `site/src/components/LagRoute.test.tsx`; Modify `site/src/App.tsx`, `THIRD_PARTY_NOTICES.md`(Magic UI 파일 목록에 animated-beam)

**Interfaces:**
- Consumes: Task 2 `loadSurcharge`, 계획 1 `loadMarket`(걸프연안 일별).
- Produces: `LagRoute()`. 노드 세 개 "가격 관측 창(전전월 16일~전월 15일)" → "발권월 단계" → "탑승월(평균 약 1.6개월 뒤)"을 빔으로 잇는다(`canAnimate()`가 false면 정적 선). 그 아래 한 문단은 **자료로 계산한 2026년 예**: 걸프연안 월평균이 가장 크게 오른 달(`market.json` 2026 월평균의 전월 대비 최대 상승월, 2026-03)과, 그 달 발권 단계 → 다음 달 → 단계가 처음 33에 닿은 달을 문장에 넣는다("2026-03 걸프연안 월평균 +X% 급등 → 3월 발권분은 6단계(1~2월 가격) → 4월 18단계 → 5월 33단계"). 리드타임 1.6개월은 팀 조사 D(DART 선수금 역산)라고 출처 줄.
- [ ] **Step 1: 실패하는 테스트**: 노드 세 문구가 보인다; 지어낸 surcharge·market로 문장에 최대 상승월과 단계 경로가 계산돼 들어간다; 자료 둘 중 하나가 없으면 예시 문장 없이 노드와 일반 설명만.
- [ ] **Step 2:** FAIL → **Step 3:** 구현 → **Step 4:** PASS, 빌드 성공
- [ ] **Step 5: Commit** — `feat(site): 항로(할증료 시차) 설명과 Animated Beam`

### Task 4: 2026 분기 재현 자료

**Files:**
- Create: `model/data/dart_fuel_2026.json`, `model/data/pax_2026.json`, `model/data/replay_inputs.json`, `pipeline/replay.py`, `site/public/data/replay_2026.json`, `tests/test_replay.py`
- Modify: `.github/workflows/pages.yml`(build job `python -m pipeline.replay --check`)

**Interfaces:**
- Consumes: Task 1 CSV·`stage_of`, `params_v4c.json`(`weights`, `gap` 조건), `pipeline.h10.fetch_h10_krw`.
- 원자료(공개, 출처 URL 포함):
  - `dart_fuel_2026.json`: `{"unit": "USD 천", "1Q": 93646, "H1": 216473, "9M": 349282, "filings": {"1Q": "20260515002947", "H1": "20260814003505", "9M": "20261116001567"}, "url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=<접수번호>"}`(별도, 사업의 내용 II-3 항공유 매입액).
  - `pax_2026.json`: 월(2026-01..10)별 한국 출발 국제선 여객 구간 1~6 합계, 거리구간 미분류 여객, 국내선 여객 — 팀 `06_제주항공/실증자료/…_노선별_여객실적.csv`(항공정보포털 노선별)와 `02_조사/J_data/monthly_pax_2025_2026.csv`(JJA·DOM)에서 집계한 숫자만, 출처 URL `https://www.airportal.go.kr/stats/transport/dailyRoute.do`.
  - `replay_inputs.json`(고정 스냅숏, `--refresh-inputs`일 때만 다시 만듦): 걸프연안 월평균 2025-12 ~ 2026-11(`market.json` 일별의 월평균·관측 수), H.10 월평균 2025-12 ~ 2026-09(`fetch_h10_krw(900)`의 월평균·관측 수).
- Produces: `build_replay(root) -> dict` →
  - 분기(1Q26·2Q26·3Q26): `fuel_usd_k`(2Q = H1 − 1Q, 3Q = 9M − H1), `fx_q`(H.10 분기 평균), `fuel_krw`(억), `surcharge_krw`(억), `gap_krw`(억), `a_receipt`: `{"0","20","40": 억}`.
  - 월 할증료 수입(탑승월 m) = Σₖ wₖ × [Σ_z pax_z(m) × usd_z(m−k) × FX(m) + pax_dom(m) × dom_krw_net(m−k)], k = 0..4, wₖ = `params.weights`. 국제선은 한국 출발 여객만(해외 출발·환승 할증료 제외), 국내선은 공급가액. 실제 여객이라 수요 반응은 이미 들어 있으므로 `eps`를 다시 곱하지 않는다.
  - "A안이었다면"(Term Sheet 조건을 2026년에 적용한 가정): 체결 2025-12-30, 선도 = 2025-12 걸프연안 월평균 평탄, 기준선 = 선도 × 2025-12 H.10, K1 = min(1.20 × 기준선, 260,000), K2 = min(K1 + 80,000, 260,000); 관찰월 o(2026-01..08) ↔ 탑승월 o+1, 수량 탑승 4~6월 150,000·그 외 90,000 bbl; 수취 = clip((걸프연안 월평균(o) + p) × FX(o) − K1, 0, K2 − K1) × 수량, p ∈ {0, 20, 40}, 탑승월 분기로 합산.
  - `assumptions`(문장 목록: 위 정의, 미분류 여객 수, 해외 출발 제외, 4Q 공시 전이라 1~3분기만, "가정 기반 재현이지 실제 손익 아님"), `sources`(DART 3건, 항공정보포털, 제주항공 공지, EIA, H.10).
  - CLI: `python -m pipeline.replay [--refresh-inputs]`, `--check`(다시 만들어 비교).
- [ ] **Step 1: 실패하는 테스트**
  - `test_quarters_sum_to_9m_disclosure`: 세 분기 `fuel_usd_k` 합 == 349,282.
  - `test_cohort_uses_issue_month_amounts`: 지어낸 2개월 자료에서 탑승월 m 수입이 Σₖ wₖ × (m−k 발권 금액)과 같다.
  - `test_unclassified_routes_are_excluded_and_counted`: 미분류 여객은 수입에 안 들어가고 `assumptions`에 그 수가 나온다.
  - `test_a_receipt_non_decreasing_in_premium` 그리고 K2 − K1 ≤ 80,000, K1 ≤ 260,000.
  - `test_check_detects_stale_output`(tmp).
- [ ] **Step 2:** FAIL → **Step 3:** 구현, 원자료 세 파일 작성(`pax_2026.json`은 팀 CSV 집계 한 번, 집계 스크립트는 저장소에 넣지 않고 숫자와 출처만), `--refresh-inputs`로 스냅숏, 생성
- [ ] **Step 4:** PASS, `--check` 0, `rights_check --repo` 0. 9M 연료비 원화가 DART 손익 연료비 5,003억(연결)과 같은 크기(±10%)인지 눈으로 확인해 ledger에 기록(별도 vs 연결이라 같지 않아도 됨)
- [ ] **Step 5: Commit** — `feat(data): 2026 분기 재현(DART 매입액·공지 단계·항공정보포털 여객)`

### Task 5: 블랙박스 — 2026 재현 화면

**Files:** Create `site/src/lib/replay.ts`, `site/src/components/Replay2026.tsx`, `site/src/components/Replay2026.test.tsx`; Modify `site/src/App.tsx`

**Interfaces:**
- Consumes: Task 4 JSON.
- Produces: `Replay2026()`(자체 로딩). 제목 "블랙박스 — 2026년 재현(분기)", 첫 줄 "가정 기반 재현이지 실제 손익 아님". 분기 표는 Task 2 `DepartureBoard`("ARRIVALS · 2026 분기 재현": 분기 · 연료비 · 할증료 수입 · 남는 갭 · 환율(`phone: "hide"`) · A안이었다면(추정) `X~Y억`, 갭이 전 분기보다 커지면 "up") + 분기별 가로 막대(연료비 회색, 수입 민트, 갭 앰버) + "A안이었다면" 범위(0~+40 최소~최대, "추정" 배지). 아래 `<details>` "재현의 조건"에 `assumptions`, 출처 링크 목록.
- [ ] **Step 1: 실패하는 테스트**: 지어낸 JSON으로 분기 3행과 "가정 기반 재현이지 실제 손익 아님", "추정" 배지, 범위 문구 "X억~Y억"; 404 → "재현 자료를 불러오지 못했습니다".
- [ ] **Step 2:** FAIL → **Step 3:** 구현 → **Step 4:** PASS
- [ ] **Step 5: Commit** — `feat(site): 블랙박스(2026 분기 재현)`

### Task 6: 이륙 전 체크리스트

**Files:** Create `site/src/content/checklist.ts`, `site/src/components/Checklist.tsx`, `site/src/components/Checklist.test.tsx`; Modify `site/src/App.tsx`(시세 차트와 IATA 카드 사이 — 스펙 5-1 #7 순서)

**Interfaces:**
- Produces: `CHECKLIST: { group: "회계" | "규제" | "실행 절차"; items: { text: string; source: { label: string; url: string } }[] }[]`, `Checklist()`.
- 내용은 팀 조사 H에서 **공개 근거가 링크된 문장만**: 회계(K-IFRS 1109 — 옵션 내재가치만 위험회피수단 지정, 시간가치 변동은 기타포괄손익(헤지원가), 문서화 요건), 규제(자본시장법 — 일반투자자의 장외파생상품은 위험회피 목적 거래로 제한(시행령 제186조의2), 풋 매도가 들어간 구조는 위험회피 목적·한도 확인이 더 까다로움), 실행 절차(KYC → 거래 한도 → ISDA 기본계약·CSA → 내규·이사회 승인 → 체결, 콜 매입만이면 6~12주 가정). 각 항목 출처는 ifrs.org·law.go.kr·isda.org 등 H의 링크. 회사 내부 사정 추측 문장 금지.
- 화면: 세 묶음의 체크 표시 목록(장식용 체크, 상태 저장 없음), 항목마다 출처 링크(새 탭).
- [ ] **Step 1: 실패하는 테스트**: 묶음 3개, 모든 항목 `source.url`이 `https://`; 화면에 세 묶음 제목과 링크 수 = 항목 수.
- [ ] **Step 2:** FAIL → **Step 3:** 구현(H 원문을 읽고 옮김) → **Step 4:** PASS
- [ ] **Step 5: Commit** — `feat(site): 이륙 전 체크리스트(회계·규제·실행)`

### Task 7: 크레딧·출처와 시세 차트 색

**Files:** Modify `site/src/components/Footer.tsx`, `site/src/components/PriceChart.tsx`, `site/src/App.tsx`, 테스트 `site/src/components/Footer.test.tsx`(새로)

**Interfaces:**
- Consumes: 계획 2 `loadSimManifest`(판 번호).
- Produces: `Footer({ market, simVersion })` — 기존 내용 + "시뮬레이터 판 v1.0(계산일)" + 데이터 출처에 STEO·DART·항공정보포털·제주항공 유류할증료 공지·IATA(켜져 있을 때 카드에 이미 표기) 줄. `PriceChart`의 항공유는 `BaselineSeries`(기준값 = 표시 구간 첫 값, 위 에메랄드 `--color-up`·아래 코랄 `--color-down` 그라데이션, 범례 문구 "기준(2024-01 첫 값) 위 에메랄드·아래 코랄").
- [ ] **Step 1: 실패하는 테스트**: Footer에 "판 v1.0", "STEO", "DART", "항공정보포털"이 보이고 `simVersion` 없으면 판 줄 없음.
- [ ] **Step 2:** FAIL → **Step 3:** 구현 → **Step 4:** PASS, 빌드 ≤ 250KB
- [ ] **Step 5: Commit** — `feat(site): 크레딧·출처 보강과 시세 차트 상승·하락 색`

### Task 8: 문서·점검·배포

**Files:** Modify `README.md`, `THIRD_PARTY_NOTICES.md`, `requirements-dev.txt`

- [ ] **Step 1:** README — "한눈에 보기"에 설명 섹션 한 줄, 새 절 "설명 섹션"(고도계·항로·블랙박스·체크리스트와 각 자료·갱신법: 새 공지가 나오면 `model/data/surcharge_notices.csv`에 한 줄 → `python -m pipeline.surcharge`), 진행 상황에 계획 3 완료. THIRD_PARTY_NOTICES 데이터 표에 DART·항공정보포털·제주항공 공지 행. `requirements-dev.txt`에서 numpy를 현재 버전으로 고정(계획 2 미룬 항목: 난수 흐름이 바뀌면 주간 갱신 job의 pytest가 막힘).
- [ ] **Step 2:** 확인 — pytest, vitest, `rights_check --repo`, `sim_check`, `surcharge --check`, `replay --check`, 빌드 ≤ 250KB, 로컬 미리보기 CDP 360·1280(가로 스크롤 없음, 섹션 순서는 스펙 5-1 그대로: 시뮬레이터 → 고도계 → 항로 → 블랙박스 → 시세 차트 → 체크리스트 → IATA → 하단)
- [ ] **Step 3: Commit & push** — `docs: 설명 섹션과 출처`, 실행 성공·배포 사이트 확인. 최종 리뷰와 그 수정이 끝난 뒤 `v1.0` 태그를 만들어 push(스펙 5-3 "공개 시점 v1.0 태그").
