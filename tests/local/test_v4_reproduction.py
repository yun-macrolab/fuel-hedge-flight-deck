"""팀 v4c 재현(로컬 전용). TEAM_V4_DIR이 없으면 건너뛴다.

실제 입력에는 MOPS·CME에서 나온 값이 섞여 있어 저장소에 넣지 않는다. 이 테스트는 팀 폴더의
시뮬레이션_v4_jeju.py(INPUTS만 ast로 읽음)와 stress_data/v4_key.json을 읽어 비교만 하고, 숫자를 출력하지 않는다.
"""
import ast
import datetime
import json
import os
from pathlib import Path

import pytest

TEAM = os.environ.get("TEAM_V4_DIR")
pytestmark = pytest.mark.skipif(not TEAM, reason="TEAM_V4_DIR 없음(로컬 전용 재현 테스트)")

FIELDS = {"평균": "mean", "P95": "p95", "P99": "p99", "누적최고점P95": "peak_p95",
          "프리미엄평균": "premium", "수취평균": "receipt_mean", "풋지급평균": "put_pay_mean"}
APPROX = dict(rel=1e-9, abs=1e-9)


def team_inputs() -> dict:
    src = (Path(TEAM) / "시뮬레이션_v4_jeju.py").read_text(encoding="utf-8")
    node = next(n for n in ast.parse(src).body
                if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "INPUTS" for t in n.targets))
    return eval(compile(ast.Expression(node.value), "INPUTS", "eval"), {"dt": datetime})


def team_key() -> dict:
    return json.loads((Path(TEAM) / "stress_data" / "v4_key.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def run():
    from model.engine import Model, Strategy
    from model.inputs import from_team_v4

    inp = from_team_v4(team_inputs())
    m = Model(inp)
    sig_q, sig_put = inp.vol_quote, inp.vol_mid - inp.margin
    csA, _ = m.gap_premium(inp.gap.alpha, sig_q, sig_put)
    a_star, _ = m.solve_alpha(sig_q, sig_put)
    csB, psB = m.gap_premium(a_star, sig_q, sig_put)
    prem1 = m.prem1_total_krw(1.0, sig_q)
    strategies = [Strategy(id="무헤지", kind="none"),
                  Strategy(id="A안'(선지급", kind="gap", alpha=inp.gap.alpha, premium_krw=csA * 1e8),
                  Strategy(id="B안'(제로코스트", kind="gap", alpha=a_star, put=True, premium_krw=max(0.0, csB - psB) * 1e8),
                  Strategy(id="결합a'", kind="gap", alpha=inp.gap.alpha, r1=1.0, premium_krw=csA * 1e8 + prem1)]
    paths = m.simulate_paths(inp.n_paths, inp.vol_real["기본 53%"], inp.seed, None)
    res = {r["id"]: r for r in m.evaluate(paths, strategies)}
    return dict(res=res, alpha_star=a_star, A_prem=csA)


def test_pricing_matches_team(run):
    key = team_key()
    assert run["alpha_star"] == pytest.approx(key["alpha_star"], **APPROX)
    assert run["A_prem"] == pytest.approx(key["A_prem"], **APPROX)


@pytest.mark.parametrize("prefix", ["무헤지", "A안'(선지급", "B안'(제로코스트", "결합a'"])
def test_monte_carlo_base_set_matches_team(run, prefix):
    rows = team_key()["mc_key"]["기본 53% · 점프 없음"]
    team = next(r for r in rows if r["전략"].startswith(prefix))
    ours = run["res"][prefix]
    for k, ok in FIELDS.items():
        assert ours[ok] == pytest.approx(team[k], **APPROX), k
    assert ours["exceed"]["1000"] == pytest.approx(team["초과확률_1000"], **APPROX)


def test_public_params_plus_team_market_inputs_rebuild_team_inputs():
    """params_v4c.json(공개 매개변수) + 팀의 빠진 5개 키 = 팀 INPUTS 그대로."""
    from model.inputs import from_team_v4
    from model.public import params_to_team_dict

    team = team_inputs()
    params = json.loads((Path(__file__).resolve().parents[2] / "model" / "params_v4c.json").read_text(encoding="utf-8"))
    d = params_to_team_dict(params)
    d.update({k: team[k] for k in ("fwd_2027", "fwd_2028", "hist_2026", "basis_known", "FX")})
    assert from_team_v4(d) == from_team_v4(team)
