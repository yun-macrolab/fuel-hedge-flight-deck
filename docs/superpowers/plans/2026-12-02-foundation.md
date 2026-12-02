# Fuel Hedge Flight Deck — 계획 1: 기반(저장소·시세 데이터·화면 뼈대·배포)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 공개 저장소를 만들고, EIA·연준 H.10 시세를 주 1회 자동 수집해 다크 비행기 컨셉 화면(상태 바·시세 차트·IATA 링크 카드·출처/면책)에 싣고 GitHub Pages로 배포한다. 시뮬레이터 자리는 이 계획에서 비워 두고(계획 2), 설명 섹션은 계획 3.

**Architecture:** Python 표준 라이브러리만 쓰는 `pipeline/` 패키지가 데이터를 받아 `site/public/data/*.json`에 쓴다. Vite + React + TS 프런트가 그 JSON을 읽는다. GitHub Actions 한 워크플로가 (예약·수동 실행이면) 수집·커밋한 뒤 빌드·배포한다.

**Tech Stack:** Python 3.13(pytest), Node 26 / npm 11, Vite + React + TypeScript + Tailwind(v4, `@tailwindcss/vite`), Magic UI(shadcn CLI, motion), TradingView Lightweight Charts v5, Vitest + Testing Library, GitHub Actions + Pages.

**Spec:** `docs/superpowers/specs/2026-12-02-fuel-hedge-flight-deck-design.md`

## Global Constraints
- 저장소: `yun-macrolab/fuel-hedge-flight-deck`, 공개. 로컬 `C:\Users\yunii\Desktop\4학년\하이페\fuel-hedge-flight-deck`. 저장소 이름·제목에 회사명 없음.
- 줄바꿈 LF 고정: `.gitattributes`에 `* text=auto eol=lf`, 로컬 `git config core.autocrlf false`(사용자 PC의 다른 저장소에서 CRLF 때문에 테스트가 깨진 전례).
- 데이터: EIA(`EER_EPJK_PF4_RGC_DPG` $/gal, `RBRTE`·`RWTC` $/bbl, API v2 `https://api.eia.gov/v2/petroleum/pri/spt/data/`, 키는 환경변수 `EIA_API_KEY`), 연준 H.10 원/달러(`RXI_N.B.KO`, CSV `https://www.federalreserve.gov/datadownload/Output.aspx?rel=H10&series=60f32914ab61dfab590e0e470153e3ae&lastobs={n}&from=&to=&filetype=csv&label=include&layout=seriescolumn`, 값 없는 날은 `ND`). FRED·MOPS·CME·ICE·IndexMundi 데이터 금지.
- IATA: 환경변수/저장소 변수 `IATA_ENABLED`가 정확히 `true`일 때만 접속·저장. 아니면 IATA에 접속하지 않고 `iata.json`이 없어야 한다. 테스트 자료는 지어낸 숫자만.
- 출처 표기: "Source: U.S. Energy Information Administration (조회일)", "Source: Federal Reserve Board, H.10 (조회일)".
- 라이브러리 고지: Lightweight Charts `layout.attributionLogo: true` + NOTICE 문구, Magic UI MIT 고지 → `THIRD_PARTY_NOTICES.md`.
- 화면: 한국어, 다크 단일 테마, 배경 `#0B0F19`, 포인트 민트·앰버, 상승 에메랄드·하락 코랄, `prefers-reduced-motion`이면 애니메이션 끔, 360px 폭에서 가로 스크롤 없음, 첫 화면 JS gzip 250KB 이하.
- 면책 문구(그대로): "교육용 예시 · 투자 권유 아님 · 제주항공과 무관". 제주항공 로고·브랜드 오렌지 금지.
- 단위 상수: 1 bbl = 42 gal, 1 gal = 3.785411784 L. 원화 환산은 원/리터.
- 커밋 메시지 끝: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus
1. 한 시리즈만 늦거나 빠진 날(예: Brent 최신일이 없음) — 각 값은 자기 날짜로 표시, 항공유−Brent는 둘 다 있는 마지막 공통일로, 공통일이 없으면 `null`이고 화면은 "—". → Task 4 테스트 `test_crack_null_when_no_common_date`, Task 9 테스트.
2. H.10 끝부분 `ND`·휴일 — 원/달러는 항공유 날짜 이전의 마지막 유효값으로, 그 날짜를 따로 표기. → Task 4 `test_krw_forward_fill_uses_last_on_or_before_jet_date`.
3. `market.json`이 없거나 깨짐(첫 배포 전, 손상) — 화면은 멈추지 않고 "시세 데이터를 불러오지 못했습니다"를 보인다. → Task 8 `parseMarket` 테스트, Task 9 App 테스트.
4. 수집이 멈춰 데이터가 오래됨 — 관측일이 7일 넘게 지나면 값 옆에 "오래됨" 표시. → Task 8 `isStale` 테스트.
5. IATA를 켰다가 끈 경우 — 다음 실행이 `iata.json`을 지우고, 남아 있으면 권리 검사가 실패한다. → Task 6·7 테스트.

---

### Task 1: 저장소 만들기와 공개

**Files:**
- Create: `.gitattributes`, `.gitignore`, `LICENSE`(MIT, "Copyright (c) 2026 yun-macrolab"), `README.md`(한 단락 소개 + 면책 + "준비 중" 절), `THIRD_PARTY_NOTICES.md`(빈 틀: 절 제목만), `requirements-dev.txt`(`pytest`)
- Keep: `docs/superpowers/specs/2026-12-02-fuel-hedge-flight-deck-design.md`, `docs/superpowers/plans/2026-12-02-foundation.md`

**Interfaces:** Produces: `main` 브랜치가 있는 공개 GitHub 저장소.

- [ ] **Step 1:** `git init -b main`, `git config core.autocrlf false`, 위 파일 작성. `.gitignore`: `node_modules/`, `site/dist/`, `__pycache__/`, `.pytest_cache/`, `.venv/`, `.env`.
- [ ] **Step 2:** 확인 — `git ls-files --eol`(커밋 후)에서 `i/lf`만 나와야 한다.
- [ ] **Step 3: Commit** — `git add -A && git commit -m "docs: 설계·계획 문서와 저장소 기본 파일"`
- [ ] **Step 4:** `gh repo create yun-macrolab/fuel-hedge-flight-deck --public --source . --push --description "항공유 헤지 시뮬레이터 — 비행기 조종석 컨셉 대시보드(교육용)"`
- [ ] **Step 5:** 확인 — `gh repo view yun-macrolab/fuel-hedge-flight-deck --json visibility` → `"PUBLIC"`.

### Task 2: EIA 수집기

**Files:**
- Create: `pipeline/__init__.py`, `pipeline/eia.py`
- Test: `tests/test_eia.py`

**Interfaces:**
- Produces:
  - `SERIES: dict[str, str] = {"jet": "EER_EPJK_PF4_RGC_DPG", "brent": "RBRTE", "wti": "RWTC"}`
  - `build_eia_url(series_ids: list[str], api_key: str, start: str, offset: int = 0, length: int = 5000) -> str`
  - `parse_eia(payload: dict) -> dict[str, list[tuple[str, float]]]` — 시리즈 ID별, 날짜 오름차순, 숫자가 아닌 값(`None`, `"NA"`, `""`)은 건너뜀, 요청한 시리즈가 응답에 없으면 빈 리스트.
  - `fetch_eia(api_key: str, start: str, opener=urllib.request.urlopen, series_ids: list[str] | None = None, length: int = 5000) -> dict[str, list[tuple[str, float]]]` — `series_ids` 기본은 `SERIES`의 값 전부. `response.total`이 받은 행 수보다 크면 `offset`을 늘려 다시 요청해 합친다.

- [ ] **Step 1: Write the failing tests**

```python
PAYLOAD = {"response": {"total": 5, "data": [
    {"period": "2026-11-24", "series": "EER_EPJK_PF4_RGC_DPG", "value": "3.397"},
    {"period": "2026-11-23", "series": "EER_EPJK_PF4_RGC_DPG", "value": "3.39"},
    {"period": "2026-11-24", "series": "RBRTE", "value": "91.8"},
    {"period": "2026-11-23", "series": "RBRTE", "value": "91.2"},
    {"period": "2026-11-24", "series": "RWTC", "value": None}]}}

def test_build_eia_url_contains_series_key_and_start():
    u = build_eia_url(["EER_EPJK_PF4_RGC_DPG", "RBRTE"], "K", "2024-01-01")
    assert u.startswith("https://api.eia.gov/v2/petroleum/pri/spt/data/?")
    assert "api_key=K" in u and "start=2024-01-01" in u and "frequency=daily" in u
    assert "EER_EPJK_PF4_RGC_DPG" in u and "RBRTE" in u

def test_parse_eia_groups_sorts_and_skips_non_numeric():
    assert parse_eia(PAYLOAD) == {
        "EER_EPJK_PF4_RGC_DPG": [("2026-11-23", 3.39), ("2026-11-24", 3.397)],
        "RBRTE": [("2026-11-23", 91.2), ("2026-11-24", 91.8)],
        "RWTC": []}

def test_fetch_eia_follows_offset_until_total(monkeypatch):
    # 가짜 opener: total=3, 한 번에 2행씩(length=2로 호출) → 두 번 호출되고 3행이 합쳐진다
    pages = [{"response": {"total": 3, "data": [
                {"period": "2026-11-21", "series": "RBRTE", "value": "90.1"},
                {"period": "2026-11-23", "series": "RBRTE", "value": "91.2"}]}},
             {"response": {"total": 3, "data": [
                {"period": "2026-11-24", "series": "RBRTE", "value": "91.8"}]}}]
    calls = []
    def opener(url, timeout=60):
        calls.append(url)
        return io.BytesIO(json.dumps(pages[len(calls) - 1]).encode())
    rows = fetch_eia("K", "2026-11-01", opener=opener, series_ids=["RBRTE"], length=2)
    assert len(calls) == 2 and "offset=2" in calls[1]
    assert rows["RBRTE"] == [("2026-11-21", 90.1), ("2026-11-23", 91.2), ("2026-11-24", 91.8)]
```

- [ ] **Step 2:** `python -m pytest tests/test_eia.py -v` → FAIL(모듈 없음)
- [ ] **Step 3:** `pipeline/eia.py` 구현(`urllib.parse.urlencode`로 `data[0]=value`, `facets[series][]` 반복, `sort[0][column]=period`, `sort[0][direction]=asc`, `length`, `offset`). 파싱은 시리즈 ID를 요청 목록 기준으로 초기화.
- [ ] **Step 4:** `python -m pytest tests/test_eia.py -v` → PASS
- [ ] **Step 5: Commit** — `feat(pipeline): EIA 현물가 수집기`

### Task 3: 연준 H.10 원/달러 파서

**Files:**
- Create: `pipeline/h10.py`
- Test: `tests/test_h10.py`, `tests/fixtures/h10_sample.csv`(관측 구조 그대로 6줄 머리 + 데이터 4줄. 값: `2026-11-20,…,1342.4100`, `2026-11-23,…,1343.1200`, `2026-11-24,…,ND`, `2026-11-25,…,ND`; `RXI_N.B.KO`는 18번째 열이 아니어도 되게 다른 통화 열 2개를 앞에 둔다)

**Interfaces:**
- Produces:
  - `H10_CODE = "RXI_N.B.KO"`
  - `h10_url(lastobs: int) -> str`
  - `parse_h10_krw(csv_text: str) -> list[tuple[str, float]]` — "Time Period" 줄에서 `RXI_N.B.KO` 열 위치를 찾고, `ND`·빈값은 건너뜀, BOM 허용. 열이 없으면 `ValueError("RXI_N.B.KO not found")`.
  - `fetch_h10_krw(lastobs: int = 900, opener=urllib.request.urlopen) -> list[tuple[str, float]]`

- [ ] **Step 1: Write the failing tests**

```python
def test_parse_h10_krw_reads_column_and_skips_nd():
    rows = parse_h10_krw(open(FIXTURE, encoding="utf-8").read())
    assert rows == [("2026-11-20", 1342.41), ("2026-11-23", 1343.12)]

def test_parse_h10_krw_raises_when_column_missing():
    with pytest.raises(ValueError, match="RXI_N.B.KO"):
        parse_h10_krw('"Time Period","RXI_N.B.JA"\n2026-11-20,150.1\n')
```

- [ ] **Step 2:** `python -m pytest tests/test_h10.py -v` → FAIL
- [ ] **Step 3:** 구현(`csv.reader`, 머리 6줄 중 첫 칸이 "Time Period"인 줄을 찾는다)
- [ ] **Step 4:** PASS 확인
- [ ] **Step 5: Commit** — `feat(pipeline): 연준 H.10 원/달러 파서`

### Task 4: 시세 묶음(market.json) 만들기

**Files:**
- Create: `pipeline/market.py`
- Test: `tests/test_market.py`

**Interfaces:**
- Consumes: `parse_eia` 결과 형태, `parse_h10_krw` 결과 형태.
- Produces: `build_market(eia: dict[str, list[tuple[str, float]]], krw: list[tuple[str, float]], generated_at: str, chart_start: str = "2024-01-01") -> dict`. 반환 형태(그대로):

```json
{"schema": 1, "generated_at": "…",
 "latest": {
   "jet":   {"date": "YYYY-MM-DD", "usd_gal": 0, "cents_gal": 0, "usd_bbl": 0},
   "brent": {"date": "…", "usd_bbl": 0},
   "wti":   {"date": "…", "usd_bbl": 0},
   "crack": {"date": "…", "usd_bbl": 0},
   "usdkrw": {"date": "…", "krw": 0},
   "jet_krw_liter": {"date": "…", "fx_date": "…", "krw_per_liter": 0}},
 "series": {"jet_usd_bbl": [["YYYY-MM-DD", 0]], "brent_usd_bbl": [["YYYY-MM-DD", 0]]},
 "sources": [{"name": "U.S. Energy Information Administration", "ids": ["EER_EPJK_PF4_RGC_DPG","RBRTE","RWTC"], "retrieved": "YYYY-MM-DD"},
             {"name": "Federal Reserve Board, H.10", "ids": ["RXI_N.B.KO"], "retrieved": "YYYY-MM-DD"}]}
```

  시리즈가 비면 해당 `latest` 항목은 `null`. 숫자는 소수 셋째 자리, `krw_per_liter`는 첫째 자리 반올림. `series`는 `chart_start` 이후만.

- [ ] **Step 1: Write the failing tests**

```python
EIA = {"EER_EPJK_PF4_RGC_DPG": [("2026-11-23", 3.39), ("2026-11-24", 3.397)],
       "RBRTE": [("2026-11-23", 91.2), ("2026-11-24", 91.8)], "RWTC": [("2026-11-24", 82.24)]}
KRW = [("2026-11-20", 1342.41), ("2026-11-23", 1343.12)]

def test_latest_values_and_units():
    m = build_market(EIA, KRW, "2026-12-02T00:00:00Z")
    assert m["latest"]["jet"] == {"date": "2026-11-24", "usd_gal": 3.397, "cents_gal": 339.7, "usd_bbl": 142.674}
    assert m["latest"]["crack"] == {"date": "2026-11-24", "usd_bbl": 50.874}

def test_krw_forward_fill_uses_last_on_or_before_jet_date():
    m = build_market(EIA, KRW, "2026-12-02T00:00:00Z")
    assert m["latest"]["jet_krw_liter"] == {"date": "2026-11-24", "fx_date": "2026-11-23", "krw_per_liter": 1205.3}

def test_crack_null_when_no_common_date():
    eia = dict(EIA, RBRTE=[("2026-11-20", 90.0)])
    eia["EER_EPJK_PF4_RGC_DPG"] = [("2026-11-24", 3.397)]
    assert build_market(eia, KRW, "x")["latest"]["crack"] is None

def test_empty_series_gives_null_latest():
    assert build_market(dict(EIA, RWTC=[]), KRW, "x")["latest"]["wti"] is None
```

- [ ] **Step 2:** FAIL 확인 → **Step 3:** 구현 → **Step 4:** PASS 확인
- [ ] **Step 5: Commit** — `feat(pipeline): 시세 묶음과 원화 환산`

### Task 5: IATA 모듈(기본 꺼짐)

**Files:**
- Create: `pipeline/iata.py`
- Test: `tests/test_iata.py`(지어낸 HTML만)

**Interfaces:**
- Produces:
  - `IATA_URL = "https://www.iata.org/en/publications/economics/fuel-monitor/"`
  - `iata_enabled(environ: Mapping[str, str]) -> bool` — `environ.get("IATA_ENABLED", "") == "true"`일 때만 True.
  - `parse_iata_summary(html: str) -> dict` → `{"global_usd_bbl": float, "wow_pct": float}`. 페이지의 문장 "The global average jet fuel price last week (fell|rose) X% compared to the week before to $Y/bbl"을 읽는다(태그·공백·`&nbsp;` 정리 후, `fell`이면 음수). 문장이 없으면 `ValueError`.
  - `fetch_iata(opener=urllib.request.urlopen) -> str`

- [ ] **Step 1: Write the failing tests**

```python
FAKE = "<p>The global average jet fuel price</p><p>last week fell 3.3% compared to the week before to $111.11/bbl.</p>"

def test_disabled_unless_exactly_true():
    assert not iata_enabled({}) and not iata_enabled({"IATA_ENABLED": "1"}) and iata_enabled({"IATA_ENABLED": "true"})

def test_parse_fell_is_negative():
    assert parse_iata_summary(FAKE) == {"global_usd_bbl": 111.11, "wow_pct": -3.3}

def test_parse_rose_is_positive():
    assert parse_iata_summary(FAKE.replace("fell 3.3%", "rose 2.0%"))["wow_pct"] == 2.0

def test_parse_raises_without_sentence():
    with pytest.raises(ValueError):
        parse_iata_summary("<p>no data</p>")
```

- [ ] **Step 2~4:** FAIL → 구현 → PASS
- [ ] **Step 5: Commit** — `feat(pipeline): IATA 요약 파서(기본 꺼짐)`

### Task 6: 갱신 실행기와 상태 기록

**Files:**
- Create: `pipeline/update.py`(CLI: `python -m pipeline.update --out site/public/data`)
- Test: `tests/test_update.py`

**Interfaces:**
- Consumes: `fetch_eia`, `fetch_h10_krw`, `build_market`, `iata_enabled`, `fetch_iata`, `parse_iata_summary`.
- Produces: `run_update(out_dir: Path, environ: Mapping[str, str], now: datetime, fetchers: dict[str, Callable] | None = None) -> int`. `fetchers` 키는 `"eia"`(`(api_key, start) -> dict`), `"h10"`(`() -> list`), `"iata"`(`() -> str` HTML); 기본값은 실제 `fetch_eia`·`fetch_h10_krw`·`fetch_iata`. EIA 수집 시작일은 `"2024-01-01"`.
  - EIA 키가 없으면 EIA를 부르지 않고 상태 `"missing_key"`.
  - EIA·H.10이 모두 성공해야 `market.json`을 새로 쓴다. 하나라도 실패하면 기존 `market.json`을 그대로 둔다.
  - IATA: 꺼져 있으면 IATA 수집기를 부르지 않고, `iata.json`이 있으면 지운다. 켜져 있으면 `iata.json` = `{"schema":1,"retrieved":"YYYY-MM-DD","global_usd_bbl":…, "wow_pct":…, "source":"© S&P Global (Platts), via IATA Jet Fuel Price Monitor"}`, 실패하면 직전 파일 유지.
  - 항상 `status.json` = `{"schema":1,"checked_at": iso, "feeds":{"eia": "ok|failed|missing_key", "h10": "ok|failed", "iata": "off|ok|failed"}}`.
  - 반환값: 켜진 피드 중 실패가 있으면 1, 아니면 0. JSON은 UTF-8, `ensure_ascii=False`, 줄바꿈 LF.

- [ ] **Step 1: Write the failing tests** — 가짜 수집기로:
  - `test_all_ok_writes_market_and_status`: 반환 0, `market.json`의 `latest.jet.date == "2026-11-24"`, `status.feeds == {"eia":"ok","h10":"ok","iata":"off"}`.
  - `test_eia_failure_keeps_previous_market`: 미리 둔 `market.json` 내용이 바뀌지 않고, 반환 1, `feeds.eia == "failed"`.
  - `test_missing_key_does_not_call_eia`: 키 없음 → EIA 가짜가 호출되지 않음, `feeds.eia == "missing_key"`, 반환 1.
  - `test_iata_off_never_calls_and_removes_file`: 미리 둔 `iata.json`이 지워지고, IATA 가짜가 호출되지 않음.
  - `test_iata_on_writes_summary`: `IATA_ENABLED=true` → `iata.json.global_usd_bbl == 111.11`.
- [ ] **Step 2~4:** FAIL → 구현 → PASS
- [ ] **Step 5:** 실제 한 번 — `EIA_API_KEY=DEMO_KEY python -m pipeline.update --out site/public/data` → `site/public/data/market.json`, `status.json` 생성, `iata.json` 없음.
- [ ] **Step 6: Commit** — `feat(pipeline): 갱신 실행기·상태 기록·첫 시세 자료`(data 파일 포함)

### Task 7: 권리 검사

**Files:**
- Create: `pipeline/rights_check.py`(CLI: `python -m pipeline.rights_check site/public/data`)
- Test: `tests/test_rights_check.py`

**Interfaces:** Produces: `check_rights(data_dir: Path, environ: Mapping[str, str]) -> list[str]`(위반 목록, 비면 통과). 규칙:
1. 파일 이름에 `mops`·`platts`·`cme`·`ice_`·`fred`가 들어가면 위반(대소문자 무시).
2. JSON 어디든 키 이름에 `mops`가 들어가면 위반.
3. `iata_enabled(environ)`가 False인데 `iata.json`이 있으면 위반.
CLI는 위반이 있으면 목록을 출력하고 종료코드 1.

- [ ] **Step 1: Write the failing tests** — `test_clean_dir_passes`, `test_mops_filename_fails`, `test_mops_key_inside_json_fails`(`{"a":{"MOPS_avg":1}}`), `test_iata_file_while_disabled_fails`, `test_iata_file_while_enabled_passes`.
- [ ] **Step 2~4:** FAIL → 구현 → PASS. 그리고 `python -m pipeline.rights_check site/public/data` → 종료코드 0.
- [ ] **Step 5: Commit** — `feat(pipeline): 데이터 권리 검사`

### Task 8: 프런트 뼈대와 데이터 함수

**Files:**
- Create: `site/`(Vite React TS 템플릿: `npm create vite@latest site -- --template react-ts`), Tailwind v4(`@tailwindcss/vite`), shadcn 초기화 후 Magic UI `number-ticker`·`grid-pattern` 추가(`npx shadcn@latest add @magicui/number-ticker @magicui/grid-pattern`), `site/src/lib/format.ts`, `site/src/lib/market.ts`, `site/vite.config.ts`(`base: "/fuel-hedge-flight-deck/"`)
- Test: `site/src/lib/format.test.ts`, `site/src/lib/market.test.ts`(Vitest)

**Interfaces:**
- Produces:
  - `format.ts`: `fmtNumber(n: number, digits: number): string`(천 단위 쉼표), `fmtSigned(n: number, digits: number): string`(+/− 붙임), `isStale(dateIso: string, today: Date, days = 7): boolean`.
  - `market.ts`: 타입 `Market`(Task 4 JSON과 같은 모양), `parseMarket(raw: unknown): Market | null`(필수: `schema === 1`, `latest` 객체, `series.jet_usd_bbl` 배열; 아니면 null), `loadMarket(base: string = import.meta.env.BASE_URL): Promise<Market | null>`(`${base}data/market.json`, 실패·파싱 실패 시 null).

- [ ] **Step 1: Write the failing tests**

```ts
test("fmtNumber adds thousands separators", () => expect(fmtNumber(1205.3, 1)).toBe("1,205.3"));
test("fmtSigned shows sign", () => { expect(fmtSigned(1.2, 1)).toBe("+1.2"); expect(fmtSigned(-0.5, 1)).toBe("−0.5"); });
test("isStale after 7 days only", () => {
  const today = new Date("2026-12-02T00:00:00+09:00");
  expect(isStale("2026-11-25", today)).toBe(false);
  expect(isStale("2026-11-24", today)).toBe(true);
});
test("parseMarket rejects malformed", () => { expect(parseMarket(null)).toBeNull(); expect(parseMarket({ schema: 2 })).toBeNull(); });
test("parseMarket accepts the pipeline shape", () => expect(parseMarket(SAMPLE)?.latest.jet?.cents_gal).toBe(339.7));
```

- [ ] **Step 2:** `npm --prefix site test -- --run` → FAIL
- [ ] **Step 3:** 구현. Tailwind 테마 토큰: `--bg: #0B0F19`, `--mint`, `--amber`, `--up`(에메랄드), `--down`(코랄)을 `site/src/index.css`에 정의. Magic UI 파일 머리에 MIT 고지 유지.
- [ ] **Step 4:** `npm --prefix site test -- --run` → PASS, `npm --prefix site run build` → 성공
- [ ] **Step 5:** `THIRD_PARTY_NOTICES.md`에 Magic UI MIT 전문 추가
- [ ] **Step 6: Commit** — `feat(site): 프런트 뼈대·서식·시세 로더`

### Task 9: 화면 — 상태 바, 시뮬레이터 자리, 시세 차트, IATA 카드, 출처·면책

**Files:**
- Create: `site/src/components/StatusBar.tsx`, `site/src/components/SimulatorSlot.tsx`, `site/src/components/PriceChart.tsx`, `site/src/components/IataCard.tsx`, `site/src/components/Footer.tsx`; Modify: `site/src/App.tsx`, `site/src/index.css`
- Test: `site/src/components/StatusBar.test.tsx`, `site/src/App.test.tsx`(Testing Library, jsdom)

**Interfaces:**
- Consumes: `loadMarket`, `parseMarket`, `Market`, `fmtNumber`, `fmtSigned`, `isStale`, Magic UI `NumberTicker`, `GridPattern`.
- Produces: `StatusBar({ market, today }: { market: Market | null; today: Date })`, `PriceChart({ market }: { market: Market })`(Lightweight Charts v5 `createChart` + `AreaSeries`, `layout.attributionLogo: true`, 배경 투명, 항공유 영역 + Brent 선), `IataCard()`(링크 카드: "지역별 항공유 주간 가격 — IATA Jet Fuel Price Monitor" → `https://www.iata.org/en/publications/economics/fuel-monitor/`, 새 탭), `SimulatorSlot()`(제목 "할증료가 막지 못하는 구간, 얼마를 내고 어디까지 막을까?" + "시뮬레이터 준비 중" 한 줄), `Footer()`(EIA·H.10 출처와 조회일, Lightweight Charts 고지 문구 "TradingView Lightweight Charts™ Copyright (c) 2025 TradingView, Inc." + tradingview.com 링크, 면책 문구 그대로, "HYFE 파생팀 FICC 피치북(2026.12, 3인)에서 출발 · 본인 역할: 모델·시나리오·가격·취합").
- 상태 바 항목 순서: 항공유(¢/gal, $/bbl) · Brent · 항공유−Brent · 원/달러 · 항공유 원화(원/L). 각 값 아래 작은 관측일, `isStale`이면 "오래됨" 배지, 값이 `null`이면 "—".

- [ ] **Step 1: Write the failing tests**
  - `StatusBar.test.tsx`: `market.latest.crack = null` → "항공유−Brent" 칸에 "—"; jet 날짜 "2026-11-24", today 2026-12-02 → "오래됨" 배지 보임; `market=null` → "시세 데이터를 불러오지 못했습니다".
  - `App.test.tsx`: `fetch`가 404면 앱이 멈추지 않고 위 문구와 `SimulatorSlot` 제목이 함께 보인다.
- [ ] **Step 2:** FAIL 확인
- [ ] **Step 3:** 구현. 레이아웃: 상태 바(상단 고정) → SimulatorSlot(히어로, GridPattern 배경) → PriceChart → IataCard → Footer. `prefers-reduced-motion`이면 NumberTicker 대신 정적 숫자. 360px에서 상태 바는 가로 스크롤 대신 두 줄로 접힌다.
- [ ] **Step 4:** `npm --prefix site test -- --run` → PASS, `npm --prefix site run build` → 성공, 빌드 출력의 첫 화면 JS gzip 합계 ≤ 250KB(초과하면 PriceChart를 `React.lazy`로 분리)
- [ ] **Step 5:** `npm --prefix site run dev`로 열어 360px·데스크톱에서 눈으로 확인(가로 스크롤 없음, 차트 아래 TradingView 로고)
- [ ] **Step 6: Commit** — `feat(site): 상태 바·시세 차트·IATA 카드·출처와 면책`

### Task 10: 자동 갱신·배포 워크플로

**Files:**
- Create: `.github/workflows/pages.yml`

**Interfaces:** Consumes: `python -m pipeline.update`, `python -m pipeline.rights_check`, `npm --prefix site ci/test/run build`.

워크플로 구성(그대로):
- `on`: `push`(main), `schedule`(`cron: "0 23 * * 3"` = 목 08:00 KST, EIA 수요일 공표 뒤), `workflow_dispatch`.
- `permissions`: `contents: write`, `pages: write`, `id-token: write`. `concurrency: pages`(진행 중 취소 안 함).
- job `update`(`if: github.event_name != 'push'`): checkout → setup-python 3.13 → `pip install -r requirements-dev.txt` → `python -m pytest -q` → `python -m pipeline.update --out site/public/data`(env `EIA_API_KEY: ${{ secrets.EIA_API_KEY }}`, `IATA_ENABLED: ${{ vars.IATA_ENABLED }}`, `continue-on-error: true`, id `upd`) → `python -m pipeline.rights_check site/public/data` → 바뀐 게 있으면 `git add site/public/data` 커밋(`data: 시세 갱신 YYYY-MM-DD`)·push(`if: always()`) → `upd` 실패면 마지막에 실패로 종료.
- job `build`(`needs: update`, `if: always() && (needs.update.result == 'success' || needs.update.result == 'skipped' || needs.update.result == 'failure')`): checkout `ref: main`(방금 커밋 포함) → setup-node 26 → `npm --prefix site ci` → `npm --prefix site test -- --run` → `npm --prefix site run build` → `python -m pipeline.rights_check site/public/data` → `actions/upload-pages-artifact`(path `site/dist`).
- job `deploy`(`needs: build`): `actions/deploy-pages`.
- 주의: GITHUB_TOKEN으로 한 push는 다른 워크플로를 깨우지 않으므로 갱신·빌드·배포를 한 워크플로에 둔다.

- [ ] **Step 1:** 워크플로 작성 → Pages 소스를 Actions로: `gh api -X POST repos/yun-macrolab/fuel-hedge-flight-deck/pages -f build_type=workflow`
- [ ] **Step 2: Commit & push** — `ci: 시세 갱신·빌드·Pages 배포`
- [ ] **Step 3:** 확인 — push로 시작된 실행이 성공(`gh run watch --exit-status`), `https://yun-macrolab.github.io/fuel-hedge-flight-deck/`이 열리고 상태 바 숫자가 보인다.
- [ ] **Step 4:** 사용자가 EIA 키 발급 후 `gh secret set EIA_API_KEY`(사용자가 직접 입력) → `gh workflow run pages.yml` → 실행 성공, `status.json.feeds.eia == "ok"`.

### Task 11: README 마무리

**Files:** Modify: `README.md`, `THIRD_PARTY_NOTICES.md`

- [ ] **Step 1:** README 맨 위 다섯 줄 "한눈에 보기"(무엇·어떻게 도나·데이터 권리·AI와 나눈 일·바로가기 링크), 데이터 출처 표, IATA 스위치 설명(동의 전 꺼짐, 켜는 법: 저장소 변수 `IATA_ENABLED=true`), 로컬 실행법(`python -m pipeline.update`, `npm --prefix site run dev`), 면책 문구, 팀 프로젝트 크레딧. `THIRD_PARTY_NOTICES.md`에 Lightweight Charts NOTICE·Apache-2.0 고지 추가.
- [ ] **Step 2:** 확인 — `python -m pipeline.rights_check site/public/data` 종료코드 0, `python -m pytest -q` 통과, `npm --prefix site test -- --run` 통과.
- [ ] **Step 3: Commit & push** — `docs: README와 제3자 고지`

---

## 다음 계획
- **계획 2 — 시뮬레이터:** 팀 v4 확정(12/3 전후) 뒤 작성. 모델 패키지 이식과 로컬 재현 테스트, 공개 입력 교체(STEO·EIA 변동성·아시아 프리미엄), 격자 계산(A/B/없음), 히어로 시뮬레이터(자동조종·결과·분포·숫자의 조건). `SimulatorSlot`을 교체한다.
- **계획 3 — 설명 섹션:** 고도계(할증료 단계), 항로(시차 빔), 2026 분기 재현, 이륙 전 체크리스트, 크레딧 보강.
