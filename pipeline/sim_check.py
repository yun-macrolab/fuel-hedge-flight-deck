"""시뮬레이터 판 검증(스키마·상식 검사): python -m pipeline.sim_check site/public/data/sim/v1"""
from __future__ import annotations

import json
import sys
from pathlib import Path

MONEY_TOL = 0.3     # 억원: 다섯 값이 각각 소수 1자리로 반올림돼 생기는 최대 오차(0.25) + 여유
PREM_TOL = 0.15     # 억원: A안 프리미엄 수량 비례 검사(① 없음)의 반올림 허용


def _load(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return e


def check_sim(d: Path) -> list[str]:
    d = Path(d); v: list[str] = []
    man = _load(d / "manifest.json")
    if isinstance(man, Exception) or not isinstance(man, dict) or man.get("schema") != 1:
        return [f"manifest.json을 읽을 수 없거나 schema가 1이 아님: {d}"]
    for k in ("version", "n_paths", "axes", "defaults", "thresholds", "strategies", "scenarios", "inputs", "conditions"):
        if k not in man:
            v.append(f"manifest에 {k} 없음")
    if v:
        return v
    n = man["n_paths"]; ids = [s["id"] for s in man["strategies"]]
    meta = {s["id"]: s for s in man["strategies"]}
    for sc in man["scenarios"]:
        obj = _load(d / sc["file"])
        if isinstance(obj, Exception) or not isinstance(obj, dict) or obj.get("schema") != 1:
            v.append(f"{sc['file']}: 읽을 수 없거나 schema가 1이 아님"); continue
        edges, res = obj.get("edges", []), obj.get("results", {})
        if len(edges) != 41 or any(b <= a for a, b in zip(edges, edges[1:])):
            v.append(f"{sc['file']}: edges는 오름차순 41개여야 함")
        for sid in ids:
            if sid not in res:
                v.append(f"{sc['file']}: 전략 {sid} 없음")
        none = res.get("none")
        for sid, r in res.items():
            where = f"{sc['file']} {sid}"
            h = r.get("hist", [])
            if len(h) != 40 or sum(h) != n:
                v.append(f"{where}: hist는 40칸·합 {n}이어야 함(지금 {len(h)}칸·합 {sum(h)})")
            if not (r["p5"] <= r["p50"] <= r["p95"] <= r["p99"]):
                v.append(f"{where}: 분위 순서가 어긋남")
            ex = r["exceed"]
            if not (ex["500"] >= ex["1000"] >= ex["1500"]):
                v.append(f"{where}: 초과확률이 임계치에 따라 줄지 않음")
            if none is not None and abs(r["mean"] - (none["mean"] - r["receipt_mean"] + r["put_pay_mean"] + r["premium"])) > MONEY_TOL:
                v.append(f"{where}: 평균 = 무헤지 − 수취 + 풋지급 + 프리미엄 항등식이 어긋남")
        # A안(① 없음) 프리미엄은 수량 배율에 비례
        groups: dict = {}
        for sid, m in meta.items():
            if m["structure"] == "A" and m["r1"] == 0 and sid in res:
                groups.setdefault(m["alpha"], []).append((m["q_mult"], res[sid]["premium"]))
        for alpha, items in groups.items():
            base = next((p for q, p in items if q == 1.0), None)
            for q, p in items:
                if base is not None and abs(p - q * base) > PREM_TOL:
                    v.append(f"{sc['file']}: A안 α{alpha} 프리미엄이 수량 {q}배에 비례하지 않음")
    dflt = man["defaults"]
    sc0 = dflt["scenario"]
    if not any(s["vol"] == sc0["vol"] and s["jump"] == sc0["jump"] and s["premium"] == sc0["premium"] for s in man["scenarios"]):
        v.append("defaults.scenario가 scenarios에 없음")
    a, b = dflt["A"], dflt["B"]
    want = [f"A-q{a['q_mult']:.1f}-a{a['alpha']:.2f}-r{a['r1']:.1f}",
            f"B-q{b['q_mult']:.1f}-p{b['put'][0] // 10000}-{b['put'][1] // 10000}-r{b['r1']:.1f}"]
    for sid in want:
        if sid not in meta:
            v.append(f"기본 전략 {sid}가 strategies에 없음")
    if dflt["threshold"] not in man["thresholds"]:
        v.append("defaults.threshold가 thresholds에 없음")
    return v


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    d = Path(args[0]) if args else Path("site/public/data/sim/v1")
    v = check_sim(d)
    for x in v:
        print(x)
    print("시뮬레이터 판 검사 통과" if not v else f"시뮬레이터 판 검사 실패: {len(v)}건")
    return 1 if v else 0


if __name__ == "__main__":
    raise SystemExit(main())
