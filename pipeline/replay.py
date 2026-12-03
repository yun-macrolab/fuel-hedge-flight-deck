"""2026년 분기 재현(블랙박스): 공개 사실만으로 연료비 · 유류할증료 수입 추정 · 남는 갭, "A안이었다면" 수취 범위.

    python -m pipeline.replay                    # 고정 스냅숏으로 site/public/data/replay_2026.json 만들기
    python -m pipeline.replay --refresh-inputs   # market.json(EIA)과 연준 H.10을 다시 읽어 스냅숏을 새로 찍은 뒤 만들기
    python -m pipeline.replay --check            # 다시 만들어 파일과 같은지 확인(CI)

원자료(model/data): dart_fuel_2026.json(DART 항공유 매입액), pax_2026.json(항공정보포털 여객), surcharge_notices.csv
(제주항공 할증료 공지), replay_inputs.json(EIA 걸프연안 월평균·H.10 월평균 스냅숏), params_v4c.json(발권 코호트 가중·Term Sheet).
가정 기반 재현이지 실제 손익이 아니다.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections.abc import Mapping, Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "model" / "data"
OUT_PATH = ROOT / "site" / "public" / "data" / "replay_2026.json"
QUARTERS = {"1Q26": ["2026-01", "2026-02", "2026-03"], "2Q26": ["2026-04", "2026-05", "2026-06"], "3Q26": ["2026-07", "2026-08", "2026-09"]}
PREMIUMS = (0, 20, 40)
TRADE_MONTH = "2025-12"


def _prev(m: str, k: int = 1) -> str:
    y, mo = int(m[:4]), int(m[5:7]) - k
    while mo < 1:
        y, mo = y - 1, mo + 12
    return f"{y}-{mo:02d}"


def _quarter_of(m: str) -> str | None:
    return next((q for q, ms in QUARTERS.items() if m in ms), None)


def quarters_from_dart(dart: Mapping) -> dict[str, int]:
    """누적 공시 → 분기: 2Q = H1 − 1Q, 3Q = 9M − H1."""
    return {"1Q26": int(dart["1Q"]), "2Q26": int(dart["H1"]) - int(dart["1Q"]), "3Q26": int(dart["9M"]) - int(dart["H1"])}


def monthly_revenue(pax: Mapping, notices: Mapping, fx: Mapping, weights: Sequence[float], legs: str = "dep") -> dict[str, float]:
    """탑승월 m 할증료 수입(원) = Σₖ wₖ × [Σ구간 여객 × 발권월(m−k) USD × FX(m) + 국내선 여객 × 발권월(m−k) 공급가액].
    legs="dep": 한국 출발 여객만(하한). legs="both": 한국 도착 여객도 한국 출발 금액(한국에서 산 왕복표의 귀국편, 상한).
    거리구간 미분류 여객은 넣지 않는다."""
    out = {}
    for m, p in pax.items():
        if m not in fx:
            continue
        total = 0.0
        for k, w in enumerate(weights):
            n = notices.get(_prev(m, k))
            if n is None:
                break
            zones = p["zones"] if legs == "dep" else [d + a for d, a in zip(p["zones"], p.get("zones_arr", [0] * 6))]
            intl = sum(z * u for z, u in zip(zones, n["zone_usd"])) * fx[m]
            dom = (p.get("domestic") or 0) * n["dom_krw_net"]
            total += w * (intl + dom)
        else:
            out[m] = total
    return out


def a_receipts(usgc: Mapping[str, float], fx: Mapping[str, float], gap: Mapping, alpha: float = 1.20) -> tuple[dict, dict]:
    """Term Sheet A안을 2026년에 적용한 가정의 수취(억원): 체결 2025-12-30, 선도 = 2025-12 걸프연안 월평균 평탄.
    관찰월 2026-01..08 ↔ 탑승월 +1, 수량 탑승 4~6월 q_peak·그 외 q_base, 아시아 프리미엄 p를 관찰 가격에 더함."""
    forward = usgc[TRADE_MONTH]
    baseline = forward * fx[TRADE_MONTH]
    k1 = min(alpha * baseline, gap["safe_krw"])
    k2 = min(k1 + gap["width_krw"], gap["safe_krw"])
    rec = {str(p): {q: 0.0 for q in QUARTERS} for p in PREMIUMS}
    for o in [f"2026-{m:02d}" for m in range(1, 9)]:
        board = _prev(o, -1)
        q = _quarter_of(board)
        if q is None or o not in usgc or o not in fx:
            continue
        qty = gap["q_peak"] if int(board[5:7]) in gap["peak_months"] else gap["q_base"]
        for p in PREMIUMS:
            krw = (usgc[o] + p) * fx[o]
            rec[str(p)][q] += min(max(krw - k1, 0.0), k2 - k1) * qty / 1e8
    strikes = {"forward_usd_bbl": round(forward, 2), "fx_trade": round(fx[TRADE_MONTH], 2), "K1": round(k1), "K2": round(k2), "alpha": alpha}
    return {p: {q: round(v, 1) for q, v in d.items()} for p, d in rec.items()}, strikes


def _mean_map(m: Mapping) -> dict[str, float]:
    return {k: v["mean"] for k, v in m.items() if v.get("mean") is not None}


def replay_from(dart: Mapping, pax: Mapping, notices: Mapping, inputs: Mapping, weights: Sequence[float], gap: Mapping) -> dict:
    fx_m = _mean_map(inputs["fx"])
    usgc_m = _mean_map(inputs["usgc"])
    rev = monthly_revenue(pax, notices, fx_m, weights)
    rev_hi = monthly_revenue(pax, notices, fx_m, weights, legs="both")
    fuel_q = quarters_from_dart(dart)
    rec, strikes = a_receipts(usgc_m, fx_m, gap) if TRADE_MONTH in usgc_m and TRADE_MONTH in fx_m else ({}, {})
    quarters = []
    for q, ms in QUARTERS.items():
        obs = [(inputs["fx"][m]["mean"], inputs["fx"][m].get("obs", 1)) for m in ms if m in inputs["fx"] and inputs["fx"][m].get("mean")]
        fx_q = sum(v * n for v, n in obs) / sum(n for _, n in obs) if obs else None
        fuel_krw = fuel_q[q] * 1000 * fx_q / 1e8 if fx_q else None
        lo = sum(rev[m] for m in ms) / 1e8 if all(m in rev for m in ms) else None
        hi = sum(rev_hi[m] for m in ms) / 1e8 if all(m in rev_hi for m in ms) else None
        both = fuel_krw is not None and lo is not None and hi is not None
        quarters.append({"quarter": q, "fuel_usd_k": fuel_q[q], "fx_q": round(fx_q, 2) if fx_q else None,
                         "fuel_krw": round(fuel_krw, 1) if fuel_krw is not None else None,
                         "surcharge_lo": round(lo, 1) if lo is not None else None, "surcharge_hi": round(hi, 1) if hi is not None else None,
                         "gap_lo": round(fuel_krw - hi, 1) if both else None, "gap_hi": round(fuel_krw - lo, 1) if both else None,
                         "a_receipt": {p: rec[p][q] for p in rec} if rec else None})
    unclassified = sum(p.get("unclassified", 0) + p.get("unclassified_arr", 0) for m, p in pax.items() if m <= "2026-09")
    assumptions = [
        "가정 기반 재현이지 실제 손익 아님.",
        "연료비: 제주항공 별도 기준 항공유 매입액(DART 누적 공시를 분기로 나눔: 2Q = 반기 − 1Q, 3Q = 9M − 반기)을 연준 H.10 분기 평균 환율로 원화 환산. 4분기는 공시 전이라 1~3분기만.",
        f"할증료 수입 추정: 탑승월 여객 × 발권월 공지 금액. 발권 코호트 가중 {'/'.join(f'{w:.2f}' for w in weights)}(같은 달~4개월 전 발권, 팀 조사 D). "
        "국내선은 여객 × 공급가액(부가세 제외), 국제선은 6구간 USD × 그 달 H.10 환율.",
        "국제선 할증료는 항공권의 출발지 기준이라 한국에서 산 왕복표는 귀국편도 한국 출발 금액을 낸다. 여객 통계로는 한국 도착 여객 중 "
        "한국에서 산 표와 해외에서 산 표를 나눌 수 없어 범위로 보인다: 하한 = 한국 출발 여객만, 상한 = 한국 도착 여객도 한국 출발 금액(시뮬레이터와 같은 기준). "
        "남는 갭은 그 반대(상한 수입이면 갭 하한).",
        f"거리구간을 정할 수 없는 노선의 국제선 여객 {unclassified:,}명(1~9월, 출발·도착 합)은 넣지 않았다.",
        "실제 여객 수를 쓰므로 수요 반응(할증료가 오르면 여객이 줄어드는 효과)은 이미 반영돼 있다.",
    ]
    if strikes:
        assumptions.append(
            f"A안이었다면(추정): Term Sheet A안 조건을 2026년에 적용했다고 가정. 체결 2025-12-30, 선도 = 2025-12 걸프연안 월평균 ${strikes['forward_usd_bbl']}/bbl 평탄, "
            f"환율 {strikes['fx_trade']:,}원 → K1 {strikes['K1']:,}원/bbl, K2 {strikes['K2']:,}원/bbl. 관찰월 1~8월 걸프연안 월평균 + 아시아 프리미엄(+$0/+$20/+$40)로 정산, "
            "탑승 4~6월 15만·그 외 9만 bbl. 1분기는 탑승 2~3월 두 달만. 프리미엄(선지급 비용)은 빼지 않은 수취액.")
    sources = [
        {"label": "DART 제주항공 2026 1분기보고서", "url": f"{dart['url']}{dart['filings'].get('1Q', '')}"},
        {"label": "DART 제주항공 2026 반기보고서", "url": f"{dart['url']}{dart['filings'].get('H1', '')}"},
        {"label": "DART 제주항공 2026 3분기보고서", "url": f"{dart['url']}{dart['filings'].get('9M', '')}"},
        {"label": "항공정보포털 운송 통계", "url": "https://www.airportal.go.kr/stats/transport/dailyRoute.do"},
        {"label": "제주항공 유류할증료 공지", "url": "https://www.jejuair.net/ko/customerServiceCenter/noticeDetail.do"},
        {"label": "EIA 걸프연안 항공유 현물", "url": "https://www.eia.gov/dnav/pet/hist/EER_EPJK_PF4_RGC_DPGD.htm"},
        {"label": "연준 H.10 원/달러", "url": "https://www.federalreserve.gov/releases/h10/"},
    ]
    return {"schema": 1, "quarters": quarters, "strikes": strikes, "assumptions": assumptions, "sources": sources,
            "monthly_surcharge_krw": {m: [round(v / 1e8, 1), round(rev_hi[m] / 1e8, 1)] for m, v in sorted(rev.items()) if m in rev_hi}}


def _notices(csv_path: Path) -> dict:
    with open(csv_path, encoding="utf-8") as f:
        return {r["issue_month"]: {"zone_usd": [int(r[f"zone{z}_usd"]) for z in range(1, 7)], "dom_krw_net": int(r["dom_krw_net"])}
                for r in csv.DictReader(f)}


def build_replay(root: Path = ROOT) -> dict:
    root = Path(root); data = root / "model" / "data"
    read = lambda p: json.loads(p.read_text(encoding="utf-8"))
    params = read(root / "model" / "params_v4c.json")
    return replay_from(dart=read(data / "dart_fuel_2026.json"), pax=read(data / "pax_2026.json")["months"],
                       notices=_notices(data / "surcharge_notices.csv"), inputs=read(data / "replay_inputs.json"),
                       weights=tuple(params["weights"]), gap=params["gap"])


def _monthly(points, months) -> dict:
    out = {}
    for m in months:
        vals = [float(v) for d, v in points if str(d).startswith(m)]
        out[m] = {"mean": sum(vals) / len(vals) if vals else None, "obs": len(vals)}
    return out


def refresh_inputs(root: Path = ROOT, opener=None) -> Path:
    """EIA 걸프연안 월평균(market.json)과 H.10 월평균(연준 다운로드)을 스냅숏으로."""
    from pipeline.h10 import fetch_h10_krw
    root = Path(root)
    market = json.loads((root / "site" / "public" / "data" / "market.json").read_text(encoding="utf-8"))
    usgc_months = [TRADE_MONTH] + [f"2026-{m:02d}" for m in range(1, 12)]
    fx_months = [TRADE_MONTH] + [f"2026-{m:02d}" for m in range(1, 10)]
    fx_rows = fetch_h10_krw(900, opener) if opener else fetch_h10_krw(900)
    snap = {"usgc": _monthly(market["series"]["jet_usd_bbl"], usgc_months), "fx": _monthly(fx_rows, fx_months),
            "sources": {"usgc": "EIA EER_EPJK_PF4_RGC_DPG 일별의 월평균($/bbl)", "fx": "연준 H.10 RXI_N.B.KO 일별의 월평균(원/달러)"}}
    path = root / "model" / "data" / "replay_inputs.json"
    path.write_text(json.dumps(snap, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return path


def _dump(obj: dict) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="2026 분기 재현")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--refresh-inputs", action="store_true")
    ap.add_argument("--out", default=str(OUT_PATH))
    args = ap.parse_args(argv)
    if args.refresh_inputs:
        print("스냅숏:", refresh_inputs().as_posix())
    text = _dump(build_replay())
    out = Path(args.out)
    if args.check:
        same = out.exists() and out.read_text(encoding="utf-8") == text
        print("재현 자료 검사 통과" if same else f"재현 자료가 원자료와 다름: {out} (python -m pipeline.replay로 다시 만들 것)")
        return 0 if same else 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    print(out.as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
