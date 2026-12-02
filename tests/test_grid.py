"""격자 계산기. 입력은 지어낸 값, 경로 수는 작게."""
import json

import numpy as np
import pytest

from model.engine import Model, make_strategy
from model.grid import build, hist_counts, run_scenario
from pipeline.rights_check import FORBIDDEN_NAME_PARTS

SMALL_AXES = {"A": {"q_mult": [1.0], "alpha": [1.20], "r1": [0.0, 1.0]},
              "B": {"q_mult": [1.0], "put": [[130_000, 110_000]], "r1": [1.0]},
              "scenario": {"vol": [53], "jump": [0, 1], "premium": [0, 20]}}
FAKE_PROV = {"steo_release": "2026-11", "anchor_month": "2026-11", "anchor_level": 100.0, "anchor_obs": 17,
             "anchor_first": "2026-11-02", "anchor_last": "2026-11-24", "scale": 0.98, "fx": 1300.0,
             "fx_date": "2026-11-23", "hist_source": {}, "fwd_avg_2027": 100.0}


def test_hist_counts_clip_tails():
    edges = np.linspace(-100, 100, 41)
    counts = hist_counts(np.array([-1e9, 0.0, 1e9, 100.0]), edges)
    assert len(counts) == 40 and sum(counts) == 4 and counts[0] == 1 and counts[-1] == 2


def test_histogram_clips_tails_and_sums_to_n(fake_inputs):
    m = Model(fake_inputs())
    out = run_scenario(m, [make_strategy(m, "none"), make_strategy(m, "A")], 53, 0, 0, 500, 1)
    assert len(out["edges"]) == 41 and out["edges"][0] < out["edges"][-1]
    for r in out["results"].values():
        assert sum(r["hist"]) == 500 and len(r["hist"]) == 40


def test_premium_shift_only_moves_realized_paths(fake_inputs):
    m = Model(fake_inputs())
    strats = [make_strategy(m, "none"), make_strategy(m, "A")]
    p0 = run_scenario(m, strats, 53, 0, 0, 500, 1)["results"]
    p20 = run_scenario(m, strats, 53, 0, 20, 500, 1)["results"]
    a = "A-q1.0-a1.20-r0.0"
    assert p20[a]["premium"] == p0[a]["premium"] and p20[a]["receipt_max"] == p0[a]["receipt_max"]
    assert p20["none"]["mean"] > p0["none"]["mean"]


def test_same_paths_within_scenario(fake_inputs):
    m = Model(fake_inputs())
    one = run_scenario(m, [make_strategy(m, "none"), make_strategy(m, "A", r1=0.0)], 53, 1, 0, 500, 1)["results"]["none"]
    two = run_scenario(m, [make_strategy(m, "none"), make_strategy(m, "A", r1=1.0)], 53, 1, 0, 500, 1)["results"]["none"]
    assert one == two


def test_result_fields_and_rounding(fake_inputs):
    m = Model(fake_inputs())
    r = run_scenario(m, [make_strategy(m, "B")], 53, 0, 0, 500, 1)["results"]["B-q1.0-p13-11-r0.0"]
    for k in ("mean", "p5", "p50", "p95", "p99", "peak_p95", "premium", "receipt_mean", "put_pay_mean", "receipt_max", "put_pay_max"):
        assert r[k] == round(r[k], 1), k
    assert set(r["exceed"]) == {"500", "1000", "1500"} and all(v == round(v, 4) for v in r["exceed"].values())
    assert r["zero_cost"] is True and r["put_pay_max"] > 0 and 1.0 < r["alpha"] < 1.6


def test_build_writes_manifest_and_files(fake_inputs, tmp_path):
    build("vtest", tmp_path, n_paths=300, seed=1, axes=SMALL_AXES, inputs=(fake_inputs(), FAKE_PROV))
    man = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    files = sorted(p.name for p in tmp_path.iterdir() if p.name != "manifest.json")
    assert len(files) == 4 == len(man["scenarios"]) and "v53-j1-p20.json" in files
    assert man["defaults"]["threshold"] == 1000 and man["n_paths"] == 300 and man["version"] == "vtest"
    assert {s["id"] for s in man["strategies"]} == {"none", "A-q1.0-a1.20-r0.0", "A-q1.0-a1.20-r1.0", "B-q1.0-p13-11-r1.0"}
    text = " ".join(man["conditions"])
    assert len(man["conditions"]) >= 8 and "STEO" in text and "H.10" in text and "아시아 프리미엄" in text
    assert man["inputs"]["fx"] == 1300.0 and len(man["inputs"]["fwd_2027"]) == 12 and len(man["inputs"]["hist_2026"]) == 6
    assert not any(part in f.lower() for f in files + ["manifest.json"] for part in FORBIDDEN_NAME_PARTS)


def test_conditions_state_budget_premium_timing_and_sources(fake_inputs):
    from model.grid import conditions
    text = " ".join(conditions(FAKE_PROV, fake_inputs(), "vtest", 300))
    assert "11/2~11/24 평균(17일)" in text                       # 기준월이 부분 월이면 그대로 밝힌다
    assert "예산" in text and "+$0" in text and "체결 뒤" in text   # 예산 정의와 프리미엄 충격 시점
    assert "가정" in text and "연 0.6회" in text                   # 점프는 통계로 확인한 가정
    assert "공문" in text and "eia.gov" in text                    # 아시아 프리미엄 범위의 근거
