import numpy as np
import pytest

from model.engine import Model, Strategy, stage

NONE = Strategy(id="none", kind="none")


def test_flat_forward_budget_path_has_zero_deviation(fake_inputs):
    m = Model(fake_inputs())
    (res,) = m.evaluate(m.path_from_monthly(m.MONTH_LEVEL), [NONE])
    assert res["mean"] == pytest.approx(0, abs=1e-9)


def test_none_strategy_has_no_cashflows(fake_inputs):
    m = Model(fake_inputs())
    (res,) = m.evaluate(m.simulate_paths(200, 0.5, 3), [NONE])
    assert res["premium"] == res["receipt_mean"] == res["put_pay_mean"] == 0
    assert set(res["exceed"]) == {"500", "1000", "1500"}
    assert res["p5"] <= res["p50"] <= res["p95"] <= res["p99"]


def test_same_seed_same_paths(fake_inputs):
    m = Model(fake_inputs())
    assert np.array_equal(m.simulate_paths(100, 0.5, 7), m.simulate_paths(100, 0.5, 7))


def test_stage_rule():
    intl = (150, 10, 33)
    assert stage(147.0, intl) == 21          # 147 $/bbl = 350¢/gal → (350−150)/10 + 1
    assert stage(400.0, intl) == 33          # 상한
    assert stage(50.0, intl) == 0            # 하한
