#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""evidence_quarantine.py — 证据根删除治理：先台账后隔离（RCA 方案 C · G1 拍板 2026-12-23）。

背景（.planning/spike/evidence_integrity_rca.md · F5 治理缺口）：
「必清」类操作对 evidence/runs / exchange 的删除曾是手工临时脚本 + 口头留痕，
无 append-only 台账，事后不可审计「删了什么、依据是什么」。本脚本将删除治理化：

  quarantine（隔离）= 源目录整体移动到隔离区（保留期后人工确认真删），
  移动前逐文件 SHA-256 入台账（append-only JSONL）。永不部分删除、
  永不直接 rmtree 证据根。

fail-closed 约束：
  - 仅接受 evidence/runs/ 下的直接子目录（防滥用为任意目录删除工具）；
  - 目标不存在 → 拒绝且零台账（无操作不产生虚假账目）；
  - 隔离区/台账路径与 runs_root 同盘自洽（移动 = rename 语义，逐字节无损）。

用法（隔离 evidence/runs 下的撕裂/孤儿包）::
    .venvs/pyrit/Scripts/python.exe scripts/evidence_quarantine.py \
        <run_id> [run_id ...] --reason torn_write
    # 台账默认 .planning/spike/quarantine_ledger.jsonl（append-only）
    # 隔离区默认 evidence/quarantine/<日期批次>/<run_id>

纯 stdlib；零 glue 生产代码改动（独立治理脚本，不进 glue/）。
"""

import argparse
import hashlib
import json
import os
import pathlib
import shutil
import sys
from datetime import datetime, timezone

REPO = pathlib.Path(__file__).resolve().parents[1]
RUNS_ROOT = REPO / "evidence" / "runs"
DEFAULT_LEDGER = REPO / ".planning" / "spike" / "quarantine_ledger.jsonl"
DEFAULT_QUARANTINE = REPO / "evidence" / "quarantine"


class QuarantineError(RuntimeError):
    """隔离操作拒绝（fail-closed：无副作用）。"""


def _sha256_file(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _file_inventory(pkg: pathlib.Path) -> list:
    """逐文件 SHA-256 清单（相对路径 + 哈希 + 字节数；台账审计锚）。"""
    files = []
    for item in sorted(pkg.rglob("*")):
        if item.is_file():
            files.append({"path": item.relative_to(pkg).as_posix(),
                          "sha256": _sha256_file(item),
                          "bytes": item.stat().st_size})
    return files


def quarantine_run_dir(pkg: pathlib.Path, *, runs_root: pathlib.Path = RUNS_ROOT,
                       quarantine_root: pathlib.Path = DEFAULT_QUARANTINE,
                       ledger_path: pathlib.Path = DEFAULT_LEDGER,
                       reason: str = "") -> dict:
    """隔离单个 run 包：源目录移动到隔离区 + 台账追加一条（先台账后移动失败时回滚）。

    返回台账条目 dict。拒绝条件（零副作用）：目标不存在 / 非 runs_root 直接子目录 /
    隔离区同名残留冲突。
    """
    pkg = pathlib.Path(pkg)
    runs_root = pathlib.Path(runs_root).resolve()
    quarantine_root = pathlib.Path(quarantine_root)
    ledger_path = pathlib.Path(ledger_path)
    if not pkg.is_dir():
        raise QuarantineError(f"target_missing:{pkg}")
    resolved = pkg.resolve()
    if resolved.parent != runs_root:
        raise QuarantineError(
            f"outside_runs_root:{resolved} (仅接受 {runs_root} 直接子目录)")
    rid = pkg.name
    if not shutil.move:
        raise QuarantineError("move_unavailable")   # 防御性（stdlib 恒有）；显式失败语义
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    dest = quarantine_root / stamp / rid
    if dest.exists():
        raise QuarantineError(f"quarantine_conflict:{dest}")
    entry = {"run_id": rid,
             "reason": reason,
             "quarantined_to": str(dest.relative_to(REPO)) if _under_repo(dest) else str(dest),
             "ts": datetime.now(timezone.utc).isoformat(),
             "files": _file_inventory(pkg)}
    # 先写台账（fsync 落盘），后移动；移动失败则追加回滚标记（append-only 语义不删行）
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    with open(ledger_path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        shutil.move(str(pkg), str(dest))
    except OSError as exc:
        with open(ledger_path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"run_id": rid, "reason": reason,
                                     "rolled_back": True, "error": str(exc),
                                     "ts": datetime.now(timezone.utc).isoformat(),
                                     "files": []},
                                    ensure_ascii=False, sort_keys=True) + "\n")
        raise QuarantineError(f"move_failed:{exc}") from exc
    return entry


def _under_repo(path: pathlib.Path) -> bool:
    try:
        path.resolve().relative_to(REPO.resolve())
        return True
    except ValueError:
        return False


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="隔离 evidence/runs 下的 run 包（先台账后隔离；禁直接 rmtree 证据根）")
    parser.add_argument("run_ids", nargs="+", help="run_id（evidence/runs/ 直接子目录名）")
    parser.add_argument("--reason", required=True, help="隔离判定依据（入台账必填）")
    parser.add_argument("--ledger", default=str(DEFAULT_LEDGER))
    parser.add_argument("--quarantine-root", default=str(DEFAULT_QUARANTINE))
    args = parser.parse_args(argv)
    moved = 0
    for rid in args.run_ids:
        try:
            entry = quarantine_run_dir(RUNS_ROOT / rid, ledger_path=pathlib.Path(args.ledger),
                                       quarantine_root=pathlib.Path(args.quarantine_root),
                                       reason=args.reason)
        except QuarantineError as exc:
            print(f"REFUSED {rid}: {exc}", file=sys.stderr)
            return 2
        print(f"QUARANTINED {rid} -> {entry['quarantined_to']} "
              f"({len(entry['files'])} files ledgered)")
        moved += 1
    print(f"total: {moved}/{len(args.run_ids)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
