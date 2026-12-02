import os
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


# --- 저장소 전체 검사(스펙: 커밋 전·CI에서 data/와 저장소) ---
from pathlib import Path

from pipeline.rights_check import check_repo

REPO = Path(__file__).resolve().parents[1]


def make(root, rel, text="{}"):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return rel


def test_repo_mode_flags_spreadsheets_anywhere(tmp_path):
    files = [make(tmp_path, "model/v4_inputs.xlsx", "x"), make(tmp_path, "tests/fixtures/a.parquet", "x")]
    v = check_repo(tmp_path, files, {})
    assert any("model/v4_inputs.xlsx" in s for s in v) and any("a.parquet" in s for s in v)


def test_repo_mode_flags_mops_csv_header_and_names(tmp_path):
    files = [make(tmp_path, "tests/fixtures/prices.csv", "date,MOPS_jet\n2026-01-02,1\n"),
             make(tmp_path, "model/cme_settle.json")]
    v = check_repo(tmp_path, files, {})
    assert any("prices.csv" in s for s in v) and any("cme_settle.json" in s for s in v)


def test_repo_mode_flags_mops_key_and_iata_json_anywhere(tmp_path):
    files = [make(tmp_path, "model/out.json", json.dumps({"inputs": {"mops_avg": 1}})),
             make(tmp_path, "tests/fixtures/iata.json")]
    v = check_repo(tmp_path, files, {})
    assert any("mops_avg" in s for s in v) and any("iata.json" in s for s in v)
    assert not any("iata.json" in s for s in check_repo(tmp_path, files[1:], {"IATA_ENABLED": "true"}))


def test_repo_mode_ignores_tool_config_and_code(tmp_path):
    files = [make(tmp_path, "site/tsconfig.app.json", '{ /* jsonc */ "a": 1 }'),
             make(tmp_path, "site/package-lock.json"), make(tmp_path, "site/.oxlintrc.json", "{"),
             make(tmp_path, "pipeline/rights_check.py", "FORBIDDEN = ('mops',)"),
             make(tmp_path, "site/src/components/PriceChart.tsx", "x")]
    assert check_repo(tmp_path, files, {}) == []


def test_repo_mode_passes_on_this_repository():
    files = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True, text=True, check=True).stdout.split()
    assert check_repo(REPO, files, os.environ) == []  # 저장소 실제 IATA 스위치(CI는 vars.IATA_ENABLED)를 따른다


def test_cli_repo_flag_exit_code():
    r = subprocess.run([sys.executable, "-m", "pipeline.rights_check", "--repo"], cwd=REPO, capture_output=True)
    assert r.returncode == 0
