"""2026 분기 재현. 공식 검증은 지어낸 자료로, 9M 합계는 저장소의 DART 스냅숏으로."""
import json
from pathlib import Path

import pytest

from pipeline.replay import a_receipts, main, monthly_revenue, quarters_from_dart, replay_from

ROOT = Path(__file__).resolve().parents[1]
W = (0.20, 0.35, 0.20, 0.12, 0.13)
GAP = {"alpha": 1.20, "safe_krw": 260_000, "width_krw": 80_000, "q_peak": 150_000, "q_base": 90_000, "peak_months": [4, 5, 6]}


def test_quarters_sum_to_9m_disclosure():
    dart = json.loads((ROOT / "model" / "data" / "dart_fuel_2026.json").read_text(encoding="utf-8"))
    q = quarters_from_dart(dart)
    assert list(q) == ["1Q26", "2Q26", "3Q26"]
    assert sum(q.values()) == 349_282 == dart["9M"]


def test_cohort_uses_issue_month_amounts():
    months = ["2025-09", "2025-10", "2025-11", "2025-12", "2026-01"]
    notices = {m: {"zone_usd": [i + 1] * 6, "dom_krw_net": 1000 * (i + 1)} for i, m in enumerate(months)}  # 발권월마다 금액 1..5
    pax = {"2026-01": {"zones": [1000, 0, 0, 0, 0, 0], "unclassified": 0, "domestic": 10}}
    rev = monthly_revenue(pax, notices, {"2026-01": 1000.0}, W)
    # 탑승월 2026-01 = Σ w_k × (2026-01−k 발권 금액): 국제 1000명 × $ × 1000원, 국내 10명 × 원
    want = sum(w * (1000 * (5 - k) * 1000.0 + 10 * 1000 * (5 - k)) for k, w in enumerate(W))
    assert rev["2026-01"] == pytest.approx(want)


def test_unclassified_routes_are_excluded_and_counted():
    months = ["2025-09", "2025-10", "2025-11", "2025-12", "2026-01"]
    notices = {m: {"zone_usd": [10] * 6, "dom_krw_net": 0} for m in months}
    base = {"zones": [100, 0, 0, 0, 0, 0], "unclassified": 0, "domestic": 0}
    extra = dict(base, unclassified=4_321)
    fx = {"2026-01": 1000.0}
    assert monthly_revenue({"2026-01": base}, notices, fx, W) == monthly_revenue({"2026-01": extra}, notices, fx, W)
    out = replay_from(dart={"1Q": 1, "H1": 2, "9M": 3, "filings": {}, "url": ""}, pax={"2026-01": extra}, notices=notices,
                      inputs={"usgc": {"2025-12": {"mean": 100.0}}, "fx": {"2025-12": {"mean": 1000.0}, "2026-01": {"mean": 1000.0}}},
                      weights=W, gap=GAP)
    assert any("4,321" in a for a in out["assumptions"])


def test_a_receipt_non_decreasing_in_premium_and_strikes_capped():
    usgc = {"2025-12": 100.0, **{f"2026-{m:02d}": 100.0 + 30 * m for m in range(1, 9)}}
    fx = {m: 1400.0 for m in usgc}
    rec, strikes = a_receipts(usgc, fx, GAP)
    assert strikes["K1"] <= 260_000 and strikes["K2"] - strikes["K1"] <= 80_000 and strikes["K2"] <= 260_000
    for q in ("1Q26", "2Q26", "3Q26"):
        assert rec["0"][q] <= rec["20"][q] <= rec["40"][q]


def test_check_detects_stale_output(tmp_path):
    out = tmp_path / "replay_2026.json"
    assert main(["--out", str(out)]) == 0
    assert main(["--check", "--out", str(out)]) == 0
    obj = json.loads(out.read_text(encoding="utf-8"))
    obj["quarters"][0]["gap_hi"] += 1
    out.write_text(json.dumps(obj), encoding="utf-8")
    assert main(["--check", "--out", str(out)]) == 1


# --- 최종 리뷰 Critical 1: 할증료는 항공권 출발지 기준 — 한국에서 산 왕복표의 귀국편도 한국 금액. 수입·갭을 범위로 ---
MONTHS_Q1 = ["2025-09", "2025-10", "2025-11", "2025-12", "2026-01", "2026-02", "2026-03"]


def test_upper_bound_counts_korea_arrivals():
    notices = {m: {"zone_usd": [10] * 6, "dom_krw_net": 0} for m in MONTHS_Q1}
    pax = {"2026-01": {"zones": [100, 0, 0, 0, 0, 0], "zones_arr": [50, 0, 0, 0, 0, 0], "unclassified": 0, "domestic": 0}}
    fx = {"2026-01": 1000.0}
    lo = monthly_revenue(pax, notices, fx, W)
    hi = monthly_revenue(pax, notices, fx, W, legs="both")
    assert lo["2026-01"] == pytest.approx(100 * 10 * 1000.0)            # 가중 합 = 1
    assert hi["2026-01"] == pytest.approx(150 * 10 * 1000.0)


def test_replay_reports_revenue_and_gap_ranges():
    notices = {m: {"zone_usd": [10] * 6, "dom_krw_net": 1000} for m in MONTHS_Q1}
    pax = {m: {"zones": [1000, 0, 0, 0, 0, 0], "zones_arr": [800, 0, 0, 0, 0, 0], "unclassified": 0, "domestic": 100} for m in MONTHS_Q1[4:]}
    fx = {m: {"mean": 1400.0, "obs": 20} for m in ["2025-12"] + MONTHS_Q1[4:]}
    out = replay_from(dart={"1Q": 50_000, "H1": 90_000, "9M": 120_000, "filings": {}, "url": ""}, pax=pax, notices=notices,
                      inputs={"usgc": {"2025-12": {"mean": 80.0}}, "fx": fx}, weights=W, gap=GAP)
    q1 = out["quarters"][0]
    assert q1["surcharge_lo"] < q1["surcharge_hi"]
    assert q1["gap_lo"] == pytest.approx(q1["fuel_krw"] - q1["surcharge_hi"], abs=0.11)
    assert q1["gap_hi"] == pytest.approx(q1["fuel_krw"] - q1["surcharge_lo"], abs=0.11)
    text = " ".join(out["assumptions"])
    assert "항공권" in text and "귀국" in text and "현지 통화" not in text
