"""모델 입력. 팀 v4c의 INPUTS 딕셔너리와 같은 키를 담는 불변 객체."""
from __future__ import annotations

import datetime as dt
from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True)
class GapTerms:
    """A안·B안(갭 커버) 계약 조건. 금액은 원/bbl, 수량은 bbl."""
    alpha: float
    safe_krw: float
    width_krw: float
    put_k1: float
    put_k2: float
    q_peak: float
    q_base: float
    peak_months: tuple[int, ...]
    reduce_pct: float
    reduce_pct_peak: float
    reduce_trigger: float
    w_basis: tuple[float, float, float]
    k2_cap_safe: bool
    q_put_peak: float
    q_put_base: float


@dataclass(frozen=True)
class Inputs:
    V_year: float                      # 연간 소비량(백만 bbl)
    N1: float                          # ① 순델타 명목(백만 bbl)
    FX: float                          # 원/달러(판 기준일 고정)
    rf: float
    eps: float                         # 수요 반응 계수
    dom_krw_per_stage_net: float
    pax_dom: float
    pax_zone: tuple[float, ...]        # 국제선 6구간 여객
    jeju_table_known: dict[int, tuple] # 단계 → 6구간 USD 할증료(None = 미확인)
    cap_intl: float                    # 국제선 33단계 상한($/bbl)
    intl: tuple[int, int, int]         # 국제선 단계 규칙(시작 ¢/gal, 폭, 최대 단계)
    dom: tuple[int, int, int]
    weights: tuple[float, ...]         # 발권 코호트 가중
    val_date: dt.date                  # 체결일
    fwd: tuple[float, ...]             # 선도경로 2027-01..2028-03($/bbl, 15개)
    hist_2026: tuple[float, ...]       # 2026-07..12 월평균($/bbl, 6개)
    basis_known: dict[str, float]      # 발권월 → 산정 MOPS($/bbl). 공개 판은 {}
    vol_quote: float
    vol_mid: float
    margin: float
    vol_real: dict[str, float]
    jump: dict
    jump_stat: dict
    n_paths: int
    seed: int
    days: int
    thresholds: tuple[float, ...]
    gap: GapTerms
    q_share: tuple[float, ...]         # 분기 ASK 비중
    cap_dom: float = 252.0
    threshold_main: float = 1000.0
    conf: float = 0.05
    meta: dict = field(default_factory=dict, compare=False)


def _gap(g: Mapping) -> GapTerms:
    return GapTerms(alpha=g["alpha"], safe_krw=g["safe_krw"], width_krw=g["width_krw"], put_k1=g["put_k1"], put_k2=g["put_k2"],
                    q_peak=g["q_peak"], q_base=g["q_base"], peak_months=tuple(g["peak_months"]), reduce_pct=g["reduce_pct"],
                    reduce_pct_peak=g["reduce_pct_peak"], reduce_trigger=g["reduce_trigger"], w_basis=tuple(g["w_basis"]),
                    k2_cap_safe=bool(g.get("k2_cap_safe", False)), q_put_peak=g["q_put_peak"], q_put_base=g["q_put_base"])


def from_team_v4(d: Mapping) -> Inputs:
    """팀 v4c INPUTS 딕셔너리 → Inputs. fwd = fwd_2027 + fwd_2028."""
    return Inputs(
        V_year=d["V_year"], N1=d["N1"], FX=d["FX"], rf=d["rf"], eps=d["eps"], dom_krw_per_stage_net=d["dom_krw_per_stage_net"],
        pax_dom=d["pax_dom"], pax_zone=tuple(d["pax_zone"]), jeju_table_known=dict(d["jeju_table_known"]), cap_intl=d["cap_intl"],
        intl=tuple(d["intl"]), dom=tuple(d["dom"]), weights=tuple(d["weights"]), val_date=d["val_date"],
        fwd=tuple(list(d["fwd_2027"]) + list(d["fwd_2028"])), hist_2026=tuple(d["hist_2026"]), basis_known=dict(d.get("basis_known", {})),
        vol_quote=d["vol_quote"], vol_mid=d["vol_mid"], margin=d["margin"], vol_real=dict(d["vol_real"]), jump=dict(d["jump"]),
        jump_stat=dict(d["jump_stat"]), n_paths=d["n_paths"], seed=d["seed"], days=d["days"], thresholds=tuple(d["thresholds"]),
        gap=_gap(d["gap"]), q_share=tuple(d["q_share"]), cap_dom=d.get("cap_dom", 252.0),
        threshold_main=d.get("threshold_main", 1000.0), conf=d.get("conf", 0.05))
