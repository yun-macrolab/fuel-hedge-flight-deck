"""유류할증료 공지 스냅숏 → 단계 자료."""
import json
from pathlib import Path

import pytest

from model.public import params_to_team_dict
from pipeline.surcharge import CSV_PATH, build_surcharge, main, stage_of

ROOT = Path(__file__).resolve().parents[1]
PARAMS = json.loads((ROOT / "model" / "params_v4c.json").read_text(encoding="utf-8"))
TABLE = params_to_team_dict(PARAMS)["jeju_table_known"]


def test_stage_of_matches_known_rows():
    assert stage_of([11, 14, 17, 20, 22, 25], TABLE) == 7
    assert stage_of([52, 66, 80, 95, 107, 126], TABLE) == 33
    assert stage_of([40, 51, 61, 73, 82, 95], TABLE) == 25


def test_unknown_amounts_fail_loudly():
    with pytest.raises(ValueError, match="26"):
        stage_of([11, 14, 17, 20, 22, 26], TABLE)


def test_build_from_repo_csv():
    out = build_surcharge(CSV_PATH, PARAMS)
    months = {m["month"]: m for m in out["months"]}
    assert len(months) == 16 and min(months) == "2025-09" and max(months) == "2026-12"
    assert months["2026-05"]["stage"] == 33 and months["2026-12"]["stage"] == 25 and months["2026-04"]["stage"] == 18
    assert out["latest"] == "2026-12" and out["rule"]["cap_usd_bbl"] == 197.4 and out["rule"]["max_stage"] == 33
    assert all(m["notice"].startswith("https://www.jejuair.net/") for m in out["months"])
    assert months["2026-12"]["zone_usd"] == [40, 51, 61, 73, 82, 95] and months["2026-12"]["dom_krw_net"] == 23000


def test_check_detects_stale_json(tmp_path):
    out = tmp_path / "surcharge.json"
    assert main(["--out", str(out)]) == 0
    assert main(["--check", "--out", str(out)]) == 0
    obj = json.loads(out.read_text(encoding="utf-8"))
    obj["months"][0]["stage"] += 1
    out.write_text(json.dumps(obj), encoding="utf-8")
    assert main(["--check", "--out", str(out)]) == 1
