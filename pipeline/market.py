"""EIA·H.10 원자료로 화면용 시세 묶음(market.json)을 만든다."""
from __future__ import annotations

from pipeline.eia import SERIES
from pipeline.h10 import H10_CODE

GAL_PER_BBL = 42
LITERS_PER_GAL = 3.785411784

Rows = list[tuple[str, float]]


def _last(rows: Rows) -> tuple[str, float] | None:
    return rows[-1] if rows else None


def _last_on_or_before(rows: Rows, day: str) -> tuple[str, float] | None:
    hit = None
    for d, v in rows:
        if d <= day:
            hit = (d, v)
    return hit


def build_market(eia: dict[str, Rows], krw: Rows, generated_at: str, chart_start: str = "2024-01-01") -> dict:
    jet = sorted(eia.get(SERIES["jet"], []))
    brent = sorted(eia.get(SERIES["brent"], []))
    wti = sorted(eia.get(SERIES["wti"], []))
    krw = sorted(krw)

    latest: dict[str, dict | None] = {}
    j = _last(jet)
    latest["jet"] = None if j is None else {
        "date": j[0], "usd_gal": round(j[1], 3), "cents_gal": round(j[1] * 100, 3),
        "usd_bbl": round(j[1] * GAL_PER_BBL, 3)}
    b = _last(brent)
    latest["brent"] = None if b is None else {"date": b[0], "usd_bbl": round(b[1], 3)}
    w = _last(wti)
    latest["wti"] = None if w is None else {"date": w[0], "usd_bbl": round(w[1], 3)}

    brent_by_day = dict(brent)
    common = [d for d, _ in jet if d in brent_by_day]
    if common:
        day = common[-1]
        latest["crack"] = {"date": day, "usd_bbl": round(dict(jet)[day] * GAL_PER_BBL - brent_by_day[day], 3)}
    else:
        latest["crack"] = None

    k = _last(krw)
    latest["usdkrw"] = None if k is None else {"date": k[0], "krw": round(k[1], 3)}
    fx = _last_on_or_before(krw, j[0]) if j is not None else None
    latest["jet_krw_liter"] = None if (j is None or fx is None) else {
        "date": j[0], "fx_date": fx[0], "krw_per_liter": round(j[1] * fx[1] / LITERS_PER_GAL, 1)}

    retrieved = generated_at[:10]
    return {
        "schema": 1,
        "generated_at": generated_at,
        "latest": latest,
        "series": {
            "jet_usd_bbl": [[d, round(v * GAL_PER_BBL, 3)] for d, v in jet if d >= chart_start],
            "brent_usd_bbl": [[d, round(v, 3)] for d, v in brent if d >= chart_start],
        },
        "sources": [
            {"name": "U.S. Energy Information Administration", "ids": [SERIES["jet"], SERIES["brent"], SERIES["wti"]],
             "retrieved": retrieved},
            {"name": "Federal Reserve Board, H.10", "ids": [H10_CODE], "retrieved": retrieved},
        ],
    }
