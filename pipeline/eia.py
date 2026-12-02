"""EIA API v2 현물가 수집기.

출처: U.S. Energy Information Administration(퍼블릭 도메인, 출처 표기). API 키는 무료 발급.
"""
from __future__ import annotations

import json
import math
import urllib.parse
import urllib.request

EIA_URL = "https://api.eia.gov/v2/petroleum/pri/spt/data/"
SERIES: dict[str, str] = {"jet": "EER_EPJK_PF4_RGC_DPG", "brent": "RBRTE", "wti": "RWTC"}


def build_eia_url(series_ids: list[str], api_key: str, start: str, offset: int = 0, length: int = 5000) -> str:
    params: list[tuple[str, str]] = [
        ("api_key", api_key),
        ("frequency", "daily"),
        ("data[0]", "value"),
        *[("facets[series][]", s) for s in series_ids],
        ("start", start),
        ("sort[0][column]", "period"),
        ("sort[0][direction]", "asc"),
        ("offset", str(offset)),
        ("length", str(length)),
    ]
    return EIA_URL + "?" + urllib.parse.urlencode(params)


def _to_float(v: object) -> float | None:
    if v is None or isinstance(v, bool):
        return None
    try:
        x = float(v)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None  # 'NaN'·'Infinity' 문자열도 float()는 받아 준다


def parse_eia(payload: dict) -> dict[str, list[tuple[str, float]]]:
    out: dict[str, list[tuple[str, float]]] = {}
    for row in payload.get("response", {}).get("data", []):
        sid = row.get("series")
        if not isinstance(sid, str):
            continue
        rows = out.setdefault(sid, [])
        value = _to_float(row.get("value"))
        period = row.get("period")
        if value is not None and isinstance(period, str):
            rows.append((period, value))
    return {sid: sorted(rows) for sid, rows in out.items()}


def fetch_eia(api_key: str, start: str, opener=urllib.request.urlopen,
              series_ids: list[str] | None = None, length: int = 5000) -> dict[str, list[tuple[str, float]]]:
    ids = list(series_ids) if series_ids is not None else list(SERIES.values())
    merged: dict[str, list[tuple[str, float]]] = {sid: [] for sid in ids}
    offset = 0
    while True:
        with opener(build_eia_url(ids, api_key, start, offset=offset, length=length), timeout=60) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        data = payload.get("response", {}).get("data", [])
        for sid, rows in parse_eia(payload).items():
            merged.setdefault(sid, []).extend(rows)
        offset += len(data)
        total = int(payload.get("response", {}).get("total", 0) or 0)
        if not data or offset >= total:
            break
    return {sid: sorted(set(rows)) for sid, rows in merged.items()}
