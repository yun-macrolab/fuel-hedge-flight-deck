"""시뮬레이터 판 만들기(모델 가정을 바꿀 때만 실행해 새 판으로 커밋).

    python -m pipeline.build_sim --version v1.0 --out site/public/data/sim/v1 [--n-paths 20000] [--seed 20261202]
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

from model.grid import build


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="시뮬레이터 격자 판 계산")
    ap.add_argument("--version", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n-paths", type=int, default=20_000)
    ap.add_argument("--seed", type=int, default=20261202)
    args = ap.parse_args(argv)
    t0 = time.perf_counter()
    build(args.version, Path(args.out), args.n_paths, args.seed)
    print(f"판 {args.version} → {args.out} ({time.perf_counter() - t0:.0f}초)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
