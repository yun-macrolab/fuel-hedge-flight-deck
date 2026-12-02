"""STEO 엑셀 파서. 엑셀은 테스트 안에서 지어낸 값으로 만든다."""
import datetime as dt
import io
import json

import pytest
from openpyxl import Workbook

from pipeline.steo import parse_steo, write_snapshot


def fake_steo_xlsx(series="JKTCUUS_$") -> bytes:
    wb = Workbook()
    d = wb.active; d.title = "Dates"
    d["A2"] = "Modeling and analysis completion - "; d["D2"] = dt.datetime(2026, 11, 5)
    d["A5"] = "Table Beginning Month--- "; d["D5"] = 202201
    t = wb.create_sheet("2tab")
    t["B2"] = "U.S. Energy Information Administration  |  Short-Term Energy Outlook  - November 2026"
    t["A7"] = "BREPUUS"; t["B7"] = "Brent Spot Average"
    t["A9"] = series; t["B9"] = "Jet Fuel"
    for i in range(72):
        t.cell(row=7, column=3 + i, value=80 + i)
        t.cell(row=9, column=3 + i, value=1 + i / 100)
    t.cell(row=9, column=3 + 5, value="NA")      # 숫자 아닌 칸은 건너뜀(2022-06)
    buf = io.BytesIO(); wb.save(buf)
    return buf.getvalue()


def test_parse_steo_reads_series_by_month():
    out = parse_steo(fake_steo_xlsx())
    assert out["release"] == "2026-11" and out["completed"] == "2026-11-05"
    assert out["series"] == "JKTCUUS_$" and out["unit"] == "$/gal"
    assert out["values"]["2022-01"] == pytest.approx(1.00)
    assert out["values"]["2027-12"] == pytest.approx(1.71)
    assert "2022-06" not in out["values"]


def test_parse_steo_missing_series_raises():
    with pytest.raises(ValueError):
        parse_steo(fake_steo_xlsx(series="OTHER"))


def test_snapshot_keeps_only_simulation_months(tmp_path):
    path = write_snapshot(parse_steo(fake_steo_xlsx()), tmp_path, retrieved="2026-12-03")
    assert path.name == "steo_2026-11.json"
    snap = json.loads(path.read_text(encoding="utf-8"))
    assert min(snap["values"]) == "2026-07" and max(snap["values"]) == "2027-12" and len(snap["values"]) == 18
    assert snap["retrieved"] == "2026-12-03" and snap["source"].startswith("https://www.eia.gov/outlooks/steo/")
