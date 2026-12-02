"""시세 갱신 실행기: python -m pipeline.update --out site/public/data

EIA·H.10이 모두 성공해야 market.json을 새로 쓰고, 실패하면 직전 파일을 둔다.
IATA는 IATA_ENABLED가 정확히 "true"일 때만 접속하고, 꺼져 있으면 iata.json을 지운다.
status.json은 매번 쓴다. 켜진 피드 중 하나라도 실패하면 종료코드 1.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Callable, Mapping
from datetime import datetime, timezone
from pathlib import Path

from pipeline.eia import SERIES, fetch_eia
from pipeline.h10 import fetch_h10_krw
from pipeline.iata import fetch_iata, iata_enabled, parse_iata_summary
from pipeline.market import build_market

EIA_START = "2024-01-01"
IATA_SOURCE = "© S&P Global (Platts), via IATA Jet Fuel Price Monitor"


def _write_json(path: Path, obj: object) -> None:
    # NaN·Infinity는 브라우저가 못 읽는 JSON이 된다. 문자열을 먼저 만들어, 실패하면 파일을 건드리지 않는다
    text = json.dumps(obj, ensure_ascii=False, indent=1, allow_nan=False) + "\n"
    path.write_bytes(text.encode("utf-8"))


def _iso(now: datetime) -> str:
    return now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_update(out_dir: Path, environ: Mapping[str, str], now: datetime,
               fetchers: dict[str, Callable] | None = None) -> int:
    f = {"eia": fetch_eia, "h10": fetch_h10_krw, "iata": fetch_iata}
    f.update(fetchers or {})
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    feeds: dict[str, str] = {}

    eia_rows = None
    key = environ.get("EIA_API_KEY", "")
    if not key:
        feeds["eia"] = "missing_key"
    else:
        try:
            eia_rows = f["eia"](key, EIA_START)
            feeds["eia"] = "ok" if eia_rows.get(SERIES["jet"]) else "failed"
        except Exception as e:  # noqa: BLE001 — 어떤 실패든 직전 자료를 지킨다
            print(f"EIA 수집 실패: {e}", file=sys.stderr)
            feeds["eia"] = "failed"

    krw_rows = None
    try:
        krw_rows = f["h10"]()
        feeds["h10"] = "ok" if krw_rows else "failed"
    except Exception as e:  # noqa: BLE001
        print(f"H.10 수집 실패: {e}", file=sys.stderr)
        feeds["h10"] = "failed"

    if feeds["eia"] == "ok" and feeds["h10"] == "ok":
        _write_json(out_dir / "market.json", build_market(eia_rows, krw_rows, _iso(now)))

    iata_path = out_dir / "iata.json"
    if not iata_enabled(environ):
        feeds["iata"] = "off"
        if iata_path.exists():
            iata_path.unlink()
    else:
        try:
            summary = parse_iata_summary(f["iata"]())
            _write_json(iata_path, {"schema": 1, "retrieved": _iso(now)[:10], **summary, "source": IATA_SOURCE})
            feeds["iata"] = "ok"
        except Exception as e:  # noqa: BLE001
            print(f"IATA 수집 실패: {e}", file=sys.stderr)
            feeds["iata"] = "failed"

    _write_json(out_dir / "status.json", {"schema": 1, "checked_at": _iso(now), "feeds": feeds})
    return 1 if any(v in ("failed", "missing_key") for v in feeds.values()) else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="시세 갱신")
    ap.add_argument("--out", default="site/public/data")
    args = ap.parse_args(argv)
    return run_update(Path(args.out), os.environ, datetime.now(timezone.utc))


if __name__ == "__main__":
    raise SystemExit(main())
