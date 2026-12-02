"""공용 픽스처. 모델 입력은 전부 지어낸 값(팀 실제 입력 아님)."""
import datetime as dt

import pytest


def make_fake_inputs(fwd=100.0, hist=100.0, **gap_overrides):
    from model.inputs import GapTerms, Inputs  # 지연 import: model이 없어도 다른 테스트는 돈다

    gap = dict(alpha=1.20, safe_krw=260_000, width_krw=80_000, put_k1=130_000, put_k2=110_000,
               q_peak=150_000, q_base=90_000, peak_months=(4, 5, 6), reduce_pct=0.15, reduce_pct_peak=0.30,
               reduce_trigger=0.85, w_basis=(0.4, 0.4, 0.2), k2_cap_safe=True, q_put_peak=95_000, q_put_base=90_000)
    gap.update(gap_overrides)
    return Inputs(
        V_year=3.0, N1=2.5, FX=1300.0, rf=0.04, eps=0.3, dom_krw_per_stage_net=1500.0, pax_dom=4_000_000,
        pax_zone=(1_000_000,) * 6, jeju_table_known={10: (10, 12, 14, 16, 18, 20), 33: (40, 50, 60, 70, 80, 90)},
        cap_intl=197.4, intl=(150, 10, 33), dom=(120, 20, 25), weights=(0.20, 0.35, 0.20, 0.12, 0.13),
        val_date=dt.date(2026, 12, 30), fwd=(float(fwd),) * 15, hist_2026=(float(hist),) * 6, basis_known={},
        vol_quote=0.56, vol_mid=0.53, margin=0.03, vol_real={"낙관": 0.36, "기본": 0.53, "보수": 0.77},
        jump=dict(lam=0.5, mean_log=0.45, sd_log=0.20, half_life_m=3.0),
        jump_stat=dict(lam=0.6, mean_log=0.48, sd_log=0.50, half_life_m=1.5),
        n_paths=2000, seed=1, days=21, thresholds=(500.0, 1000.0, 1500.0), gap=GapTerms(**gap), q_share=(0.25,) * 4)


@pytest.fixture
def fake_inputs():
    return make_fake_inputs
