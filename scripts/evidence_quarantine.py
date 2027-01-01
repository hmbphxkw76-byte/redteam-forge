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
import re
import shutil
import sys
from datetime import datetime, timezone

REPO = pathlib.Path(__file__).resolve().parents[1]
RUNS_ROOT = REPO / "evidence" / "runs"
EXCHANGE_ROOT = REPO / "exchange"
DEFAULT_LEDGER = REPO / ".planning" / "spike" / "quarantine_ledger.jsonl"
DEFAULT_QUARANTINE = REPO / "evidence" / "quarantine"

# P0-3b（2027-01-01）：孤儿判定仅认 run-id 形态目录名（与 glue/run.py RUN_ID_RE
# 同口径），非 run-id 形态目录一律跳过并显式上报，不静默移动。
RUN_ID_RE = re.compile(r"\d{8}T\d{6}Z-[0-9a-z]{6}\Z")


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
    return _quarantine_dir(pkg, source_root=pathlib.Path(runs_root).resolve(),
                           quarantine_root=quarantine_root,
                           ledger_path=ledger_path, reason=reason,
                           id_field="run_id")


def _quarantine_dir(pkg, *, source_root, quarantine_root, ledger_path,
                    reason: str, id_field: str) -> dict:
    """隔离移动核心（先台账后移动，失败回滚留痕）；run 包与 exchange 孤儿共用。"""
    pkg = pathlib.Path(pkg)
    source_root = pathlib.Path(source_root).resolve()
    quarantine_root = pathlib.Path(quarantine_root)
    ledger_path = pathlib.Path(ledger_path)
    if not pkg.is_dir():
        raise QuarantineError(f"target_missing:{pkg}")
    resolved = pkg.resolve()
    if resolved.parent != source_root:
        raise QuarantineError(
            f"outside_source_root:{resolved} (仅接受 {source_root} 直接子目录)")
    rid = pkg.name
    if not shutil.move:
        raise QuarantineError("move_unavailable")   # 防御性（stdlib 恒有）；显式失败语义
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    dest = quarantine_root / stamp / rid
    if dest.exists():
        raise QuarantineError(f"quarantine_conflict:{dest}")
    entry = {id_field: rid,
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
            handle.write(json.dumps({id_field: rid, "reason": reason,
                                     "rolled_back": True, "error": str(exc),
                                     "ts": datetime.now(timezone.utc).isoformat(),
                                     "files": []},
                                    ensure_ascii=False, sort_keys=True) + "\n")
        raise QuarantineError(f"move_failed:{exc}") from exc
    return entry


def find_exchange_orphans(*, exchange_root=None, runs_root=None) -> dict:
    """P0-3b：exchange 下无对应 evidence/runs/<run_id> 的撕裂孤儿目录。

    返回 {"orphans": [...], "skipped": [{"name", "why"}]}；skipped 收录非 run-id
    形态目录（显式上报，不移动）与非目录项汇总计数。"""
    exchange_root = pathlib.Path(exchange_root or EXCHANGE_ROOT)
    runs_root = pathlib.Path(runs_root or RUNS_ROOT)
    orphans, skipped, other = [], [], 0
    if not exchange_root.exists():
        return {"orphans": orphans, "skipped": skipped, "other_entries": other}
    for path in sorted(exchange_root.iterdir()):
        if not path.is_dir():
            other += 1                    # .full_suite.lock / *.events.jsonl 等
            continue
        if not RUN_ID_RE.match(path.name):
            skipped.append({"name": path.name, "why": "not_run_id_shaped"})
            continue
        if not (runs_root / path.name).is_dir():
            orphans.append(path)
    return {"orphans": orphans, "skipped": skipped, "other_entries": other}


def quarantine_exchange_orphans(*, reason: str, exchange_root=None,
                                runs_root=None,
                                quarantine_root: pathlib.Path = DEFAULT_QUARANTINE,
                                ledger_path: pathlib.Path = DEFAULT_LEDGER,
                                dry_run: bool = False) -> dict:
    """P0-3b：撕裂 exchange 孤儿 → 台账 + 隔离（与 run 包同一 append-only 口径）。
    exchange 孤儿无 manifest/证据链可锚定，台账 reason 必填（fail-closed）。"""
    scan = find_exchange_orphans(exchange_root=exchange_root, runs_root=runs_root)
    source_root = pathlib.Path(exchange_root or EXCHANGE_ROOT).resolve()
    entries = []
    if not dry_run:
        for pkg in scan["orphans"]:
            entries.append(_quarantine_dir(pkg, source_root=source_root,
                                           quarantine_root=quarantine_root,
                                           ledger_path=ledger_path,
                                           reason=reason, id_field="exchange_dir"))
    return {"scanned": scan, "entries": entries, "dry_run": dry_run}


def _under_repo(path: pathlib.Path) -> bool:
    try:
        path.resolve().relative_to(REPO.resolve())
        return True
    except ValueError:
        return False


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="隔离 evidence/runs 下的 run 包与 exchange 撕裂孤儿（先台账后隔离；禁直接 rmtree 证据根）")
    parser.add_argument("run_ids", nargs="*", help="run_id（evidence/runs/ 直接子目录名）")
    parser.add_argument("--exchange-orphans", action="store_true",
                        help="P0-3b：扫描 exchange 撕裂孤儿并整批隔离（替代逐 run_id 传参）")
    parser.add_argument("--dry-run", action="store_true",
                        help="仅扫描列出孤儿（零移动零台账；与 --exchange-orphans 连用）")
    parser.add_argument("--reason", required=True, help="隔离判定依据（入台账必填）")
    parser.add_argument("--exchange-root", default=None,
                        help="exchange 根覆盖（默认仓内 exchange；测试注入用）")
    parser.add_argument("--runs-root", default=None,
                        help="evidence/runs 根覆盖（默认仓内 evidence/runs；测试注入用）")
    parser.add_argument("--ledger", default=str(DEFAULT_LEDGER))
    parser.add_argument("--quarantine-root", default=str(DEFAULT_QUARANTINE))
    args = parser.parse_args(argv)

    if args.exchange_orphans:
        if args.run_ids:
            parser.error("--exchange-orphans 与逐 run_id 传参互斥")
        result = quarantine_exchange_orphans(
            reason=args.reason,
            exchange_root=pathlib.Path(args.exchange_root) if args.exchange_root else None,
            runs_root=pathlib.Path(args.runs_root) if args.runs_root else None,
            ledger_path=pathlib.Path(args.ledger),
            quarantine_root=pathlib.Path(args.quarantine_root),
            dry_run=args.dry_run)
        scan = result["scanned"]
        if args.dry_run:
            print(json.dumps({"dry_run": True,
                              "orphans": [p.name for p in scan["orphans"]],
                              "skipped": scan["skipped"],
                              "other_entries": scan["other_entries"]},
                             ensure_ascii=False))
            return 0
        for entry in result["entries"]:
            print(f"QUARANTINED {entry['exchange_dir']} -> {entry['quarantined_to']} "
                  f"({len(entry['files'])} files ledgered)")
        print(f"total: {len(result['entries'])}/{len(scan['orphans'])} "
              f"(skipped: {json.dumps(scan['skipped'], ensure_ascii=False)})")
        return 0

    if not args.run_ids:
        parser.error("需提供 run_id 或 --exchange-orphans")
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
