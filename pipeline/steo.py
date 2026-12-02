"""EIA 단기 에너지 전망(STEO) 월별 표에서 항공유 전망을 읽어 판 입력 스냅숏으로 저장한다.

    python -m pipeline.steo --out model/data/

STEO는 미국 정부 저작물(퍼블릭 도메인). 키 없이 받는 공개 엑셀(STEO_m.xlsx)의 표 2(가격)에서
`JKTCUUS_$`(Jet Fuel, 정유사 재판매가, $/gal) 행을 읽는다. 시뮬레이터 판은 이 스냅숏으로 고정된다.
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import re
import urllib.request
from pathlib import Path

from openpyxl import load_workbook

from pipeline import USER_AGENT

STEO_URL = "https://www.eia.gov/outlooks/steo/xls/STEO_m.xlsx"
SNAPSHOT_MONTHS = (("2026-07", "2027-12"),)
_MONTHS = {m: i for i, m in enumerate(("January", "February", "March", "April", "May", "June", "July", "August",
                                         "September", "October", "November", "December"), 1)}


def _month_seq(start_yyyymm: int, n: int) -> list[str]:
    y, m = divmod(int(start_yyyymm), 100)
    out = []
    for _ in range(n):
        out.append(f"{y}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def parse_steo(xlsx: bytes, series: str = "JKTCUUS_$") -> dict:
    wb = load_workbook(io.BytesIO(xlsx), read_only=True, data_only=True)
    dates = list(wb["Dates"].iter_rows(min_row=1, max_row=8, values_only=True))
    start = next(r[3] for r in dates if r and isinstance(r[0], str) and r[0].startswith("Table Beginning Month"))
    done = next((r[3] for r in dates if r and isinstance(r[0], str) and r[0].startswith("Modeling and analysis completion")), None)
    rows = list(wb["2tab"].iter_rows(values_only=True))
    title = next((c for r in rows[:4] for c in r if isinstance(c, str) and "Short-Term Energy Outlook" in c), "")
    mt = re.search(r"Outlook\s*-\s*([A-Za-z]+)\s+(\d{4})", title)
    if not mt or mt.group(1) not in _MONTHS:
        raise ValueError("STEO 발표월을 찾지 못함")
    row = next((r for r in rows if r and r[0] == series), None)
    if row is None:
        raise ValueError(f"{series} 행을 찾지 못함")
    cells = list(row[2:])
    months = _month_seq(start, len(cells))
    values = {m: float(v) for m, v in zip(months, cells) if isinstance(v, (int, float)) and not isinstance(v, bool)}
    return {"release": f"{mt.group(2)}-{_MONTHS[mt.group(1)]:02d}",
            "completed": done.date().isoformat() if isinstance(done, dt.datetime) else None,
            "series": series, "unit": "$/gal", "values": values}


def write_snapshot(parsed: dict, out_dir: Path, retrieved: str) -> Path:
    lo, hi = SNAPSHOT_MONTHS[0]
    snap = {"source": STEO_URL, "retrieved": retrieved, "release": parsed["release"], "completed": parsed["completed"],
            "series": parsed["series"], "label": "Jet Fuel (정유사 재판매가), STEO 표 2", "unit": parsed["unit"],
            "values": {m: v for m, v in parsed["values"].items() if lo <= m <= hi}}
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"steo_{parsed['release']}.json"
    path.write_text(json.dumps(snap, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return path


def fetch_steo(opener=urllib.request.urlopen) -> bytes:
    req = urllib.request.Request(STEO_URL, headers={"User-Agent": USER_AGENT})
    with opener(req, timeout=60) as r:
        return r.read()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="STEO 항공유 전망 스냅숏")
    ap.add_argument("--out", default="model/data")
    args = ap.parse_args(argv)
    path = write_snapshot(parse_steo(fetch_steo()), Path(args.out), dt.date.today().isoformat())
    print(path.as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
