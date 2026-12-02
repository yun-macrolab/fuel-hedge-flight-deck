import io
from pathlib import Path

import pytest

from pipeline import USER_AGENT
from pipeline.h10 import H10_CODE, fetch_h10_krw, h10_url, parse_h10_krw

FIXTURE = Path(__file__).parent / "fixtures" / "h10_sample.csv"


def test_code_and_url():
    assert H10_CODE == "RXI_N.B.KO"
    u = h10_url(30)
    assert u.startswith("https://www.federalreserve.gov/datadownload/Output.aspx?rel=H10&series=60f32914ab61dfab590e0e470153e3ae")
    assert "lastobs=30" in u and "filetype=csv" in u and "layout=seriescolumn" in u


def test_parse_h10_krw_reads_column_and_skips_nd():
    rows = parse_h10_krw(FIXTURE.read_text(encoding="utf-8"))
    assert rows == [("2026-11-20", 1342.41), ("2026-11-23", 1343.12)]


def test_parse_h10_krw_accepts_bom():
    rows = parse_h10_krw("﻿" + FIXTURE.read_text(encoding="utf-8"))
    assert rows[-1] == ("2026-11-23", 1343.12)


def test_parse_h10_krw_raises_when_column_missing():
    with pytest.raises(ValueError, match="RXI_N.B.KO"):
        parse_h10_krw('"Time Period","RXI_N.B.JA"\n2026-11-20,150.1\n')


def test_fetch_h10_krw_uses_opener():
    def opener(req, timeout=60):
        assert "lastobs=5" in req.full_url
        return io.BytesIO(FIXTURE.read_bytes())

    assert fetch_h10_krw(5, opener=opener) == [("2026-11-20", 1342.41), ("2026-11-23", 1343.12)]


def test_fetch_h10_krw_sends_project_user_agent():
    # 연준 서버는 Python 기본 User-Agent에 403을 돌려준다(2026-12-02 확인)
    seen = {}

    def opener(req, timeout=60):
        seen["ua"] = req.get_header("User-agent")
        return io.BytesIO(FIXTURE.read_bytes())

    fetch_h10_krw(5, opener=opener)
    assert seen["ua"] == USER_AGENT == "fuel-hedge-flight-deck/0.1"


def test_parse_h10_krw_skips_non_finite_values():
    text = FIXTURE.read_text(encoding="utf-8").replace("1342.4100", "NaN").replace("1343.1200", "inf")
    assert parse_h10_krw(text) == []
