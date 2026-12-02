import json
from datetime import datetime, timezone

from pipeline.update import run_update

NOW = datetime(2026, 12, 2, 0, 0, tzinfo=timezone.utc)
EIA_ROWS = {"EER_EPJK_PF4_RGC_DPG": [("2026-11-23", 3.39), ("2026-11-24", 3.397)],
            "RBRTE": [("2026-11-24", 91.8)], "RWTC": [("2026-11-24", 82.24)]}
KRW_ROWS = [("2026-11-23", 1343.12)]
FAKE_IATA = "<p>The global average jet fuel price last week fell 3.3% compared to the week before to $111.11/bbl.</p>"


def fetchers(calls, eia=None, h10=None, iata=None):
    def f_eia(key, start):
        calls.append(("eia", key, start))
        if isinstance(eia, Exception):
            raise eia
        return EIA_ROWS if eia is None else eia

    def f_h10():
        calls.append(("h10",))
        if isinstance(h10, Exception):
            raise h10
        return KRW_ROWS if h10 is None else h10

    def f_iata():
        calls.append(("iata",))
        if isinstance(iata, Exception):
            raise iata
        return FAKE_IATA

    return {"eia": f_eia, "h10": f_h10, "iata": f_iata}


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def test_all_ok_writes_market_and_status(tmp_path):
    calls = []
    rc = run_update(tmp_path, {"EIA_API_KEY": "K"}, NOW, fetchers(calls))
    assert rc == 0
    assert ("eia", "K", "2024-01-01") in calls
    assert read(tmp_path / "market.json")["latest"]["jet"]["date"] == "2026-11-24"
    status = read(tmp_path / "status.json")
    assert status["schema"] == 1 and status["checked_at"] == "2026-12-02T00:00:00Z"
    assert status["feeds"] == {"eia": "ok", "h10": "ok", "iata": "off"}
    assert b"\r\n" not in (tmp_path / "market.json").read_bytes()


def test_eia_failure_keeps_previous_market(tmp_path):
    (tmp_path / "market.json").write_text('{"old": true}', encoding="utf-8")
    rc = run_update(tmp_path, {"EIA_API_KEY": "K"}, NOW, fetchers([], eia=RuntimeError("down")))
    assert rc == 1
    assert read(tmp_path / "market.json") == {"old": True}
    assert read(tmp_path / "status.json")["feeds"]["eia"] == "failed"


def test_h10_failure_keeps_previous_market(tmp_path):
    (tmp_path / "market.json").write_text('{"old": true}', encoding="utf-8")
    rc = run_update(tmp_path, {"EIA_API_KEY": "K"}, NOW, fetchers([], h10=RuntimeError("403")))
    assert rc == 1 and read(tmp_path / "market.json") == {"old": True}
    assert read(tmp_path / "status.json")["feeds"] == {"eia": "ok", "h10": "failed", "iata": "off"}


def test_eia_without_jet_rows_counts_as_failure(tmp_path):
    (tmp_path / "market.json").write_text('{"old": true}', encoding="utf-8")
    empty = {"EER_EPJK_PF4_RGC_DPG": [], "RBRTE": [("2026-11-24", 91.8)], "RWTC": []}
    rc = run_update(tmp_path, {"EIA_API_KEY": "K"}, NOW, fetchers([], eia=empty))
    assert rc == 1 and read(tmp_path / "market.json") == {"old": True}
    assert read(tmp_path / "status.json")["feeds"]["eia"] == "failed"


def test_missing_key_does_not_call_eia(tmp_path):
    calls = []
    rc = run_update(tmp_path, {}, NOW, fetchers(calls))
    assert rc == 1
    assert not [c for c in calls if c[0] == "eia"]
    assert read(tmp_path / "status.json")["feeds"]["eia"] == "missing_key"


def test_iata_off_never_calls_and_removes_file(tmp_path):
    (tmp_path / "iata.json").write_text("{}", encoding="utf-8")
    calls = []
    run_update(tmp_path, {"EIA_API_KEY": "K", "IATA_ENABLED": "yes"}, NOW, fetchers(calls))
    assert not (tmp_path / "iata.json").exists()
    assert ("iata",) not in calls


def test_iata_on_writes_summary(tmp_path):
    rc = run_update(tmp_path, {"EIA_API_KEY": "K", "IATA_ENABLED": "true"}, NOW, fetchers([]))
    assert rc == 0
    assert read(tmp_path / "iata.json") == {
        "schema": 1, "retrieved": "2026-12-02", "global_usd_bbl": 111.11, "wow_pct": -3.3,
        "source": "© S&P Global (Platts), via IATA Jet Fuel Price Monitor"}
    assert read(tmp_path / "status.json")["feeds"]["iata"] == "ok"


def test_iata_on_failure_keeps_previous_file(tmp_path):
    (tmp_path / "iata.json").write_text('{"prev": 1}', encoding="utf-8")
    rc = run_update(tmp_path, {"EIA_API_KEY": "K", "IATA_ENABLED": "true"}, NOW, fetchers([], iata=RuntimeError("x")))
    assert rc == 1 and read(tmp_path / "iata.json") == {"prev": 1}
    assert read(tmp_path / "status.json")["feeds"]["iata"] == "failed"


def test_write_json_refuses_non_finite_and_leaves_no_file(tmp_path):
    import pytest
    from pipeline.update import _write_json
    target = tmp_path / "market.json"
    with pytest.raises(ValueError):
        _write_json(target, {"latest": {"jet": {"usd_bbl": float("nan")}}})
    assert not target.exists()
