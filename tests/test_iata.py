# 테스트 자료는 모두 지어낸 숫자다(IATA·Platts 데이터를 저장소에 두지 않는다).
import io

import pytest

from pipeline import USER_AGENT
from pipeline.iata import IATA_URL, fetch_iata, iata_enabled, parse_iata_summary

FAKE = "<p>The global average jet fuel price</p><p>last week fell 3.3% compared to the week before to $111.11/bbl.</p>"


def test_url():
    assert IATA_URL == "https://www.iata.org/en/publications/economics/fuel-monitor/"


def test_disabled_unless_exactly_true():
    assert not iata_enabled({}) and not iata_enabled({"IATA_ENABLED": "1"}) and not iata_enabled({"IATA_ENABLED": "TRUE"})
    assert iata_enabled({"IATA_ENABLED": "true"})


def test_parse_fell_is_negative():
    assert parse_iata_summary(FAKE) == {"global_usd_bbl": 111.11, "wow_pct": -3.3}


def test_parse_rose_is_positive():
    assert parse_iata_summary(FAKE.replace("fell 3.3%", "rose 2.0%"))["wow_pct"] == 2.0


def test_parse_handles_nbsp_newlines_and_thousands():
    html = "<p>The global average jet fuel price\n</p>&nbsp;<p>last week rose&nbsp;10.5% compared to the week before to $1,234.50/bbl.</p>"
    assert parse_iata_summary(html) == {"global_usd_bbl": 1234.5, "wow_pct": 10.5}


def test_parse_raises_without_sentence():
    with pytest.raises(ValueError):
        parse_iata_summary("<p>no data</p>")


def test_fetch_iata_sends_user_agent():
    seen = {}

    def opener(req, timeout=60):
        seen["url"], seen["ua"] = req.full_url, req.get_header("User-agent")
        return io.BytesIO(FAKE.encode())

    assert fetch_iata(opener=opener) == FAKE
    assert seen == {"url": IATA_URL, "ua": USER_AGENT}
