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


# --- 판 입력 고정(최종 리뷰 Important 3): 판은 site/public/data/market.json(매주 바뀜)이 아니라 고정 스냅숏에서 다시 만든다 ---
import shutil

from model.public import load_public_inputs, market_snapshot, public_inputs_from_snapshot

ROOT = Path(__file__).resolve().parents[1]


def test_snapshot_round_trip():
    a = public_inputs(PARAMS, fake_market(), fake_steo(), anchor_month="2026-11")
    b = public_inputs_from_snapshot(PARAMS, market_snapshot(fake_market(), anchor_month="2026-11"), fake_steo())
    assert a[0] == b[0] and a[1] == b[1]
    assert a[1]["anchor_obs"] == 15 and a[1]["anchor_first"] == "2026-11-01" and a[1]["anchor_last"] == "2026-11-15"


def test_load_public_inputs_uses_frozen_snapshot(tmp_path):
    (tmp_path / "model" / "data").mkdir(parents=True)
    shutil.copy(ROOT / "model" / "params_v4c.json", tmp_path / "model" / "params_v4c.json")
    (tmp_path / "model" / "data" / "steo_2026-11.json").write_text(json.dumps(fake_steo()), encoding="utf-8")
    (tmp_path / "model" / "data" / "market_snapshot.json").write_text(json.dumps(market_snapshot(fake_market())), encoding="utf-8")
    inp, prov = load_public_inputs(tmp_path)          # site/public/data/market.json 없이도 된다
    assert inp.FX == 1400.0 and prov["anchor_obs"] == 15


def test_repo_snapshot_reproduces_v1_manifest():
    inp, prov = load_public_inputs()
    man = json.loads((ROOT / "site" / "public" / "data" / "sim" / "v1" / "manifest.json").read_text(encoding="utf-8"))
    assert prov["fx"] == man["inputs"]["fx"] and prov["anchor_level"] == pytest.approx(man["inputs"]["anchor_level"], rel=1e-12)
    assert [round(x, 2) for x in inp.hist_2026] == man["inputs"]["hist_2026"]
    assert [round(x, 2) for x in inp.fwd[:12]] == man["inputs"]["fwd_2027"]
