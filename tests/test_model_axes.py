"""계약 축(수량 배율·행사가 계수·풋 행사가·① 비율). 입력은 전부 지어낸 값."""
import json
import os
from pathlib import Path

import numpy as np
import pytest

from model.engine import Model, make_strategy

GOLDEN = Path(__file__).parent / "fixtures" / "model_golden.json"


def sig(m):
    return m.inp.vol_quote, m.inp.vol_mid - m.inp.margin


def test_premium_scales_with_quantity(fake_inputs):
    m = Model(fake_inputs())
    base = m.gap_premium(1.2, *sig(m), q_mult=1.0)[0]
    assert m.gap_premium(1.2, *sig(m), q_mult=1.5)[0] == pytest.approx(1.5 * base, rel=1e-12)
    assert m.max_receipt(1.2, 1.5) == pytest.approx(1.5 * m.max_receipt(1.2, 1.0), rel=1e-12)
    assert m.max_put_pay(1.5, (130_000, 110_000)) == pytest.approx(1.5 * m.max_put_pay(1.0, (130_000, 110_000)), rel=1e-12)


def test_receipt_mean_non_decreasing_in_quantity(fake_inputs):
    m = Model(fake_inputs())
    paths = m.simulate_paths(2000, 0.53, 1)
    recs = [r["receipt_mean"] for r in m.evaluate(paths, [make_strategy(m, "A", q_mult=q) for q in (0.5, 1.0, 1.5)])]
    assert recs[0] <= recs[1] <= recs[2]


def test_zero_width_months_pay_nothing(fake_inputs):
    m = Model(fake_inputs(fwd=200.0, hist=200.0))
    K1, K2, _ = m.fixed_strikes(1.30)
    assert np.all(K1[:11] == 260_000) and np.all(K2[:11] == 260_000)
    paths = m.simulate_paths(500, 0.53, 1)
    pavg = paths.mean(axis=2); fx = np.full(m.NM, m.FX0); one = np.ones(m.NM)
    rec, pay, *_ = m.gap_flows(paths, pavg, fx, one, one, 1.30, False)
    assert np.all(rec == 0) and np.all(pay == 0)
    assert m.max_receipt(1.30, 1.0) == 0


def test_alpha_star_zero_cost_inside_bounds(fake_inputs):
    m = Model(fake_inputs())
    a, ok = m.solve_alpha(*sig(m))
    assert ok and 1.0 < a < 1.6
    cs, ps = m.gap_premium(a, *sig(m))
    assert abs(cs - ps) < 1e-6


def test_alpha_star_at_bound_keeps_residual(fake_inputs):
    m = Model(fake_inputs())
    assert m.solve_alpha(*sig(m), put_k=(60_000, 50_000)) == (1.6, False)
    s = make_strategy(m, "B", put_k=(60_000, 50_000))
    assert s.premium_krw > 0 and s.zero_cost is False


def test_ids_match_format(fake_inputs):
    m = Model(fake_inputs())
    assert make_strategy(m, "A", 1.0, 1.20, r1=1.0).id == "A-q1.0-a1.20-r1.0"
    assert make_strategy(m, "B", 1.5, put_k=(130_000, 110_000), r1=0.5).id == "B-q1.5-p13-11-r0.5"
    assert make_strategy(m, "none").id == "none"


def test_mean_identity(fake_inputs):
    m = Model(fake_inputs())
    paths = m.simulate_paths(2000, 0.53, 1)
    strats = [make_strategy(m, "none"), make_strategy(m, "A", 1.5, 1.10, r1=0.5), make_strategy(m, "B", 0.5, r1=1.0),
              make_strategy(m, "B", 1.0, put_k=(140_000, 120_000))]
    res = m.evaluate(paths, strats)
    none = res[0]["mean"]
    for r in res:
        assert r["mean"] == pytest.approx(none - r["receipt_mean"] + r["put_pay_mean"] + r["premium"], abs=1e-6), r["id"]


def golden_rows(fake_inputs):
    m = Model(fake_inputs())
    paths = m.simulate_paths(2000, 0.53, 1)
    strats = [make_strategy(m, "none"), make_strategy(m, "A"), make_strategy(m, "B"), make_strategy(m, "A", r1=1.0)]
    keys = ("mean", "p95", "p99", "premium", "receipt_mean", "put_pay_mean")
    return {r["id"]: {k: r[k] for k in keys} for r in m.evaluate(paths, strats)}


def test_golden_fake_inputs(fake_inputs):
    rows = golden_rows(fake_inputs)
    if os.environ.get("WRITE_GOLDEN"):
        GOLDEN.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert set(rows) == set(golden)
    for sid, vals in golden.items():
        for k, v in vals.items():
            assert rows[sid][k] == pytest.approx(v, rel=1e-9, abs=1e-9), (sid, k)
