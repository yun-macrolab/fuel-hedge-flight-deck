"""공개 자료로 모델 입력을 조립한다(팀 v4c에서 MOPS·CME로 만든 세 입력만 바꾼다).

- 선도경로: STEO 항공유 월별 전망($/gal × 42)을 기준월 걸프연안 현물 월평균 수준으로 옮긴 값. 2028-01..03은 2027-12 값.
- 2026-07..12 수준: 걸프연안 현물(EIA) 월평균, 관측이 모자란 달은 옮긴 STEO 값.
- 산정 MOPS(basis_known): 쓰지 않음. 환율: H.10 최신값(판 기준일 고정).

판은 매주 바뀌는 site/public/data/market.json이 아니라 model/data/market_snapshot.json(판을 만들 때 고정한 월평균·환율)에서
다시 만든다. 새 판을 만들 때만 스냅숏을 새로 찍는다(python -m pipeline.build_sim --refresh-market-snapshot).
"""
from __future__ import annotations

import datetime as dt
import json
from collections.abc import Mapping
from pathlib import Path

from model.inputs import Inputs, from_team_v4

GAL_PER_BBL = 42
HIST_MONTHS = [f"2026-{m:02d}" for m in range(7, 13)]
FWD_MONTHS = [f"2027-{m:02d}" for m in range(1, 13)]
ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "model" / "data" / "market_snapshot.json"


def monthly_means(points, months, min_obs=10) -> dict[str, float | None]:
    out = {}
    for m in months:
        vals = [float(v) for d, v in points if str(d).startswith(m)]
        out[m] = sum(vals) / len(vals) if len(vals) >= min_obs else None
    return out


def rescale(values: Mapping[str, float], anchor_month: str, anchor_level: float) -> dict[str, float]:
    k = anchor_level / values[anchor_month]
    return {m: (anchor_level if m == anchor_month else v * k) for m, v in values.items()}


def params_to_team_dict(params: Mapping) -> dict:
    """params_v4c.json(JSON 표기) → 팀 INPUTS 모양(날짜·정수 키 복원), 출처 메모 제외."""
    d = {k: v for k, v in params.items() if not k.startswith("_")}
    d["val_date"] = dt.date.fromisoformat(d["val_date"])
    d["jeju_table_known"] = {int(k): tuple(v) for k, v in d["jeju_table_known"].items()}
    return d


def market_snapshot(market: Mapping, anchor_month: str = "2026-11", min_obs: int = 10) -> dict:
    """판 입력으로 쓰는 시세 부분만 고정: 월별 평균·관측 수·첫날·끝날, 환율."""
    pts = market["series"]["jet_usd_bbl"]
    months = {}
    for m in sorted(set(HIST_MONTHS + [anchor_month])):
        days = [str(d) for d, _ in pts if str(d).startswith(m)]
        months[m] = {"mean": monthly_means(pts, [m], min_obs)[m], "obs": len(days),
                     "first": min(days) if days else None, "last": max(days) if days else None}
    usdkrw = market["latest"]["usdkrw"]
    return {"anchor_month": anchor_month, "min_obs": min_obs, "monthly": months, "fx": float(usdkrw["krw"]),
            "fx_date": usdkrw["date"], "market_generated_at": market.get("generated_at"),
            "source": "EIA 걸프연안 항공유 현물 EER_EPJK_PF4_RGC_DPG 일별의 월평균, 연준 H.10 RXI_N.B.KO"}


def public_inputs_from_snapshot(params: Mapping, snap: Mapping, steo: Mapping) -> tuple[Inputs, dict]:
    anchor_month = snap["anchor_month"]
    steo_bbl = {m: v * GAL_PER_BBL for m, v in steo["values"].items()}
    anchor = snap["monthly"][anchor_month]
    if anchor["mean"] is None:
        raise ValueError(f"기준월 {anchor_month}의 걸프연안 관측이 모자람")
    anchor_level = anchor["mean"]
    scaled = rescale(steo_bbl, anchor_month, anchor_level)
    hist, hist_source = [], {}
    for m in HIST_MONTHS:
        mean = snap["monthly"][m]["mean"]
        if mean is not None:
            hist.append(mean); hist_source[m] = "EIA 걸프연안 현물 월평균"
        else:
            hist.append(scaled[m]); hist_source[m] = "STEO 전망을 기준월 수준으로 옮긴 값"
    fwd27 = [scaled[m] for m in FWD_MONTHS]
    d = params_to_team_dict(params)
    d.update(fwd_2027=fwd27, fwd_2028=[fwd27[-1]] * 3, hist_2026=hist, basis_known={}, FX=float(snap["fx"]))
    prov = {"steo_release": steo.get("release"), "anchor_month": anchor_month, "anchor_level": anchor_level,
            "anchor_obs": anchor["obs"], "anchor_first": anchor["first"], "anchor_last": anchor["last"],
            "scale": anchor_level / steo_bbl[anchor_month], "fx": float(snap["fx"]), "fx_date": snap["fx_date"],
            "hist_source": hist_source, "fwd_avg_2027": sum(fwd27) / 12}
    return from_team_v4(d), prov


def public_inputs(params: Mapping, market: Mapping, steo: Mapping, anchor_month: str = "2026-11") -> tuple[Inputs, dict]:
    return public_inputs_from_snapshot(params, market_snapshot(market, anchor_month), steo)


def write_market_snapshot(root=None, anchor_month: str = "2026-11") -> Path:
    root = Path(root) if root else ROOT
    market = json.loads((root / "site" / "public" / "data" / "market.json").read_text(encoding="utf-8"))
    path = root / "model" / "data" / "market_snapshot.json"
    path.write_text(json.dumps(market_snapshot(market, anchor_month), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return path


def load_public_inputs(root=None) -> tuple[Inputs, dict]:
    """판 입력 조립: model/params_v4c.json, model/data/market_snapshot.json(고정), model/data/steo_*.json(최신)."""
    root = Path(root) if root else ROOT
    read = lambda p: json.loads(p.read_text(encoding="utf-8"))
    steo_path = sorted((root / "model" / "data").glob("steo_*.json"))[-1]
    return public_inputs_from_snapshot(read(root / "model" / "params_v4c.json"),
                                       read(root / "model" / "data" / "market_snapshot.json"), read(steo_path))
