"""데이터 권리 검사

    python -m pipeline.rights_check site/public/data   # 배포 데이터 폴더
    python -m pipeline.rights_check --repo             # 저장소 전체(git ls-files), 커밋 전 훅·CI

공개 저장소·사이트에 올라가면 안 되는 자료를 막는다.
1. 파일 이름에 mops·platts·cme·ice_·fred가 들어간 파일(대소문자 무시)
2. JSON 어디든 'mops'가 들어간 키
3. IATA가 꺼져 있는데 iata.json이 있는 경우(사전 서면 동의 전)
저장소 전체 검사는 여기에 더해
4. 스프레드시트·바이너리 데이터 파일(.xlsx·.xls·.xlsm·.parquet) — 팀 모델 입력은 로컬 전용
5. CSV·TSV 머리줄에 mops가 들어간 열
도구 설정 JSON(package*.json, tsconfig*.json, .oxlintrc.json)과 코드·문서는 데이터가 아니므로 보지 않는다.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Iterable, Mapping
from pathlib import Path

from pipeline.iata import iata_enabled

FORBIDDEN_NAME_PARTS = ("mops", "platts", "cme", "ice_", "fred")
DATA_SUFFIXES = {".json", ".csv", ".tsv"}
BINARY_DATA_SUFFIXES = {".xlsx", ".xls", ".xlsm", ".parquet"}
TOOL_CONFIG_NAMES = {"package.json", "package-lock.json", ".oxlintrc.json"}


def _keys(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield f"{path}.{k}" if path else str(k), str(k)
            yield from _keys(v, f"{path}.{k}" if path else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _keys(v, f"{path}[{i}]")


def _check_data_file(p: Path, rel: str) -> list[str]:
    """데이터 파일 하나: 금지된 이름, 읽을 수 없는 JSON, JSON의 mops 키, CSV·TSV 머리줄의 mops."""
    out: list[str] = []
    if any(part in p.name.lower() for part in FORBIDDEN_NAME_PARTS):
        out.append(f"금지된 이름의 파일: {rel}")
    suffix = p.suffix.lower()
    if suffix == ".json":
        try:
            obj = json.loads(p.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError):
            return out + [f"읽을 수 없는 JSON: {rel}"]
        for where, key in _keys(obj):
            if "mops" in key.lower():
                out.append(f"MOPS 키 {key} ({rel}: {where})")
    elif suffix in (".csv", ".tsv"):
        try:
            head = p.read_text(encoding="utf-8-sig").splitlines()[:1]
        except UnicodeDecodeError:
            return out + [f"읽을 수 없는 CSV: {rel}"]
        if head and "mops" in head[0].lower():
            out.append(f"MOPS 열 ({rel}: {head[0][:80]})")
    return out


def check_rights(data_dir: Path, environ: Mapping[str, str]) -> list[str]:
    data_dir = Path(data_dir)
    violations: list[str] = []
    for p in sorted(data_dir.rglob("*")):
        if p.is_file():
            violations += _check_data_file(p, p.relative_to(data_dir).as_posix())
    if (data_dir / "iata.json").exists() and not iata_enabled(environ):
        violations.append("IATA가 꺼져 있는데 iata.json이 있음(사전 서면 동의 전 공개 금지)")
    return violations


def _is_tool_config(name: str) -> bool:
    return name in TOOL_CONFIG_NAMES or (name.startswith("tsconfig") and name.endswith(".json"))


def check_repo(root: Path, files: Iterable[str], environ: Mapping[str, str]) -> list[str]:
    """저장소에 올라갈 파일 목록(git ls-files) 전체를 검사한다."""
    root = Path(root)
    violations: list[str] = []
    for rel in sorted(files):
        p = root / rel
        name = p.name
        suffix = p.suffix.lower()
        if suffix in BINARY_DATA_SUFFIXES:
            violations.append(f"스프레드시트·바이너리 데이터 파일은 저장소에 두지 않음(로컬 전용): {rel}")
            continue
        if suffix not in DATA_SUFFIXES or _is_tool_config(name) or not p.is_file():
            continue
        violations += _check_data_file(p, rel)
        if name == "iata.json" and not iata_enabled(environ):
            violations.append(f"IATA가 꺼져 있는데 iata.json이 있음(사전 서면 동의 전 공개 금지): {rel}")
    return violations


def _tracked_files(root: Path) -> list[str]:
    out = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files"], cwd=root, capture_output=True, check=True).stdout
    return [f for f in out.decode("utf-8").splitlines() if f]


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ["--repo"]:
        root = Path(args[1]) if len(args) > 1 else Path(".")
        violations = check_repo(root, _tracked_files(root), os.environ)
    else:
        data_dir = Path(args[0]) if args else Path("site/public/data")
        violations = check_rights(data_dir, os.environ)
    for v in violations:
        print(v)
    print("권리 검사 통과" if not violations else f"권리 검사 실패: {len(violations)}건")
    return 1 if violations else 0


if __name__ == "__main__":
    raise SystemExit(main())
