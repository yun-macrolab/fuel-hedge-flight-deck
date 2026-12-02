"""IATA Jet Fuel Price Monitor 요약 파서 — 기본 꺼짐.

IATA 사이트 약관상 다른 웹사이트에서 쓰려면 IATA의 사전 서면 동의가 필요하고,
데이터 저작권은 S&P Global(Platts)에 있다. 저장소 변수 IATA_ENABLED가 정확히
"true"일 때만 접속·저장한다(동의를 받은 뒤 켠다). 지역별 표는 이미지라 읽지 않고,
본문의 '전 세계 평균' 한 문장만 읽는다.
"""
from __future__ import annotations

import html as html_lib
import re
import urllib.request
from collections.abc import Mapping

from pipeline import USER_AGENT

IATA_URL = "https://www.iata.org/en/publications/economics/fuel-monitor/"

_SENTENCE = re.compile(
    r"global average jet fuel price\s+last week\s+(fell|rose)\s+([\d.]+)%\s+compared to the week before\s+to\s+\$([\d,]+(?:\.\d+)?)/bbl",
    re.IGNORECASE)


def iata_enabled(environ: Mapping[str, str]) -> bool:
    return environ.get("IATA_ENABLED", "") == "true"


def _text(page: str) -> str:
    no_tags = re.sub(r"<[^>]+>", " ", page)
    return re.sub(r"\s+", " ", html_lib.unescape(no_tags).replace("\xa0", " "))


def parse_iata_summary(page: str) -> dict:
    m = _SENTENCE.search(_text(page))
    if not m:
        raise ValueError("IATA global average sentence not found")
    pct = float(m.group(2))
    return {"global_usd_bbl": float(m.group(3).replace(",", "")),
            "wow_pct": -pct if m.group(1).lower() == "fell" else pct}


def fetch_iata(opener=urllib.request.urlopen) -> str:
    req = urllib.request.Request(IATA_URL, headers={"User-Agent": USER_AGENT})
    with opener(req, timeout=60) as resp:
        return resp.read().decode("utf-8", errors="replace")
