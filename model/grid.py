"""시뮬레이터 격자: 구조 × 계약 축 × 시나리오를 판(version)으로 미리 계산해 JSON으로 쓴다.

같은 시나리오 안의 전략은 같은 경로로 비교한다. 예산·행사가·프리미엄은 체결일 기준(아시아 프리미엄 0)으로 고정하고,
아시아 프리미엄은 실현 경로의 2027-01 이후 일별 값에만 더한다(체결 뒤 아시아가 걸프연안보다 비싸지는 위험).
"""
from __future__ import annotations

import datetime as dt
import itertools
import json
import math
from pathlib import Path

import numpy as np

from model.engine import Model, Strategy, make_strategy
from model.inputs import Inputs

AXES = {
    "A": {"q_mult": [0.5, 1.0, 1.5], "alpha": [1.10, 1.20, 1.30], "r1": [0.0, 0.5, 1.0]},
    "B": {"q_mult": [0.5, 1.0, 1.5], "put": [[120_000, 100_000], [130_000, 110_000], [140_000, 120_000]], "r1": [0.0, 0.5, 1.0]},
    "scenario": {"vol": [36, 53, 77], "jump": [0, 1], "premium": [0, 20, 40]},
}
DEFAULTS = {"A": {"q_mult": 1.0, "alpha": 1.20, "r1": 1.0}, "B": {"q_mult": 1.0, "put": [130_000, 110_000], "r1": 1.0},
            "scenario": {"vol": 53, "jump": 0, "premium": 0}, "threshold": 1000}
THRESHOLDS = [500, 1000, 1500]
N_BINS = 40
BIN_STEP = 50.0  # 억원: 히스토그램 범위를 이 단위로 내림·올림


def scenario_id(vol: int, jump: int, premium: int) -> str:
    return f"v{int(vol)}-j{int(jump)}-p{int(premium)}"


def strategies_for(model: Model, axes=AXES) -> list[Strategy]:
    out = [make_strategy(model, "none")]
    a = axes["A"]
    for q, al, r1 in itertools.product(a["q_mult"], a["alpha"], a["r1"]):
        out.append(make_strategy(model, "A", q_mult=q, alpha=al, r1=r1))
    b = axes["B"]
    for q, pk, r1 in itertools.product(b["q_mult"], b["put"], b["r1"]):
        out.append(make_strategy(model, "B", q_mult=q, put_k=(pk[0], pk[1]), r1=r1))
    return out


def hist_counts(annual: np.ndarray, edges) -> list[int]:
    """범위 밖 값은 양 끝 칸에 합친다(합계 = 경로 수)."""
    edges = np.asarray(edges, dtype=float)
    counts, _ = np.histogram(np.clip(annual, edges[0], edges[-1]), bins=edges)
    return [int(c) for c in counts]


def _edges(annuals: list[np.ndarray]) -> list[float]:
    lo = min(float(np.quantile(a, 0.005)) for a in annuals)
    hi = max(float(np.quantile(a, 0.995)) for a in annuals)
    lo = math.floor(lo / BIN_STEP) * BIN_STEP; hi = math.ceil(hi / BIN_STEP) * BIN_STEP
    if hi <= lo:
        hi = lo + BIN_STEP
    return [round(float(x), 4) for x in np.linspace(lo, hi, N_BINS + 1)]


def _r1(x: float) -> float:
    return round(float(x), 1)


def run_scenario(model: Model, strategies: list[Strategy], vol: int, jump: int, premium: int, n: int, seed: int) -> dict:
    paths = model.simulate_paths(n, vol / 100.0, seed, model.inp.jump if jump else None)
    if premium:
        paths = paths.copy(); paths[:, model.NH:, :] += float(premium)
    res = model.evaluate(paths, strategies)
    edges = _edges([r["annual"] for r in res])
    results = {}
    for s, r in zip(strategies, res):
        gap = s.kind == "gap"
        results[s.id] = {
            "mean": _r1(r["mean"]), "p5": _r1(r["p5"]), "p50": _r1(r["p50"]), "p95": _r1(r["p95"]), "p99": _r1(r["p99"]),
            "peak_p95": _r1(r["peak_p95"]), "exceed": {k: round(v, 4) for k, v in r["exceed"].items()},
            "premium": _r1(r["premium"]), "receipt_mean": _r1(r["receipt_mean"]), "put_pay_mean": _r1(r["put_pay_mean"]),
            "receipt_max": _r1(model.max_receipt(s.alpha, s.q_mult)) if gap else 0.0,
            "put_pay_max": _r1(model.max_put_pay(s.q_mult, s.put_k)) if gap and s.put else 0.0,
            "alpha": round(s.alpha, 4), "zero_cost": bool(s.zero_cost), "hist": hist_counts(r["annual"], edges)}
    return {"scenario": {"id": scenario_id(vol, jump, premium), "vol": vol, "jump": jump, "premium": premium},
            "edges": edges, "results": results}


def _md(iso: str | None) -> str:
    return f"{int(iso[5:7])}/{int(iso[8:10])}" if iso else "?"


def conditions(prov: dict, inp: Inputs, version: str, n_paths: int) -> list[str]:
    fx = f"{prov['fx']:,.2f}"
    anchor = f"{_md(prov.get('anchor_first'))}~{_md(prov.get('anchor_last'))} 평균({prov.get('anchor_obs', '?')}일)"
    return [
        f"선도경로: EIA 단기 에너지 전망(STEO) {prov['steo_release']}호의 항공유(정유사 재판매가) 2027년 월별 전망 모양을 "
        f"걸프연안 현물 {prov['anchor_month'][:4]}년 {anchor} ${prov['anchor_level']:.1f}/bbl에 맞춰 옮겼다(배율 {prov['scale']:.3f}). "
        f"2027년 평균 ${prov['fwd_avg_2027']:.1f}/bbl. 팀 발표는 싱가포르 선물 기반 합성 커브라 숫자가 다르다.",
        "예산과 체결 조건: 예산은 이 선도경로(아시아 프리미엄 +$0)를 그대로 따를 때의 급유월 순연료비다. 행사가·프리미엄·① 콜 가격도 "
        "+$0 기준으로 체결일에 정한다. 아시아 프리미엄(+$20·+$40)은 체결 뒤 실현 가격(2027년 1월부터)에만 더하는 충격이라, "
        "프리미엄이 커져도 선지급은 그대로이고 수취와 예산 초과가 커진다. 2026년 실적 구간은 바꾸지 않는다.",
        "MOPS(싱가포르) 대용: 걸프연안 경로 + 아시아 프리미엄(+$0/+$20/+$40 per bbl). 팀 조사 C에서 항공사 유류할증료 공문에 실린 "
        "MOPS 월평균과 같은 달 EIA 걸프연안 월평균(https://www.eia.gov/dnav/pet/hist/EER_EPJK_PF4_RGC_DPGD.htm)을 비교하면 "
        "2025년 평균 약 −$2.5, 2026년 3~4월 +$35~+40, 5~10월 −$3~−15였다. 걸프연안 자료로 잡은 변동성·점프는 아시아 급등을 과소평가할 수 있다.",
        "2026년 7~12월 수준은 EIA 걸프연안 현물 월평균(관측이 모자란 달은 옮긴 STEO 값). 실제 할증료 산정 MOPS가 더 높았던 달이 있어 "
        "2027년 초 할증료 단계가 공지보다 낮게 계산될 수 있다.",
        f"환율: 연준 H.10 {fx}원({prov['fx_date']} 관측)으로 고정. 팀 발표는 1,330원.",
        "변동성 36/53/77%: 팀 v4 모델의 낙관·기본·보수 값(팀 조사 E의 EIA 걸프연안 일별 변동성 분석 바탕). 급등 점프(연 0.5회·중앙값 +57%·"
        "반감기 3개월)는 가정이며, 팀 조사 G가 1990~2026 EIA 걸프연안 일별 자료에서 센 급등(60영업일 안 +40% 이상, 연 0.6회·중앙값 +62%) "
        "범위 안임을 확인했다.",
        "소비량·유류할증료 단계표·구간별 여객·수요 반응 계수: 팀 순노출 v4(제주항공 DART 공시·항공사 공지·항공정보포털 통계).",
        f"가격결정: Black-76, 콜 변동성 {inp.vol_quote:.0%}(호가 가정)·풋 {inp.vol_mid - inp.margin:.0%}, 무위험금리 {inp.rf:.1%}(가정), "
        f"체결 {inp.val_date.isoformat()}. B안의 행사가 계수 α*는 콜스프레드 프리미엄 = 풋스프레드 수취(제로코스트)가 되도록 계산.",
        f"경로 {n_paths:,}개·시드 고정. 같은 시나리오 안의 전략은 같은 경로로 비교한다. 판 {version}은 주간 갱신하지 않는다"
        "(시세 상태 바·차트만 매주 갱신).",
    ]


def build(version: str, out_dir: Path, n_paths: int, seed: int, axes=AXES, inputs: tuple[Inputs, dict] | None = None) -> None:
    if inputs is None:
        from model.public import load_public_inputs
        inputs = load_public_inputs()
    inp, prov = inputs
    model = Model(inp)
    strategies = strategies_for(model, axes)
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    sc = axes["scenario"]; scenarios = []
    for vol, jump, prem in itertools.product(sc["vol"], sc["jump"], sc["premium"]):
        data = run_scenario(model, strategies, vol, jump, prem, n_paths, seed)
        data = {"schema": 1, "version": version, **data}
        fname = f"{data['scenario']['id']}.json"
        (out_dir / fname).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
        scenarios.append({"id": data["scenario"]["id"], "file": fname, "vol": vol, "jump": jump, "premium": prem})
    strat_meta = []
    for s in strategies:
        structure = "none" if s.kind == "none" else ("B" if s.put else "A")
        strat_meta.append({"id": s.id, "structure": structure, "q_mult": s.q_mult if s.kind == "gap" else None,
                           "alpha": round(s.alpha, 4) if s.kind == "gap" else None,
                           "put": [int(s.put_k[0]), int(s.put_k[1])] if s.put and s.put_k else None,
                           "r1": s.r1 if s.kind == "gap" else None, "zero_cost": bool(s.zero_cost)})
    manifest = {"schema": 1, "version": version, "built": dt.date.today().isoformat(), "n_paths": n_paths, "seed": seed,
                "axes": axes, "defaults": DEFAULTS, "thresholds": THRESHOLDS, "strategies": strat_meta, "scenarios": scenarios,
                "inputs": {**prov, "fwd_2027": [round(x, 2) for x in inp.fwd[:12]], "hist_2026": [round(x, 2) for x in inp.hist_2026]},
                "conditions": conditions(prov, inp, version, n_paths)}
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
