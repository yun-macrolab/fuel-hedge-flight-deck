import json
import subprocess
import sys

from pipeline.rights_check import check_rights


def write(p, obj):
    p.write_text(json.dumps(obj), encoding="utf-8")


def test_clean_dir_passes(tmp_path):
    write(tmp_path / "market.json", {"latest": {"jet": {"usd_bbl": 1}}})
    write(tmp_path / "status.json", {"feeds": {}})
    assert check_rights(tmp_path, {}) == []


def test_mops_filename_fails(tmp_path):
    write(tmp_path / "MOPS_monthly.json", {})
    assert any("MOPS_monthly.json" in v for v in check_rights(tmp_path, {}))


def test_other_forbidden_filenames_fail(tmp_path):
    for name in ("platts.csv", "cme_settle.json", "ice_brent.json", "fred_dgs.csv"):
        (tmp_path / name).write_text("{}", encoding="utf-8")
    assert len([v for v in check_rights(tmp_path, {}) if v.startswith("금지된 이름")]) == 4


def test_unreadable_json_is_a_violation(tmp_path):
    (tmp_path / "market.json").write_text("not json", encoding="utf-8")
    assert check_rights(tmp_path, {}) == ["읽을 수 없는 JSON: market.json"]


def test_mops_key_inside_json_fails(tmp_path):
    write(tmp_path / "x.json", {"a": [{"b": {"MOPS_avg": 1}}]})
    assert any("MOPS_avg" in v for v in check_rights(tmp_path, {}))


def test_iata_file_while_disabled_fails(tmp_path):
    write(tmp_path / "iata.json", {"global_usd_bbl": 1})
    assert any("iata.json" in v for v in check_rights(tmp_path, {"IATA_ENABLED": "false"}))


def test_iata_file_while_enabled_passes(tmp_path):
    write(tmp_path / "iata.json", {"global_usd_bbl": 1})
    assert check_rights(tmp_path, {"IATA_ENABLED": "true"}) == []


def test_cli_exit_codes(tmp_path):
    write(tmp_path / "market.json", {})
    ok = subprocess.run([sys.executable, "-m", "pipeline.rights_check", str(tmp_path)], capture_output=True)
    assert ok.returncode == 0
    write(tmp_path / "mops.json", {})
    bad = subprocess.run([sys.executable, "-m", "pipeline.rights_check", str(tmp_path)], capture_output=True)
    assert bad.returncode == 1
