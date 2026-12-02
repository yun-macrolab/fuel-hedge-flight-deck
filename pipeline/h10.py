"""연준 H.10(Foreign Exchange Rates) 원/달러 파서.

출처: Federal Reserve Board, H.10 — Data Download Program(키 불필요). 값이 없는 날은 'ND'.
FRED는 약관상 저장·보관이 막혀 있어 쓰지 않는다.
"""
from __future__ import annotations

import csv
import io
import math
import urllib.request

from pipeline import USER_AGENT

H10_CODE = "RXI_N.B.KO"
_DDP = ("https://www.federalreserve.gov/datadownload/Output.aspx?rel=H10"
        "&series=60f32914ab61dfab590e0e470153e3ae&lastobs={lastobs}&from=&to="
        "&filetype=csv&label=include&layout=seriescolumn")


def h10_url(lastobs: int) -> str:
    return _DDP.format(lastobs=int(lastobs))


def parse_h10_krw(csv_text: str) -> list[tuple[str, float]]:
    rows = list(csv.reader(io.StringIO(csv_text.lstrip("﻿"))))
    header_idx = next((i for i, r in enumerate(rows) if r and r[0].strip() == "Time Period"), None)
    if header_idx is None or H10_CODE not in [c.strip() for c in rows[header_idx]]:
        raise ValueError(f"{H10_CODE} not found")
    col = [c.strip() for c in rows[header_idx]].index(H10_CODE)
    out: list[tuple[str, float]] = []
    for r in rows[header_idx + 1:]:
        if len(r) <= col:
            continue
        raw = r[col].strip()
        if not raw or raw == "ND":
            continue
        try:
            x = float(raw)
        except ValueError:
            continue
        if math.isfinite(x):
            out.append((r[0].strip(), x))
    return sorted(out)


def fetch_h10_krw(lastobs: int = 900, opener=urllib.request.urlopen) -> list[tuple[str, float]]:
    req = urllib.request.Request(h10_url(lastobs), headers={"User-Agent": USER_AGENT})
    with opener(req, timeout=60) as resp:
        return parse_h10_krw(resp.read().decode("utf-8-sig"))
