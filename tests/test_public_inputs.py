"""공개 입력 조립. market·steo·매개변수는 지어낸 값."""
import json
from pathlib import Path

import pytest

from model.public import monthly_means, public_inputs, rescale

PARAMS = json.loads((Path(__file__).resolve().parents[1] / "model" / "params_v4c.json").read_text(encoding="utf-8"))
MONTHS = [f"2026-{m:02d}" for m in range(7, 13)] + [f"2027-{m:02d}" for m in range(1, 13)]


def fake_market():
    pts = []
    for m, n in (("2026-07", 20), ("2026-08", 20), ("2026-09", 9), ("2026-10", 20), ("2026-11", 15)):
        pts += [[f"{m}-{d:02d}", 100.0 + d] for d in range(1, n + 1)]
    return {"latest": {"usdkrw": {"date": "2026-11-23", "krw": 1400.0}}, "series": {"jet_usd_bbl": pts}}


def fake_steo():
    return {"release": "2026-11", "values": {m: 3.0 + i / 100 for i, m in enumerate(MONTHS)}}


def test_monthly_means_requires_min_obs():
    mm = monthly_means(fake_market()["series"]["jet_usd_bbl"], ["2026-08", "2026-09", "2026-12"])
    assert mm["2026-08"] == pytest.approx(100 + 10.5)
    assert mm["2026-09"] is None and mm["2026-12"] is None


def test_rescale_hits_anchor_exactly():
    out = rescale({"a": 2.0, "b": 3.0}, "a", 150.0)
    assert out["a"] == 150.0 and out["b"] == pytest.approx(225.0)


def test_public_inputs_rules():
    inp, prov = public_inputs(PARAMS, fake_market(), fake_steo(), anchor_month="2026-11")
    nov = 100 + 8.0                                 # 1..15일 평균
    scale = nov / ((3.0 + 4 / 100) * 42)            # STEO 2026-11은 MONTHS의 5번째
    assert prov["scale"] == pytest.approx(scale)
    assert inp.basis_known == {}
    assert inp.FX == 1400.0 and prov["fx_date"] == "2026-11-23"
    assert len(inp.fwd) == 15 and inp.fwd[12] == inp.fwd[13] == inp.fwd[14] == inp.fwd[11]
    assert inp.fwd[0] == pytest.approx((3.0 + 6 / 100) * 42 * scale)
    assert inp.hist_2026[4] == pytest.approx(nov)                       # 2026-11 = EIA 월평균
    assert inp.hist_2026[2] == pytest.approx((3.0 + 2 / 100) * 42 * scale)   # 2026-09 관측 9개 → STEO 대체
    assert prov["hist_source"]["2026-09"] != prov["hist_source"]["2026-07"]
    assert inp.gap.alpha == PARAMS["gap"]["alpha"] and inp.n_paths == PARAMS["n_paths"]
