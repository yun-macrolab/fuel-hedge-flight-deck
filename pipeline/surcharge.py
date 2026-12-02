"""제주항공 유류할증료 공지 스냅숏(model/data/surcharge_notices.csv) → 단계 자료(site/public/data/surcharge.json).

    python -m pipeline.surcharge            # 만들기
    python -m pipeline.surcharge --check    # 다시 만들어 파일과 같은지 확인(CI)

새 공지(매월 중순, 다음 달 발권분)가 나오면 CSV에 한 줄을 더하고 다시 만든다. 단계는 한국 출발 6구간 금액이
팀 단계표(model/params_v4c.json의 jeju_table_known, 공지·보도로 확인된 단계)와 정확히 맞는 행으로 정한다.
맞는 행이 없으면(새 단계·오타) 조용히 넘어가지 않고 실패한다.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections.abc import Mapping
from pathlib import Path

from model.public import params_to_team_dict

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "model" / "data" / "surcharge_notices.csv"
OUT_PATH = ROOT / "site" / "public" / "data" / "surcharge.json"
PARAMS_PATH = ROOT / "model" / "params_v4c.json"
RULE = {"start_cents": 150, "step_cents": 10, "max_stage": 33, "cap_usd_bbl": 197.4, "window": "전전월 16일~전월 15일"}


def stage_of(zone_usd, table: Mapping[int, tuple]) -> int:
    """6구간 금액이 모두 맞는 단계(단계표의 None 칸은 비교하지 않음)."""
    amounts = [float(x) for x in zone_usd]
    for st in sorted(table):
        row = table[st]
        if all(t is None or float(t) == a for t, a in zip(row, amounts)):
            return int(st)
    raise ValueError(f"한국 출발 금액이 알려진 단계표와 맞지 않음: {[int(a) if a.is_integer() else a for a in amounts]}")


def build_surcharge(csv_path: Path, params: Mapping) -> dict:
    table = params_to_team_dict(params)["jeju_table_known"]
    months = []
    with open(csv_path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            zone = [int(r[f"zone{z}_usd"]) for z in range(1, 7)]
            try:
                st = stage_of(zone, table)
            except ValueError as e:
                raise ValueError(f"{r['issue_month']} {e}") from None
            months.append({"month": r["issue_month"], "stage": st, "zone_usd": zone, "dom_krw_net": int(r["dom_krw_net"]),
                           "notice": r["notice_intl"], "notice_dom": r["notice_dom"]})
    months.sort(key=lambda m: m["month"])
    return {"schema": 1, "months": months, "latest": months[-1]["month"], "rule": RULE,
            "sources": ["제주항공 유류할증료 공지(발권월별, 한국 출발 6구간 USD·국내선 KRW)",
                        "단계 규칙: 싱가포르 항공유(MOPS) 월평균 150¢/gal부터 10¢마다 1단계, 최대 33단계"]}


def _dump(obj: dict) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="유류할증료 단계 자료")
    ap.add_argument("--check", action="store_true", help="다시 만들어 파일과 같은지만 확인")
    ap.add_argument("--csv", default=str(CSV_PATH))
    ap.add_argument("--out", default=str(OUT_PATH))
    args = ap.parse_args(argv)
    params = json.loads(PARAMS_PATH.read_text(encoding="utf-8"))
    text = _dump(build_surcharge(Path(args.csv), params))
    out = Path(args.out)
    if args.check:
        same = out.exists() and out.read_text(encoding="utf-8") == text
        print("할증료 자료 검사 통과" if same else f"할증료 자료가 CSV와 다름: {out} (python -m pipeline.surcharge로 다시 만들 것)")
        return 0 if same else 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    print(out.as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
