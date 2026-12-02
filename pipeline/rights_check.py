"""데이터 권리 검사: python -m pipeline.rights_check site/public/data

공개 저장소·사이트에 올라가면 안 되는 자료를 막는다.
1. 파일 이름에 mops·platts·cme·ice_·fred가 들어간 파일(대소문자 무시)
2. JSON 어디든 'mops'가 들어간 키
3. IATA가 꺼져 있는데 iata.json이 있는 경우(사전 서면 동의 전)
"""
from __future__ import annotations

import json
import os
import sys
from collections.abc import Mapping
from pathlib import Path

from pipeline.iata import iata_enabled

FORBIDDEN_NAME_PARTS = ("mops", "platts", "cme", "ice_", "fred")


def _keys(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield f"{path}.{k}" if path else str(k), str(k)
            yield from _keys(v, f"{path}.{k}" if path else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _keys(v, f"{path}[{i}]")


def check_rights(data_dir: Path, environ: Mapping[str, str]) -> list[str]:
    data_dir = Path(data_dir)
    violations: list[str] = []
    for p in sorted(data_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(data_dir).as_posix()
        if any(part in p.name.lower() for part in FORBIDDEN_NAME_PARTS):
            violations.append(f"금지된 이름의 파일: {rel}")
        if p.suffix.lower() == ".json":
            try:
                obj = json.loads(p.read_text(encoding="utf-8"))
            except (ValueError, UnicodeDecodeError):
                violations.append(f"읽을 수 없는 JSON: {rel}")
                continue
            for where, key in _keys(obj):
                if "mops" in key.lower():
                    violations.append(f"MOPS 키 {key} ({rel}: {where})")
    if (data_dir / "iata.json").exists() and not iata_enabled(environ):
        violations.append("IATA가 꺼져 있는데 iata.json이 있음(사전 서면 동의 전 공개 금지)")
    return violations


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    data_dir = Path(args[0]) if args else Path("site/public/data")
    violations = check_rights(data_dir, os.environ)
    for v in violations:
        print(v)
    print("권리 검사 통과" if not violations else f"권리 검사 실패: {len(violations)}건")
    return 1 if violations else 0


if __name__ == "__main__":
    raise SystemExit(main())
