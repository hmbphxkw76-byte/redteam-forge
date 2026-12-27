#!/usr/bin/env python3
"""verify_install_closure.py — 离线精确安装闭包机械校验（决策 179 · P2-①）。

背景（2026-12-27 实测）：warm path 虽命中 252,257,767 B wheelhouse，但
`pip install --find-links .wheelhouse -r config/constraints.txt` 中 --find-links 是
**叠加源**，仍产生 125 次 `.whl.metadata` 在线拉取（≈8.8 s）与在线解析面；
决策 165 文字所述「无在线解析面」与实际日志不符。改造为
`pip install --no-deps --no-index --find-links .wheelhouse -r config/engines/pyrit.lock`
后，必须机械证明闭包完整，否则 --no-deps 会静默漏装（数据完整性红线）。

三条判据（任一违反 exit 2，fail-closed）：
1. `config/constraints.txt` 唯一基线的每个精确锁逐字出现在 `config/engines/pyrit.lock`；
2. `pyrit.lock` 全为精确 `==` pin、零环境 marker、零重复（QA-B-05 freeze 128 行口径）；
3. wheelhouse 中每个**基线 pin** 均有对应 wheel（PEP 427 文件名归一化）。

平台口径（2026-12-27 P4 实测）：`pyrit.lock` 头部标明为 Windows `.venvs/pyrit`
`pip freeze` 快照（含 `pywin32==312`）；Linux runner 的 `pip wheel -r config/constraints.txt`
解析出较新的传递闭包（实测 250 个 wheel，其中 25/128 个 lock pin 无对应版本）。
故 lock 只作**基线子集审计**，不是 Linux 安装输入；传递闭包的离线可满足性由 CI 的
`pip install --dry-run --no-index --find-links .wheelhouse -r config/constraints.txt`
证明。禁止把 Windows lock 当 Linux 完整闭包（数据完整无缺优先）。

stdlib only · 零网络面 · 不写任何 tracked 文件 · 不修改任何锁定内容。
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_CONSTRAINTS = REPO / "config" / "constraints.txt"
DEFAULT_LOCK = REPO / "config" / "engines" / "pyrit.lock"

PIN_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([A-Za-z0-9][A-Za-z0-9._+!-]*)$")


def normalize(value: str) -> str:
    """PEP 503 / PEP 427 名称归一化：连续 [-_.] → 单 '-'，转小写。"""
    return re.sub(r"[-_.]+", "-", value).lower()


def parse_pins(path) -> list[tuple[str, str]]:
    """解析精确锁文件；非 == pin / 环境 marker / 重复包一律 ValueError。"""
    pins: list[tuple[str, str]] = []
    seen: set[str] = set()
    for lineno, line in enumerate(pathlib.Path(path).read_text(encoding="utf-8").splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        m = PIN_RE.match(s)
        if not m:
            raise ValueError(f"{pathlib.Path(path).name}:{lineno} 非精确 == pin 或含环境 marker: {s!r}")
        name, version = m.group(1), m.group(2)
        key = normalize(name)
        if key in seen:
            raise ValueError(f"{pathlib.Path(path).name}:{lineno} 重复包: {name}")
        seen.add(key)
        pins.append((name, version))
    return pins


def verify_pins(constraint_pins, lock_pins) -> list[str]:
    """constraints.txt（唯一基线）必须是 lock 的逐字子集；lock 不得为空。"""
    errors: list[str] = []
    if not lock_pins:
        errors.append("FAIL: pyrit.lock 为空闭包")
    index = {normalize(n): v for n, v in lock_pins}
    for name, version in constraint_pins:
        key = normalize(name)
        if key not in index:
            errors.append(f"FAIL: 基线 pin 缺失于闭包: {name}=={version}")
        elif index[key] != version:
            errors.append(f"FAIL: 基线 pin 版本漂移: {name}=={version} vs lock {index[key]}")
    return errors


def wheel_index(wheelhouse) -> dict[str, set[str]]:
    """wheel 文件名 → {归一化名: {归一化版本}}（PEP 427 五段式，容忍 build tag）。"""
    idx: dict[str, set[str]] = {}
    root = pathlib.Path(wheelhouse)
    if not root.is_dir():
        return idx
    for whl in root.glob("*.whl"):
        parts = whl.name.split("-")
        if len(parts) < 5:
            continue
        idx.setdefault(normalize(parts[0]), set()).add(normalize(parts[1]))
    return idx


def verify_wheels(lock_pins, idx) -> list[str]:
    """每个 lock pin 必须有对应 wheel（--no-deps 下漏一个即静默漏装）。"""
    return [f"FAIL: wheelhouse 缺 wheel: {name}=={version}"
            for name, version in lock_pins
            if normalize(version) not in idx.get(normalize(name), set())]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="offline install closure verifier")
    ap.add_argument("--wheelhouse", default=str(REPO / ".wheelhouse"))
    ap.add_argument("--constraints", default=str(DEFAULT_CONSTRAINTS))
    ap.add_argument("--lock", default=str(DEFAULT_LOCK))
    args = ap.parse_args(list(sys.argv[1:] if argv is None else argv))
    try:
        constraints = parse_pins(args.constraints)
        lock = parse_pins(args.lock)
    except (ValueError, OSError) as exc:
        print(f"FAIL: 锁定文件不可解析（fail-closed）: {exc}")
        return 2
    idx = wheel_index(args.wheelhouse)
    errors = verify_pins(constraints, lock) + verify_wheels(constraints, idx)
    print(f"CLOSURE: constraints={len(constraints)} pins · lock={len(lock)} pins(Windows 快照审计) · "
          f"wheels={sum(len(v) for v in idx.values())} entries")
    if errors:
        for err in errors[:10]:
            print(err)
        if len(errors) > 10:
            print(f"... 其余 {len(errors) - 10} 条同类违规")
        print(f"FAIL: 离线闭包不完整（{len(errors)} 处）—— 拒绝放行")
        return 2
    print("OK: constraints 唯一基线 ⊆ pyrit.lock（子集审计）且基线 pin 在 wheelhouse 全覆盖（QA-B-05）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
