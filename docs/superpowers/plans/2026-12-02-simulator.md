# Fuel Hedge Flight Deck — 계획 2: 시뮬레이터

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 팀 v4c 모델의 계산 엔진을 공개 저장소로 옮기고(같은 입력이면 같은 숫자), 입력을 공개 자료로 바꿔 구조 × 계약 축 × 시나리오 격자를 판(v1.0)으로 미리 계산한 뒤, 첫 화면 맨 위 히어로 시뮬레이터(A안 기본 / B안 / 헤지 없음)로 보여 준다.

**Architecture:** `model/`(numpy)은 v4c 함수를 전역 상수 대신 `Inputs` 객체를 받는 `Model` 클래스로 옮긴 엔진이다. `pipeline/build_sim.py`가 공개 입력(STEO 스냅숏·`market.json`·팀 공개 매개변수)으로 격자를 계산해 `site/public/data/sim/v1/`에 판 JSON을 쓰고, 프런트 `Simulator`가 manifest와 시나리오 파일을 불러 칸을 고른다. 격자는 주간 갱신 대상이 아니다.

**Tech Stack:** Python 3.13 + numpy + openpyxl(STEO 읽기, 개발용), pytest. 프런트는 계획 1과 같음(React 19·TS·Tailwind v4·Vitest).

**Spec:** `docs/superpowers/specs/2026-12-02-fuel-hedge-flight-deck-design.md` (5-1 #2, 5-3, 5-4, 6). 출발 모델: 팀 v4c(`시뮬레이션_v4_jeju.py`, 결과 `stress_data/v4_key.json`) — 로컬 팀 폴더, 환경 변수 `TEAM_V4_DIR`로 가리킨다(경로는 저장소에 적지 않는다).

## Global Constraints

- 팀 모델의 선도커브(CME SGB·AKS 기반), 2026 하반기 MOPS 월평균, 산정 MOPS 값은 저장소·사이트·테스트 자료·커밋 메시지에 넣지 않는다. MOPS·CME·ICE·FRED 값 금지(권리 검사 `--repo`가 커밋 전·CI에서 본다).
- v4 재현 테스트는 로컬에서만 실제 입력으로 돈다(`TEAM_V4_DIR` 없으면 skip). 저장소에는 가짜 입력 기준값 테스트만 숫자를 담는다.
- 격자는 판마다 고정: 모델 가정을 바꿀 때만 다시 계산해 새 판으로 커밋. 환율은 판 기준일의 H.10 값으로 고정.
- 모든 숫자에 출처와 가정: 시뮬레이터 옆 "숫자의 조건" 상자에 선도경로·MOPS 대용·환율·변동성·팀 발표와 다른 이유.
- 시뮬레이터 옆 "교육용 예시 · 투자 권유 아님 · 제주항공과 무관". 제주항공에 관해서는 공개 사실만, 의도·계획 추측 문장 금지. 팀원 실명 금지.
- 한국어 화면, 360px에서 조작부가 결과 위로 세로로 쌓이고 가로 스크롤 없음, `prefers-reduced-motion`이면 숫자 애니메이션 끔, 첫 화면 JS gzip ≤ 250KB.
- 금액 단위는 억원(소수 0자리 표시, JSON은 소수 1자리), 확률은 %(소수 1자리 표시, JSON은 소수 4자리).
- ID 형식(파이썬·TS 동일): 전략 `none`, `A-q{q:.1f}-a{alpha:.2f}-r{r1:.1f}`, `B-q{q:.1f}-p{k1만}-{k2만}-r{r1:.1f}`; 시나리오 `v{vol%}-j{0|1}-p{premium}`(예: `A-q1.0-a1.20-r1.0`, `B-q1.5-p13-11-r0.5`, `v53-j0-p20`).

## Review Focus

1. 시나리오 파일 하나만 404·깨짐 — 조작부는 그대로 쓰이고 결과 칸에만 "이 시나리오 자료를 불러오지 못했습니다", 다른 시나리오로 바꾸면 회복. → Task 6 `scenario 404 keeps controls`.
2. 행사가 계수가 커서 K1이 26만원 상한에 걸려 K1 = K2(폭 0)인 달 — 그 달 수취 0, 최대 수취가 그만큼 줄고 0으로 나누는 계산 없음. → Task 2 `test_zero_width_months_pay_nothing`.
3. B안 α\* 탐색이 구간 끝(1.0·1.6)에 걸림 — 남는 프리미엄을 비용에 더하고 `zero_cost: false`로 표시, 화면은 "제로코스트 아님: 선지급 X억". → Task 2 `test_alpha_star_at_bound_keeps_residual`, Task 6 `non-zero-cost B shows residual`.
4. 분포 꼬리가 히스토그램 범위를 넘는 경로 — 양 끝 칸에 합쳐 합계 = 경로 수, 화면 끝 칸 눈금은 "이하/이상". → Task 4 `test_histogram_clips_tails_and_sums_to_n`, Task 6.
5. 구조를 바꿨다 돌아오면 그 구조의 축 선택이 유지되고, A/B 비교 줄은 같은 시나리오에서 각 구조의 현재 축 값을 쓴다. → Task 6 `axes persist per structure`.

---

### Task 1: v4c 엔진 이식 + 재현 테스트

**Files:**
- Create: `model/__init__.py`, `model/inputs.py`, `model/engine.py`, `tests/conftest.py`, `tests/test_model_engine.py`, `tests/local/__init__.py`, `tests/local/test_v4_reproduction.py`
- Modify: `requirements-dev.txt`(`numpy>=2.1`, `openpyxl>=3.1` 추가), `.github/workflows/pages.yml`(build job: `pip install -r requirements-dev.txt` → `python -m pytest -q`를 `npm ci` 앞에)

**Interfaces:**
- Produces:
  - `model.inputs`: `GapTerms`(frozen dataclass: `alpha, safe_krw, width_krw, put_k1, put_k2, q_peak, q_base, peak_months, reduce_pct, reduce_pct_peak, reduce_trigger, w_basis, k2_cap_safe, q_put_peak, q_put_base`), `Inputs`(frozen dataclass: 팀 `INPUTS`의 키 그대로, 단 `fwd: tuple[float, ...]`(15개 = 2027-01..2028-03, 팀의 `fwd_2027 + fwd_2028`), `hist_2026: tuple`(6개 = 2026-07..12), `basis_known: dict[str, float]`, `gap: GapTerms`), `from_team_v4(d: Mapping) -> Inputs`.
  - `model.engine`: 모듈 함수 `stage(p, spec) -> ndarray`(v4c와 같은 단계 규칙)와 `Strategy`(frozen dataclass: `id: str, kind: Literal["none", "gap"], alpha: float = 0.0, put: bool = False, r1: float = 0.0, premium_krw: float = 0.0`), `Model(inp: Inputs)`. 메서드: `simulate_paths(n, sigma, seed, jump=None)`, `path_from_monthly(levels)`, `surcharge_rev_krw(paths, fx, dm_i, dm_d)`, `fuel_cost_krw(pavg, fx, dm_i, dm_d)`, `budget() -> ndarray(12,)`, `fixed_strikes(alpha)`, `gap_premium(alpha, sig_call, sig_put) -> (cs_억, ps_억)`, `solve_alpha(sig_call, sig_put, lo=1.0, hi=1.6) -> tuple[float, bool]`(둘째 값 = 구간 안에서 제로코스트가 됐는지; v4c는 구간 끝이면 끝값을 돌려줌 — 그때 False), `gap_flows(paths, pavg, fx, dm_i, dm_d, alpha, put)`, `pay1(pavg, fx, r1)`, `prem1_total_krw(r1, sig)`, `evaluate(paths, strategies, fx=None, dm_i=None, dm_d=None) -> list[dict]`.
  - `tests/conftest.py`: 픽스처 `fake_inputs(fwd=100.0, hist=100.0, **gap_overrides) -> Inputs` — 지어낸 값: `V_year 3.0, N1 2.5, FX 1300.0, rf 0.04, eps 0.3, dom_krw_per_stage_net 1500.0, pax_dom 4_000_000, pax_zone (1_000_000,)×6, jeju_table_known {10: (10,12,14,16,18,20), 33: (40,50,60,70,80,90)}, cap_intl 197.4, intl (150,10,33), dom (120,20,25), weights (0.20,0.35,0.20,0.12,0.13), val_date 2026-12-30, vol_quote 0.56, vol_mid 0.53, margin 0.03, vol_real {"낙관": 0.36, "기본": 0.53, "보수": 0.77}, jump {lam 0.5, mean_log 0.45, sd_log 0.20, half_life_m 3.0}, jump_stat 같은 모양, n_paths 2000, seed 1, days 21, thresholds (500,1000,1500), q_share (0.25,)×4`, `gap`은 Term Sheet 계약 조건(α 1.20, 안전선 260,000, 폭 80,000, 풋 130,000/110,000, 수량 150,000/90,000, 2분기 4~6월, 축소권 15%/30%·트리거 0.85, 기준선 가중 (0.4,0.4,0.2), K2 상한, 풋 수량 95,000/90,000), `fwd` 15개·`hist_2026` 6개는 인자 값으로 채움, `basis_known` {}.
  - `evaluate` 결과 dict: `id, mean, p5, p50, p95, p99, peak_p95, exceed: {"500","1000","1500": float}, premium, receipt_mean, put_pay_mean`(억원) + `annual: ndarray`(히스토그램용, JSON에 쓰지 않음).
- 이식 규칙: v4c의 `simulate_paths`·`stages_from_paths`·`basis_from_paths`·`surcharge_rev_krw`·`fuel_cost_krw`·`fixed_strikes`·`gap_premium`·`solve_alpha`·`gap_flows`(고정 행사가 경로만)·`hedge12_flows`의 ① 부분·`prem1_total_krw`·`evaluate`를 **연산 순서까지 그대로** 옮긴다(재현이 비트 단위로 맞게). 모듈 전역(`I`, `NH`, `CAL`, `FWD`, `MONTH_LEVEL`, `Q_SHARE_M`, `N1_M`, `CONS_M`, `JEJU_TBL`, `REV_I_USD`, `RPS_D_KRW`, `Q_OBS`, `Q_PUT_OBS`)은 `Model.__init__`에서 만든다. ②·v3 조합·B안 원안(기준선 연동)·결정적 스트레스·엑셀 출력은 옮기지 않는다.
- `evaluate`: `fx`·`dm_i`·`dm_d` 기본값은 `full(NM, inp.FX)`·`ones`. 전략별 `rec = gap rec + pay1(r1)`, `prem[:, 0] += premium_krw`, `hedged = dev - rec + pay + prem`, `dev = (fuel - rev) - budget`.

- [ ] **Step 1: 실패하는 테스트**
  - `tests/test_model_engine.py`(`fake_inputs()` 픽스처):
    - `test_flat_forward_budget_path_has_zero_deviation`: 결정적 기본 경로(`path_from_monthly(MONTH_LEVEL)`)를 `evaluate`하면 `none`의 `mean == pytest.approx(0, abs=1e-9)`.
    - `test_none_strategy_has_no_cashflows`: `premium == receipt_mean == put_pay_mean == 0`.
    - `test_same_seed_same_paths`: `simulate_paths(100, 0.5, 7)` 두 번이 `np.array_equal`.
    - `test_stage_rule`: 147.0 $/bbl(= 350¢/gal) → 국제선 단계 21(`(350−150)/10+1`), 33단계 상한, 0 하한.
  - `tests/local/test_v4_reproduction.py`(`TEAM_V4_DIR` 없으면 `pytest.skip`): 팀 `.py`에서 `ast`로 `INPUTS = dict(...)` 노드만 꺼내 `eval`(`{"dt": datetime}`)해 `from_team_v4`로 넣고, 기본 세트(σ 0.53, 점프 없음, 팀 시드·경로 수)를 돌려 `v4_key.json`의 `mc_key["기본 53% · 점프 없음"]` 중 이름이 `무헤지`, `A안'(선지급`, `B안'(제로코스트`, `결합a'`로 시작하는 4행과 `평균·P95·P99·누적최고점P95·프리미엄평균·수취평균·풋지급평균·초과확률_1000`을 `pytest.approx(rel=1e-9, abs=1e-9)`로 비교. `alpha_star`, `A_prem`도 같은 허용치. 매핑: 무헤지 → `none`; A안' → `gap, alpha 1.20, premium = gap_premium(1.20,…)[0]`; B안' → `gap, alpha = solve_alpha(…)[0], put True, premium = max(0, cs − ps)`; 결합a' → A안' + `r1 1.0`, premium에 `prem1_total_krw(1.0, vol_quote)` 더함. 가격결정 변동성: 콜 `vol_quote`, 풋 `vol_mid − margin`.
- [ ] **Step 2:** `.venv/Scripts/python -m pytest tests/test_model_engine.py -q` → FAIL(`model` 없음). `TEAM_V4_DIR=<팀 모델 폴더> .venv/Scripts/python -m pytest tests/local -q` → FAIL
- [ ] **Step 3:** 구현(위 이식 규칙). `pip install numpy openpyxl`을 `.venv`에.
- [ ] **Step 4:** 두 명령 모두 PASS. 재현 테스트 출력에 팀 숫자를 찍지 않는다(assert만). `python -m pipeline.rights_check --repo` → 0
- [ ] **Step 5: Commit** — `feat(model): v4c 엔진 이식과 재현 테스트(로컬 전용)`

### Task 2: 계약 축 — 수량 배율·행사가 계수·풋 행사가·① 비율

**Files:** Modify `model/engine.py`; Test `tests/test_model_axes.py`, `tests/fixtures/model_golden.json`

**Interfaces:**
- Consumes: Task 1 `Model`, `Strategy`.
- Produces: `Strategy`에 `q_mult: float = 1.0`, `put_k: tuple[int, int] | None = None`(원/bbl, None이면 `gap.put_k1/put_k2`), `zero_cost: bool = True` 추가. `gap_premium(alpha, sig_call, sig_put, q_mult=1.0, put_k=None)`, `solve_alpha(sig_call, sig_put, lo=1.0, hi=1.6, put_k=None) -> tuple[float, bool]`, `gap_flows(..., q_mult=1.0, put_k=None)`, `max_receipt(alpha, q_mult) -> float`(억, Σ(K2−K1)×Q), `max_put_pay(q_mult, put_k) -> float`(억). `make_strategy(model, structure: Literal["none","A","B"], q_mult=1.0, alpha=1.20, put_k=(130_000, 110_000), r1=0.0) -> Strategy`(가격결정 변동성은 Task 1과 같음; A는 `premium = cs + prem1(r1)`; B는 α\*를 풀어 `premium = max(0, cs − ps) + prem1(r1)`, `zero_cost` = 구간 안 해 여부; `id`는 Global Constraints 형식).
- 수량 배율은 콜·풋 명목(`Q_OBS`, `Q_PUT_OBS`)에 똑같이 곱한다(그래서 B의 α\*는 배율과 무관). 축소권·초과헤지 계산도 배율 적용 뒤 수량으로.

- [ ] **Step 1: 실패하는 테스트**(Task 1 가짜 입력, `n_paths` 2000, 시드 고정)
  - `test_premium_scales_with_quantity`: A의 `gap_premium(1.2, …, q_mult=1.5)[0] == approx(1.5 × q_mult=1.0 값, rel=1e-12)`, `max_receipt`도 1.5배.
  - `test_receipt_mean_non_decreasing_in_quantity`: q 0.5 ≤ 1.0 ≤ 1.5.
  - `test_zero_width_months_pay_nothing`: `fwd`를 200.0으로 올린 입력에서 α 1.30 → 모든 달 K1 = K2 = 260,000 → `gap_flows` 수취 전부 0, `max_receipt == 0`, 예외 없음.
  - `test_alpha_star_zero_cost_inside_bounds`: 기본 풋(13/11만)에서 `solve_alpha` → `(a, True)`, `|cs(a) − ps(a)| < 1e-6`억.
  - `test_alpha_star_at_bound_keeps_residual`: 풋 행사가를 (60_000, 50_000)으로 낮춰 풋 수취가 거의 0 → `(1.6, False)`, `make_strategy(...,"B",...)`의 `premium > 0`, `zero_cost is False`.
  - `test_ids_match_format`: `make_strategy(m,"A",1.0,1.20,r1=1.0).id == "A-q1.0-a1.20-r1.0"`, `make_strategy(m,"B",1.5,put_k=(130_000,110_000),r1=0.5).id == "B-q1.5-p13-11-r0.5"`, `none` → `"none"`.
  - `test_mean_identity`: 모든 전략에서 `mean == approx(none.mean − receipt_mean + put_pay_mean + premium, abs=1e-6)`.
  - `test_golden_fake_inputs`: σ 0.53·점프 없음·시드 1·n 2000에서 `none`, A 기본, B 기본, A `r1=1.0`의 `mean·p95·p99·premium·receipt_mean·put_pay_mean`이 `tests/fixtures/model_golden.json`과 `rel=1e-9`. 파일은 Step 3 뒤 이 엔진으로 한 번 만들어 커밋(가짜 입력이라 공개 가능).
- [ ] **Step 2:** FAIL 확인
- [ ] **Step 3:** 구현 → 기준값 파일 생성 스크립트는 테스트 안의 `if os.environ.get("WRITE_GOLDEN")` 분기(평소엔 비교만)
- [ ] **Step 4:** `.venv/Scripts/python -m pytest -q` 전체 PASS, 로컬 재현 테스트도 다시 PASS(배율 1.0·기본 풋은 Task 1과 같은 숫자)
- [ ] **Step 5: Commit** — `feat(model): 계약 축(수량·행사가·풋·① 결합)과 기준값 테스트`

### Task 3: 공개 입력 — STEO 스냅숏과 조립

**Files:**
- Create: `pipeline/steo.py`, `model/params_v4c.json`, `model/inputs/steo_2026-11.json`, `model/public.py`
- Test: `tests/test_steo.py`, `tests/test_public_inputs.py`

**Interfaces:**
- Produces:
  - `pipeline.steo`: `STEO_URL = "https://www.eia.gov/outlooks/steo/xls/STEO_m.xlsx"`, `parse_steo(xlsx: bytes, series="JKTCUUS_$") -> dict`(→ `{"release": "2026-11", "completed": "2026-11-05", "series": ..., "unit": "$/gal", "values": {"YYYY-MM": float}}`; 시트 `2tab`에서 A열이 series인 행, 열 C부터 `Dates` 시트의 시작 연월(202201)부터 월 순서, 숫자 아닌 칸은 건너뜀; 발표월은 `2tab` 2행 제목의 "Short-Term Energy Outlook - November 2026"에서), `fetch_steo(opener=urlopen) -> bytes`(User-Agent `USER_AGENT`), CLI `python -m pipeline.steo --out model/inputs/` → `steo_<release>.json`(2026-07..2027-12만 저장, 출처 URL·조회일 포함).
  - `model/params_v4c.json`: 팀 `INPUTS`에서 `fwd_2027`·`fwd_2028`·`hist_2026`·`basis_known`·`FX`를 **뺀** 나머지(소비량·순델타·할증료 단계표·여객·수요 반응·단계 규칙·가중치·체결일·변동성·점프·경로 수·시드·임계치·`gap`·분기 비중)와 각 묶음의 출처 메모(`"_source"`: 순노출 v4·DART·공지·항공정보포털·팀 조사 E·G·J). 값은 v4c와 같게(로컬 재현 테스트가 `params_v4c.json` + 팀의 빠진 5개 키로 만든 입력이 `from_team_v4`와 같음을 확인하도록 Task 1 테스트에 한 줄 추가).
  - `model.public`: `monthly_means(points: list[[str, float]], months: list[str], min_obs=10) -> dict[str, float | None]`, `rescale(values: dict[str, float], anchor_month: str, anchor_level: float) -> dict[str, float]`(월별 값 × anchor_level ÷ values[anchor_month]; STEO $/gal → $/bbl ×42를 먼저), `public_inputs(params: dict, market: dict, steo: dict, anchor_month="2026-11") -> tuple[Inputs, dict]`.
- 공개 입력 규칙(스펙 5-4를 이렇게 구체화):
  - 선도경로 `fwd` 2027-01..12 = STEO 항공유(정유사 재판매가) ×42를 **2026-11 걸프연안 현물 월평균 수준으로 옮긴 값**(`rescale`, anchor = `market.json` 항공유 2026-11 월평균). 2028-01..03 = 2027-12 값 고정(v4c와 같은 방식).
  - `hist_2026` 2026-07..12 = 걸프연안 현물 월평균(관측 10개 이상인 달), 모자란 달은 옮긴 STEO 값.
  - `basis_known` = {}(산정 MOPS 쓰지 않음), `FX` = `market.latest.usdkrw.krw`.
  - provenance dict: `{"steo_release", "anchor_month", "anchor_level", "scale", "fx", "fx_date", "hist_source": {"2026-07": "EIA 월평균", ...}, "fwd_avg_2027"}`.

- [ ] **Step 1: 실패하는 테스트**
  - `test_steo.py`: openpyxl로 `Dates`(D5 = 202201) + `2tab`(2행 B열 "U.S. Energy Information Administration  |  Short-Term Energy Outlook  - November 2026", 한 행 A="JKTCUUS_$", C부터 72칸 = 지어낸 값 `1 + i/100`)을 가진 작은 xlsx를 메모리에 만들어 → `values["2027-12"] == approx(1.71)`, `release == "2026-11"`, 다른 series 이름이면 `ValueError`. CLI 저장 파일에 2026-06 이전 월 없음.
  - `test_public_inputs.py`(지어낸 market·steo): `rescale`가 anchor 달을 정확히 anchor_level로; 관측 9개인 달은 STEO 대체; 결과 `Inputs.basis_known == {}`, `fwd` 길이 15이고 마지막 3개 = 2027-12 값; `FX`가 market 값; provenance에 `scale`.
- [ ] **Step 2:** FAIL 확인
- [ ] **Step 3:** 구현 → `python -m pipeline.steo --out model/inputs/` 실행해 `steo_2026-11.json` 생성(실제 EIA 파일, 퍼블릭 도메인)
- [ ] **Step 4:** PASS, `python -m pipeline.rights_check --repo` → 0
- [ ] **Step 5: Commit** — `feat(model): 공개 입력(STEO 스냅숏·EIA 월평균·H.10)과 팀 공개 매개변수`

### Task 4: 격자 계산기와 판 v1.0 자료

**Files:**
- Create: `model/grid.py`, `pipeline/build_sim.py`, `pipeline/sim_check.py`, `site/public/data/sim/v1/manifest.json` + 시나리오 18개
- Test: `tests/test_grid.py`, `tests/test_sim_check.py`
- Modify: `.github/workflows/pages.yml`(build job 권리 검사 단계 뒤 `python -m pipeline.sim_check site/public/data/sim/v1`)

**Interfaces:**
- Consumes: Task 2 `make_strategy`, `Model.evaluate`, `max_receipt`, `max_put_pay`; Task 3 `public_inputs`.
- Produces:
  - 축(`model/grid.py` 상수): `AXES = {"A": {"q_mult": [0.5, 1.0, 1.5], "alpha": [1.10, 1.20, 1.30], "r1": [0.0, 0.5, 1.0]}, "B": {"q_mult": [0.5, 1.0, 1.5], "put": [[120_000, 100_000], [130_000, 110_000], [140_000, 120_000]], "r1": [0.0, 0.5, 1.0]}, "scenario": {"vol": [36, 53, 77], "jump": [0, 1], "premium": [0, 20, 40]}}`, `DEFAULTS = {"A": {"q_mult": 1.0, "alpha": 1.20, "r1": 1.0}, "B": {"q_mult": 1.0, "put": [130_000, 110_000], "r1": 1.0}, "scenario": {"vol": 53, "jump": 0, "premium": 0}, "threshold": 1000}`. 점프 1 = v4c `jump`(가정형: 연 0.5회·로그 평균 0.45·반감기 3개월). 변동성 36/53/77 = `vol_real`.
  - `run_scenario(model, strategies, vol, jump, premium, n, seed) -> dict`: 같은 시드로 경로 한 벌을 만들고, **예산·행사가·프리미엄은 프리미엄 0 기준**으로 고정한 채 실현 경로의 2027-01 이후(인덱스 `NH:`) 일별 값에만 `premium`($/bbl)을 더해 평가. 반환 `{"scenario": {...}, "edges": [41], "results": {id: {...}}}`.
  - 결과 칸: `mean, p5, p50, p95, p99, peak_p95, exceed{"500","1000","1500"}, premium, receipt_mean, put_pay_mean, receipt_max, put_pay_max, alpha, zero_cost, hist[40]`(억원 소수 1자리·확률 소수 4자리로 반올림). `edges`: 그 시나리오 모든 전략 `annual`의 0.5%·99.5% 분위를 50억 단위로 내림·올림한 구간을 40칸 등분. 범위 밖은 양 끝 칸에 합친다.
  - `build(version: str, out_dir: Path, n_paths: int, seed: int) -> None`: 전략 = `none` + A 27 + B 27(축 곱), 시나리오 18. `manifest.json` = `{"schema": 1, "version", "built", "n_paths", "seed", "axes", "defaults", "thresholds": [500, 1000, 1500], "strategies": [{"id","structure","q_mult","alpha","put","r1","zero_cost"}], "scenarios": [{"id","file","vol","jump","premium"}], "inputs": provenance + {"fwd_2027": [...], "hist_2026": [...]}, "conditions": [문장]}`.
  - `conditions`(계산값을 넣은 한국어 문장, 최소 이 8줄): ① 선도경로 = STEO <발표월>호 항공유 2027 월별 전망의 모양을 2026-11 걸프연안 현물 월평균($X)에 맞춰 옮김(배율 Y), 2027 평균 $Z — 팀 발표는 싱가포르 선물 기반 합성 커브라 숫자가 다름. ② MOPS 대용 = 걸프연안 경로 + 아시아 프리미엄(0/+$20/+$40), 2026년 월별 차이는 보도 기준 −$14~+$40, 걸프연안 기반 변동성·점프는 아시아 급등을 과소평가할 수 있음. ③ 2026-07~12 수준은 EIA 월평균(실제 산정 MOPS보다 낮았던 달이 있어 2027년 초 할증료 단계가 공지보다 낮게 계산될 수 있음). ④ 환율 = H.10 <값>원(<관측일>) 고정, 팀 발표 1,330원. ⑤ 변동성 36/53/77%·점프 = 팀 조사 E·G(EIA 걸프연안 일별). ⑥ 소비량·할증료 단계표·여객·수요 반응 = 팀 순노출 v4(DART·항공사 공지·항공정보포털). ⑦ 가격결정 = Black-76, 콜 변동성 56%(호가 가정)·풋 50%·무위험금리 3.9%(가정)·체결 2026-12-30, B안 행사가 계수 α\*는 제로코스트가 되도록 계산. ⑧ 경로 <n>개·시드 고정, 같은 시나리오 안의 전략은 같은 경로로 비교, 판 <version>은 주간 갱신하지 않음.
  - CLI: `python -m pipeline.build_sim --version v1.0 --out site/public/data/sim/v1 [--n-paths 20000] [--seed 20261202]`.
  - `pipeline.sim_check.check_sim(dir: Path) -> list[str]`: manifest·시나리오 스키마, manifest의 모든 전략 id가 모든 시나리오에 있음, `hist` 합 = `n_paths`, `p5 ≤ p50 ≤ p95 ≤ p99`, 초과확률이 임계치에 따라 줄어듦, A 프리미엄이 수량 배율에 비례(rel 1e-3, 반올림 감안), `mean ≈ none.mean − receipt_mean + put_pay_mean + premium`(abs 0.15). CLI 종료코드 0/1.

- [ ] **Step 1: 실패하는 테스트**(가짜 입력, n 500, 축은 테스트에서 줄여도 됨)
  - `test_histogram_clips_tails_and_sums_to_n`: 결과마다 `sum(hist) == n`, `len(edges) == 41`, 극단값을 넣은 배열이 끝 칸으로.
  - `test_premium_shift_only_moves_realized_paths`: premium 20 시나리오의 A `premium`이 premium 0과 같고(행사가·프리미엄 고정), `none.mean`은 커진다.
  - `test_same_paths_within_scenario`: A의 r1 0/1을 비교할 때 `none` 결과가 두 호출에서 동일(공통 경로).
  - `test_build_writes_manifest_and_files`(tmp, 축 축소): 파일 수 = 시나리오 수, manifest `defaults.threshold == 1000`, `conditions` 8줄 이상이고 "STEO"·"H.10"·"아시아 프리미엄" 포함, 어떤 파일 이름에도 권리 검사 금지어 없음.
  - `test_sim_check.py`: 정상 tmp 판 → `[]`; hist 합을 깬 파일·전략 하나 빠진 파일·p95 < p50인 파일 → 각각 위반 1건 이상.
- [ ] **Step 2:** FAIL 확인
- [ ] **Step 3:** 구현 → `python -m pipeline.build_sim --version v1.0 --out site/public/data/sim/v1` 실제 실행(경로 2만, 시간 기록)
- [ ] **Step 4:** PASS, `python -m pipeline.sim_check site/public/data/sim/v1` → 0, `python -m pipeline.rights_check --repo` → 0. 기본 시나리오에서 A(q 0.5·1.0·1.5, α 1.20, r1 0)의 P95가 늘지 않는지 확인(스펙 6 상식 검사) — 어긋나면 원인을 ledger에 적고 판정.
- [ ] **Step 5: Commit** — `feat(sim): 격자 계산기·검증기와 판 v1.0 자료`

### Task 5: 프런트 시뮬레이터 자료 로더

**Files:** Create `site/src/lib/sim.ts`, `site/src/lib/sim.test.ts`, `site/src/test/simSample.ts`

**Interfaces:**
- Consumes: Task 4 JSON 모양.
- Produces: 타입 `Structure = "A" | "B" | "none"`, `AxesA {q_mult; alpha; r1}`, `AxesB {q_mult; put: [number, number]; r1}`, `ScenarioSel {vol; jump; premium}`, `SimManifest`, `SimResult`, `SimScenario`; 함수 `strategyId(structure, axesA, axesB): string`, `scenarioId(s: ScenarioSel): string`, `parseSimManifest(raw): SimManifest | null`, `parseSimScenario(raw): SimScenario | null`, `loadSimManifest(base = import.meta.env.BASE_URL)`(`${base}data/sim/v1/manifest.json`), `loadSimScenario(file, base)`(`${base}data/sim/v1/${file}`) — 둘 다 실패·형식 오류면 `null`, `cache: "no-cache"` 없이 기본 캐시(판은 고정).
- `simSample.ts`: 지어낸 숫자의 작은 manifest(축 전체, 전략은 테스트에 필요한 id만)와 시나리오 2개(`v53-j0-p0`, `v53-j0-p20`).

- [ ] **Step 1: 실패하는 테스트** — `strategyId`가 Global Constraints 예시 3개와 같은 문자열; `scenarioId({vol:53,jump:0,premium:20}) === "v53-j0-p20"`; `parseSimManifest`가 schema≠1·축 없음에 `null`; `parseSimScenario`가 `edges` 길이 ≠ hist+1이면 `null`; `loadSimScenario` 404 → `null`, 경로가 `/b/data/sim/v1/v53-j0-p0.json`.
- [ ] **Step 2:** FAIL → **Step 3:** 구현 → **Step 4:** `npm --prefix site test -- --run` PASS
- [ ] **Step 5: Commit** — `feat(site): 시뮬레이터 자료 로더`

### Task 6: 히어로 시뮬레이터 화면

**Files:**
- Create: `site/src/components/sim/Simulator.tsx`, `SimControls.tsx`, `SimResults.tsx`, `SimHistogram.tsx`, `SimConditions.tsx`, `site/src/components/sim/Simulator.test.tsx`
- Modify: `site/src/App.tsx`(SimulatorSlot → Simulator), `site/src/App.test.tsx`; Delete: `site/src/components/SimulatorSlot.tsx`

**Interfaces:**
- Consumes: Task 5 전부, `NumberTicker`, `canAnimate`, `GridPattern`, `fmtNumber`, `fmtSigned`, `DISCLAIMER`.
- Produces: `Simulator()`(자체 로딩). 구성(위→아래, sm 이상은 조작부 왼쪽·결과 오른쪽 2열):
  - 제목 "할증료가 막지 못하는 구간, 얼마를 내고 어디까지 막을까?"(h1), GridPattern 배경, 면책 한 줄.
  - 구조 토글(라디오 그룹 `aria-label="구조"`): "A안 · 선지급 콜스프레드" / "B안 · 제로코스트(풋 매도)" / "헤지 없음".
  - 자동조종(구조별 축, 세그먼트 버튼 그룹마다 `aria-label`): A — "수량 배율"(0.5× / 1×(117만 bbl) / 1.5×), "행사가 K1 = 기준선 ×"(1.10 / 1.20 / 1.30), "상한 위 보완 ① $197.4 콜"(0% / 50% / 100% · 팀 권고). B — "수량 배율", "풋 매도 행사가"(12/10만 / 13/11만 / 14/12만 원), "상한 위 보완 ① $197.4 콜". 헤지 없음 — 축 없음. 시나리오 — "변동성"(낙관 36% / 기본 53% / 보수 77%), "급등 점프"(없음 / 있음), "아시아 프리미엄"(+$0 / +$20 / +$40). "임계치"(500억 / 1,000억 / 1,500억).
  - 결과 4칸: "P95 초과 비용"(선택 P95 억 + 작은 줄 "헤지 없음 X억 → ±Y억"), "<임계치>억 초과 확률"(% + "헤지 없음 X%"), "비용"(A: "선지급 X억"; B: zero_cost면 "최대 지급 X억 · 평균 지급 Y억", ①이 있으면 "· 선지급 Z억", zero_cost가 false면 "제로코스트 아님: 선지급 Z억"; 헤지 없음: "—"), "평균 수취"(억). 숫자는 `canAnimate()`이면 NumberTicker.
  - 비교 줄: "같은 시나리오에서 — A안 P95 X억 · B안 P95 Y억 · 헤지 없음 Z억"(A·B는 각자 현재 축).
  - 분포: `SimHistogram` 겹친 SVG(헤지 없음 회색, 선택 구조 민트, 임계치 앰버 세로선), x축 눈금 양 끝("≤ X억", "≥ Y억")과 0, `role="img"`와 요약 `aria-label`. 헤지 없음 선택 시 한 겹.
  - "숫자의 조건" `<details>`: manifest `conditions` 목록 + 판 번호·계산일.
  - 상태: manifest 로딩 "시뮬레이터 불러오는 중…", manifest 실패 "시뮬레이터 자료를 불러오지 못했습니다"(제목·면책은 보임), 시나리오 실패 시 결과 칸만 "이 시나리오 자료를 불러오지 못했습니다". 시나리오 파일은 id별로 메모리 캐시.
- 축 상태는 구조별로 따로 보관(구조를 바꿔도 유지).

- [ ] **Step 1: 실패하는 테스트**(`simSample`과 `fetch` 스텁)
  - `renders default A`: 처음 화면에 A안 선택, 결과 칸에 sample의 기본 A P95 값과 "선지급".
  - `switching to B shows put cost`: B 클릭 → "최대 지급"과 B P95.
  - `non-zero-cost B shows residual`: zero_cost false인 B id 선택 → "제로코스트 아님".
  - `axes persist per structure`: A에서 "1.5×" → B → A로 돌아오면 "1.5×"가 눌린 상태, 비교 줄의 A 값이 A 1.5× P95.
  - `scenario 404 keeps controls`: premium +$20 파일만 404 → 결과 칸 오류 문구, 조작부 버튼은 남고 +$0으로 돌아가면 값이 다시 보임.
  - `threshold switch changes probability label`: "1,500억" 클릭 → "1,500억 초과 확률".
  - `histogram ends are open`: 눈금 텍스트에 "≤"와 "≥".
  - `App.test`: 모든 fetch 404 → 시세 오류 문구, 시뮬레이터 오류 문구, 제목이 함께 보임.
- [ ] **Step 2:** FAIL → **Step 3:** 구현, `SimulatorSlot.tsx` 삭제
- [ ] **Step 4:** `npm --prefix site test -- --run` PASS, `npm --prefix site run build` 성공·첫 화면 JS gzip ≤ 250KB, 로컬 미리보기에서 CDP 확인(360px: scrollWidth = clientWidth, 조작부가 결과 위; 1280px: 2열) — 계획 1 Task 9와 같은 방식
- [ ] **Step 5: Commit** — `feat(site): 히어로 시뮬레이터(A안·B안·헤지 없음, 자동조종, 분포, 숫자의 조건)`

### Task 7: 문서·배포

**Files:** Modify `README.md`, `THIRD_PARTY_NOTICES.md`

- [ ] **Step 1:** README — "한눈에 보기" 무엇을 하나에 시뮬레이터 한 줄, 새 절 "시뮬레이터"(구조·축·시나리오 표, 공개 입력으로 바꾼 3가지와 이유, 판 고정 원칙, 새 판 만드는 법 `python -m pipeline.steo --out model/inputs/` → `python -m pipeline.build_sim --version v1.x --out site/public/data/sim/v1`, 로컬 재현 테스트 `TEAM_V4_DIR=… python -m pytest tests/local`), 진행 상황에서 계획 2 완료. THIRD_PARTY_NOTICES 데이터 표에 "EIA Short-Term Energy Outlook(2026년 11월호) 항공유 전망 — 퍼블릭 도메인 — `model/inputs/steo_2026-11.json`에 18개월 값 저장, 시뮬레이터 선도경로" 행.
- [ ] **Step 2:** 확인 — `python -m pytest -q`, `npm --prefix site test -- --run`, `python -m pipeline.rights_check --repo`, `python -m pipeline.sim_check site/public/data/sim/v1` 모두 통과
- [ ] **Step 3: Commit & push** — `docs: 시뮬레이터 설명과 출처` → push 실행 성공(`gh run watch --exit-status`), 배포된 사이트에서 기본 A안 숫자가 보이는지 CDP로 확인(360·1280)
