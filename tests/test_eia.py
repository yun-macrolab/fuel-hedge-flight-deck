import io
import json

from pipeline.eia import SERIES, build_eia_url, fetch_eia, parse_eia

PAYLOAD = {"response": {"total": 5, "data": [
    {"period": "2026-11-24", "series": "EER_EPJK_PF4_RGC_DPG", "value": "3.397"},
    {"period": "2026-11-23", "series": "EER_EPJK_PF4_RGC_DPG", "value": "3.39"},
    {"period": "2026-11-24", "series": "RBRTE", "value": "91.8"},
    {"period": "2026-11-23", "series": "RBRTE", "value": "91.2"},
    {"period": "2026-11-24", "series": "RWTC", "value": None}]}}


def test_series_ids():
    assert SERIES == {"jet": "EER_EPJK_PF4_RGC_DPG", "brent": "RBRTE", "wti": "RWTC"}


def test_build_eia_url_contains_series_key_and_start():
    u = build_eia_url(["EER_EPJK_PF4_RGC_DPG", "RBRTE"], "K", "2024-01-01")
    assert u.startswith("https://api.eia.gov/v2/petroleum/pri/spt/data/?")
    assert "api_key=K" in u and "start=2024-01-01" in u and "frequency=daily" in u
    assert "EER_EPJK_PF4_RGC_DPG" in u and "RBRTE" in u


def test_parse_eia_groups_sorts_and_skips_non_numeric():
    assert parse_eia(PAYLOAD) == {
        "EER_EPJK_PF4_RGC_DPG": [("2026-11-23", 3.39), ("2026-11-24", 3.397)],
        "RBRTE": [("2026-11-23", 91.2), ("2026-11-24", 91.8)],
        "RWTC": []}


def test_parse_eia_skips_na_and_empty_strings():
    payload = {"response": {"data": [
        {"period": "2026-11-24", "series": "RBRTE", "value": "NA"},
        {"period": "2026-11-23", "series": "RBRTE", "value": ""},
        {"period": "2026-11-22", "series": "RBRTE", "value": "90"}]}}
    assert parse_eia(payload) == {"RBRTE": [("2026-11-22", 90.0)]}


def test_fetch_eia_follows_offset_until_total():
    # 가짜 opener: total=3, 한 번에 2행씩(length=2로 호출) → 두 번 호출되고 3행이 합쳐진다
    pages = [{"response": {"total": 3, "data": [
                {"period": "2026-11-21", "series": "RBRTE", "value": "90.1"},
                {"period": "2026-11-23", "series": "RBRTE", "value": "91.2"}]}},
             {"response": {"total": 3, "data": [
                {"period": "2026-11-24", "series": "RBRTE", "value": "91.8"}]}}]
    calls = []

    def opener(url, timeout=60):
        calls.append(url)
        return io.BytesIO(json.dumps(pages[len(calls) - 1]).encode())

    rows = fetch_eia("K", "2026-11-01", opener=opener, series_ids=["RBRTE"], length=2)
    assert len(calls) == 2 and "offset=2" in calls[1]
    assert rows["RBRTE"] == [("2026-11-21", 90.1), ("2026-11-23", 91.2), ("2026-11-24", 91.8)]


def test_fetch_eia_returns_empty_list_for_requested_series_missing_from_response():
    def opener(url, timeout=60):
        return io.BytesIO(json.dumps({"response": {"total": 0, "data": []}}).encode())

    assert fetch_eia("K", "2026-11-01", opener=opener) == {
        "EER_EPJK_PF4_RGC_DPG": [], "RBRTE": [], "RWTC": []}


def test_parse_eia_skips_non_finite_values():
    payload = {"response": {"data": [
        {"period": "2026-11-24", "series": "RBRTE", "value": "NaN"},
        {"period": "2026-11-23", "series": "RBRTE", "value": "Infinity"},
        {"period": "2026-11-22", "series": "RBRTE", "value": "-inf"},
        {"period": "2026-11-21", "series": "RBRTE", "value": "90"}]}}
    assert parse_eia(payload) == {"RBRTE": [("2026-11-21", 90.0)]}
