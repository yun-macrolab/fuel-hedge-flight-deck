from pipeline.market import build_market

EIA = {"EER_EPJK_PF4_RGC_DPG": [("2026-11-23", 3.39), ("2026-11-24", 3.397)],
       "RBRTE": [("2026-11-23", 91.2), ("2026-11-24", 91.8)], "RWTC": [("2026-11-24", 82.24)]}
KRW = [("2026-11-20", 1342.41), ("2026-11-23", 1343.12)]


def test_latest_values_and_units():
    m = build_market(EIA, KRW, "2026-12-02T00:00:00Z")
    assert m["schema"] == 1 and m["generated_at"] == "2026-12-02T00:00:00Z"
    assert m["latest"]["jet"] == {"date": "2026-11-24", "usd_gal": 3.397, "cents_gal": 339.7, "usd_bbl": 142.674}
    assert m["latest"]["brent"] == {"date": "2026-11-24", "usd_bbl": 91.8}
    assert m["latest"]["wti"] == {"date": "2026-11-24", "usd_bbl": 82.24}
    assert m["latest"]["crack"] == {"date": "2026-11-24", "usd_bbl": 50.874}
    assert m["latest"]["usdkrw"] == {"date": "2026-11-23", "krw": 1343.12}


def test_krw_forward_fill_uses_last_on_or_before_jet_date():
    m = build_market(EIA, KRW, "2026-12-02T00:00:00Z")
    assert m["latest"]["jet_krw_liter"] == {"date": "2026-11-24", "fx_date": "2026-11-23", "krw_per_liter": 1205.3}


def test_crack_uses_latest_common_date():
    eia = dict(EIA, RBRTE=[("2026-11-23", 91.2)])
    assert build_market(eia, KRW, "x")["latest"]["crack"] == {"date": "2026-11-23", "usd_bbl": round(3.39 * 42 - 91.2, 3)}


def test_crack_null_when_no_common_date():
    eia = dict(EIA, RBRTE=[("2026-11-20", 90.0)])
    eia["EER_EPJK_PF4_RGC_DPG"] = [("2026-11-24", 3.397)]
    assert build_market(eia, KRW, "x")["latest"]["crack"] is None


def test_empty_series_gives_null_latest():
    assert build_market(dict(EIA, RWTC=[]), KRW, "x")["latest"]["wti"] is None


def test_krw_liter_null_without_fx_on_or_before_jet_date():
    m = build_market(EIA, [("2026-11-25", 1340.0)], "x")
    assert m["latest"]["jet_krw_liter"] is None


def test_series_start_and_sources():
    eia = dict(EIA, RBRTE=[("2023-12-29", 77.0)] + EIA["RBRTE"])
    m = build_market(eia, KRW, "2026-12-02T00:00:00Z")
    assert m["series"]["jet_usd_bbl"] == [["2026-11-23", 142.38], ["2026-11-24", 142.674]]
    assert m["series"]["brent_usd_bbl"] == [["2026-11-23", 91.2], ["2026-11-24", 91.8]]
    assert m["sources"] == [
        {"name": "U.S. Energy Information Administration", "ids": ["EER_EPJK_PF4_RGC_DPG", "RBRTE", "RWTC"], "retrieved": "2026-12-02"},
        {"name": "Federal Reserve Board, H.10", "ids": ["RXI_N.B.KO"], "retrieved": "2026-12-02"}]
