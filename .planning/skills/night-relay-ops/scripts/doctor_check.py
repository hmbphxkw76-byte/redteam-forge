#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""night-relay-ops 排障辅助检 doctor（决策表高频行机械化载体 · v1.5）。

定位（SKILL.md 六：与手册分工边界）：preflight 七项之外的排障辅助检，
三检查独立开关（--check f1,f2,f3）；F1 = 交互项辅助（SKIP 语义）、
F2 = advisory（无实弹先例禁门禁）、F3 = 门禁（旧错必失败实证）。

三检查与决策表行对应（先例见 SKILL.md 四）：
- F1 doctor_next_run_at_slots  → 决策表行「nextRunAt 与队列槽位行不一致」
  （决策 158 锚点滑动实录；注册面 automation 清单产出，比对由会话执行）
- F2 doctor_superseded_scan    → 决策表行「ledger 追加时发现该单已被他方
  标终态」（手册 2.1.G 写序列化对象；真实账本零实弹先例 → advisory）
- F3 doctor_worktree_hygiene   → 决策表行「收口后远端目录残留」
  （12-25 nru 实录；手册 2.1.B v2.5 防线对象；旧错必失败门禁）

退出码：0 = 无拦截项；1 = 门禁 FAIL（fail-closed）。零 glue import。
用法：python .planning/skills/night-relay-ops/scripts/doctor_check.py [--repo R] [--check f1,f2,f3]
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys

LEDGER_REL = os.path.join(".planning", "execution_log.jsonl")
HEARTBEAT_REL = os.path.join(".workbuddy", "night-relay-heartbeat.log")


# ---------------------------------------------------------------- F1
def doctor_next_run_at_slots(repo: str) -> tuple[bool, str]:
    """F1 调度锚点比对清单（交互项脚本化辅助）。

    S4-F 判据 = 注册后 nextRunAt == 目标首发（首触发 = validFrom+1h）。
    nextRunAt 实测值在 automation 注册面（宿主会话读 automation_update 返回），
    本载体产出队列槽位行清单 + 核验指令，供会话机械比对；注册面不可达时
    SKIP 语义（非 FAIL——交互项本体在 preflight 3.1-F，此处仅辅助）。
    """
    qdir = os.path.join(repo, ".planning", "stages", "night-relay")
    slots: list[str] = []
    if os.path.isdir(qdir):
        for name in sorted(os.listdir(qdir)):
            if not name.endswith("_queue.md"):
                continue
            with io.open(os.path.join(qdir, name), "r", encoding="utf-8") as f:
                for ln in f:
                    s = ln.strip()
                    if ("nextRunAt" in s or "每小时一发" in s or "整点" in s) \
                            and s.startswith((">", "|", "-")):
                        slots.append(f"{name}: {s[:120]}")
    lines = [
        "F1 调度锚点比对清单（决策 158 实录复检辅助 · SKIP 语义）",
        f"  队列槽位线索行: {len(slots)} 条",
    ]
    lines.extend(f"  - {s}" for s in slots[:10])
    lines.append(
        "  核验指令: 会话侧逐 automation 读 nextRunAt == 目标首发"
        "（首触发 = validFrom+1h）；不一致即修锚（S4-F 拦截）"
    )
    return True, "SKIP（交互项辅助清单产出；比对由会话执行）\n" + "\n".join(lines)


# ---------------------------------------------------------------- F2
def doctor_superseded_scan(repo: str) -> tuple[bool, str]:
    """F2 superseded 风险扫描（advisory · 无实弹先例禁门禁）。

    手册 2.1.G 写序列化：ledger 追加时发现该单已被他方标终态 → 心跳记
    superseded-<单号> 退出。真实账本零实弹先例（P1 复核 2026-12-27），
    按必优「旧错必失败」硬判据（决策 177）不得作门禁——重复终态形态
    检出为 advisory 报出，账本损坏行 fail-closed（数据完整性优先）。
    """
    ledger = os.path.join(repo, LEDGER_REL)
    if not os.path.isfile(ledger):
        return False, "F2 FAIL: 账本缺失（fail-closed）"
    seen: set[tuple[str, str]] = set()
    dupes: list[str] = []
    with io.open(ledger, "r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except Exception as e:
                return False, f"F2 FAIL: 账本第 {lineno} 行损坏（fail-closed 禁静默跳过）: {e}"
            if rec.get("event") in ("workorder_done", "ticket_done"):
                key = (str(rec.get("workorder") or rec.get("ticket") or ""),
                       str(rec.get("order") or ""))
                if key in seen:
                    dupes.append(f"{key[0]}/{key[1]} (line {lineno})")
                seen.add(key)
    if dupes:
        msg = ("F2 advisory: 检出重复终态形态（superseded 风险 · 处置 = 手册 2.1.G "
               "心跳记 superseded-<单号> 退出不覆盖）→ " + "; ".join(dupes))
        return True, msg
    return True, "F2 advisory: 账本无重复终态形态（superseded 风险 0）"


# ---------------------------------------------------------------- F3
def doctor_worktree_hygiene(repo: str) -> tuple[bool, str]:
    """F3 worktree 残留门禁（旧错必失败 · nru 实录 2026-12-25）。

    手册 2.1.B v2.5 防线：收口 merge 成功即清 worktree（remove 前 porcelain
    空校验，禁盲 force）。检 .git/worktrees/ 下注册记录：gitdir 指向不存在
    路径 = prunable（prune 语义，不算残留）；gitdir 存在 = 在册 worktree，
    非主树即残留（多主树态此处报出，处置按决策表行）。
    """
    wtdir = os.path.join(repo, ".git", "worktrees")
    if not os.path.isdir(wtdir):
        return True, "F3 PASS: 无 worktree 注册记录（主树单态）"
    stale: list[str] = []
    for name in sorted(os.listdir(wtdir)):
        gitdir_p = os.path.join(wtdir, name, "gitdir")
        if not os.path.isfile(gitdir_p):
            stale.append(name)
            continue
        with io.open(gitdir_p, "r", encoding="utf-8") as f:
            target = f.read().strip()
        if not target or not os.path.exists(target):
            continue  # prunable：目录已删的悬空记录
        stale.append(name)
    if stale:
        return False, (f"F3 FAIL: 残留 worktree（旧错必失败 · 手册 2.1.B 防线）"
                       f"→ {', '.join(stale)}；处置 = 决策表行「worktree 生命周期硬规则」"
                       f"收口即清，remove 前 porcelain 空校验禁盲 force")
    return True, "F3 PASS: worktree 全部健康（无残留）"


CHECKS = {
    "f1": doctor_next_run_at_slots,
    "f2": doctor_superseded_scan,
    "f3": doctor_worktree_hygiene,
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="night-relay-ops doctor 排障辅助检")
    ap.add_argument("--repo", default=os.getcwd())
    ap.add_argument("--check", default="f1,f2,f3",
                    help="逗号分隔检查项（默认全跑）")
    args = ap.parse_args(argv)
    repo = os.path.abspath(args.repo)
    sel = [c.strip().lower() for c in args.check.split(",") if c.strip()]
    unknown = [c for c in sel if c not in CHECKS]
    if unknown:
        print(f"doctor FAIL: 未知检查项 {unknown}（可选 {sorted(CHECKS)}）")
        return 1
    blocked = False
    for key in sel:
        ok, msg = CHECKS[key](repo)
        head = msg.splitlines()[0] if msg else ""
        print(head)
        for extra in msg.splitlines()[1:]:
            print(extra)
        if not ok:
            blocked = True
    if blocked:
        print("doctor: BLOCKED（门禁 FAIL，fail-closed）")
        return 1
    print("doctor: OK（所选检查项无拦截）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
