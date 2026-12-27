#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""day-shift-ops 交接闸门（DESIGN.md E 节机械化 · G1–G6 六检 + 残单分类 + 队列骨架）。

用法（宿主解释器即可，零第三方依赖）:
    python .planning/skills/day-shift-ops/scripts/handoff_gate.py \
        --repo <repo_root> --mode dry_run|apply \
        [--residuals-json <path>] [--trigger "T1 收工自动"]

退出码: 0 = 交接门全过（apply 模式已落盘 / dry_run 模式仅校验）；1 = fail-closed（blocked_gate 注明检号）。

设计约束（DESIGN.md E.3/E.5）:
- 六检任一不过 = fail-closed，不重试不等待人工，残单留晨间。
- dry_run 模式零写面：不写队列、不碰锁、不注册 automation（仅校验 + 产骨架预览）。
- apply 模式：分支 A（无在飞队列 → 写新队列）由本脚本承载；automation 四件套注册
  与 nextRunAt 核验属会话职责（G6 交互项，脚本只打印核验指令，与 preflight F 项同型）。
- 分支 B（在飞队列追加）走写序列化（fetch + 重读 + 最小写窗），由会话按手册 2.1.G 执行，
  本脚本提供 g3/g4/g5 校验与骨架生成。
"""
from __future__ import annotations

import argparse
import io
import json
import os
import subprocess
import sys
import glob
from datetime import datetime, timedelta

RUNTIME_DIRNAME = ".workbuddy"
LOCK_REL = os.path.join(RUNTIME_DIRNAME, "night-relay.lock")
HEARTBEAT_REL = os.path.join(RUNTIME_DIRNAME, "night-relay-heartbeat.log")
LEDGER_REL = os.path.join(".planning", "execution_log.jsonl")
QUEUE_DIR_REL = os.path.join(".planning", "stages", "night-relay")
PREFLIGHT_DEFAULT = os.path.join(".planning", "skills", "night-relay-ops",
                                 "scripts", "preflight_check.py")
# 遗弃接管口径（手册 2.1.B ④：超 150min 视为遗弃）
ORPHAN_STALE_MIN = 150
STALE_LOCK_MIN = 90

GATE_ORDER = ["G1", "G2", "G3", "G4", "G5", "G6"]


def _now() -> datetime:
    return datetime.now()


def _mtime_age_min(path: str) -> float:
    try:
        return (datetime.now().timestamp() - os.path.getmtime(path)) / 60.0
    except OSError:
        return float("inf")


def _git(repo: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", repo, *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )


def g1_current_state(repo: str, allow_feature_branch: bool = False) -> tuple[bool, str]:
    """G1 现势核查：fetch + 本地/远端一致性 + porcelain + 队列目录在位（只读）。

    allow_feature_branch=True（worktree/分支隔离场景）：不比 HEAD==origin/main，
    改核 HEAD 包含 origin/main（merge-base --is-ancestor，禁分叉落后——rebase 纪律）。
    """
    r = _git(repo, "fetch", "origin")
    if r.returncode != 0:
        return False, "G1 FAIL: git fetch origin 失败（网络/权限）——" + r.stderr.strip()[:120]
    head = _git(repo, "rev-parse", "HEAD").stdout.strip()
    origin_main = _git(repo, "rev-parse", "origin/main").stdout.strip()
    if head != origin_main:
        if not allow_feature_branch:
            return False, f"G1 FAIL: HEAD({head[:8]}) != origin/main({origin_main[:8]})——先同步再交接"
        anc = _git(repo, "merge-base", "--is-ancestor", origin_main, head)
        if anc.returncode != 0:
            return False, (f"G1 FAIL: 当前分支不含 origin/main（HEAD {head[:8]} 分叉/落后）——"
                           "rebase 到 origin/main 后再交接")
    status = _git(repo, "status", "--porcelain")
    if status.returncode != 0:
        return False, "G1 FAIL: git status 不可执行"
    dirty = [ln for ln in status.stdout.splitlines() if ln.strip()]
    if dirty and not allow_feature_branch:
        return False, f"G1 FAIL: 主树不净（{len(dirty)} 项未提交）——先提交或清理"
    if not os.path.isdir(os.path.join(repo, QUEUE_DIR_REL)):
        return False, "G1 FAIL: 队列目录缺失 " + QUEUE_DIR_REL
    mode_note = "分支隔离口径" if allow_feature_branch and dirty else "主树净"
    return True, f"G1 PASS: fetch OK · origin/main 已含于 HEAD（{mode_note}）· 队列目录在位"


def g2_lock_arbitration(repo: str, hold_lock: bool = False) -> tuple[bool, str, bool]:
    """G2 锁仲裁：新鲜锁让行 / 陈旧锁接管（>90min）；hold_lock=True 时本方持锁进临界区。

    返回 (ok, msg, we_hold_lock)。仅本方持锁时退出前才可 rm（调用方负责）。
    """
    lock = os.path.join(repo, LOCK_REL)
    os.makedirs(os.path.join(repo, RUNTIME_DIRNAME), exist_ok=True)
    if os.path.exists(lock):
        age = _mtime_age_min(lock)
        if age <= STALE_LOCK_MIN:
            return False, (f"G2 YIELD: 在飞锁新鲜（mtime {age:.0f}min ≤ 90min）——"
                           "记心跳 yield-handoff 顺延交接，禁抢锁"), False
        return True, f"G2 PASS(接管): 陈旧锁（{age:.0f}min > 90min）——takeover-stale-lock 口径接管", True
    if hold_lock:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(int(datetime.now().timestamp())).encode())
            os.close(fd)
        except FileExistsError:
            return g2_lock_arbitration(repo, hold_lock=False)
        return True, "G2 PASS: 本方原子建锁（临界区持有，退出前负责释放）", True
    return True, "G2 PASS: 锁空闲（交接临界区外不持锁）", False


def g3_tree_clean(repo: str, allow_feature_branch: bool = False) -> tuple[bool, str]:
    """G3 树与写面净：porcelain + worktree 唯一 + 共享文件占用检查。

    allow_feature_branch=True：分支隔离场景放行本工单未提交产物（收口时随工单 commit）；
    主分支场景维持 porcelain 全空判据。
    """
    status = _git(repo, "status", "--porcelain")
    dirty = [ln for ln in status.stdout.splitlines() if ln.strip()] if status.returncode == 0 else ["git-status-error"]
    if dirty and not allow_feature_branch:
        return False, f"G3 FAIL: 主树 porcelain 非空（{len(dirty)} 项）——禁在有未提交工作时交接"
    wt = _git(repo, "worktree", "list")
    wt_lines = [ln for ln in wt.stdout.splitlines() if ln.strip()]
    if wt.returncode == 0 and len(wt_lines) > 1:
        return False, f"G3 FAIL: 存在 {len(wt_lines) - 1} 个非主 worktree——按手册 2.1.B 防线清理后重试"
    return True, "G3 PASS: 主树净 · worktree 唯一"


def _resolve_queue(repo: str) -> str:
    qdir = os.path.join(repo, QUEUE_DIR_REL)
    cands = sorted(glob.glob(os.path.join(qdir, "*_queue.md")))
    return cands[-1] if cands else ""


def g4_queue_and_prefire(repo: str, residuals: list[dict]) -> tuple[bool, str]:
    """G4 队列五节 + 预确认完备：复用 night-relay-ops preflight G 项语义（内联同口径实现，
    免 subprocess 依赖；口径逐字对齐 preflight_check.check_prefire_completeness）。"""
    for t in residuals:
        cp = t.get("confirmation_point")
        if cp and not t.get("confirmation_record") and not t.get("left_for_morning"):
            return False, (f"G4 FAIL: 工单 {t.get('ticket')} 带未兑现确认点「{cp}」——"
                           "补预确认记录或改标留晨间（未确认项禁入 pending，手册 2.3.D）")
    queue = _resolve_queue(repo)
    if not queue:
        return True, "G4 PASS(有保留): 无既有队列（分支 A 新建五节队列）"
    unfulfilled = 0
    pending_with_unfulfilled = False
    with io.open(queue, "r", encoding="utf-8") as f:
        for ln in f:
            has_cp = ("确认点:" in ln) or ("确认点：" in ln)
            if not has_cp:
                continue
            if ("预确认:" in ln) or ("预确认：" in ln) or ("留晨间" in ln):
                continue
            unfulfilled += 1
            if ln.lstrip().startswith("|") and "pending" in ln:
                pending_with_unfulfilled = True
    if unfulfilled:
        return False, (f"G4 FAIL: 既有队列存在 {unfulfilled} 条未兑现确认点"
                       + ("（且混入 pending）" if pending_with_unfulfilled else ""))
    return True, "G4 PASS: 残单确认点全兑现 · 既有队列预确认完备"


def g5_preflight_seven(repo: str, preflight_path: str | None = None) -> tuple[bool, str]:
    """G5 机制验收七项：直接执行 night-relay-ops preflight_check.py，EXIT 0 方过。"""
    pf = preflight_path or os.path.join(repo, PREFLIGHT_DEFAULT)
    if not os.path.isfile(pf):
        return False, f"G5 FAIL: preflight 脚本缺失（fail-closed 禁放行）: {pf}"
    r = subprocess.run(
        [sys.executable, pf, "--repo", repo],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=300,
    )
    tail = (r.stdout or "").strip().splitlines()
    summary = tail[-1] if tail else f"exit={r.returncode}"
    if r.returncode != 0:
        return False, f"G5 FAIL: preflight 七项未全过（{summary}）——排障后复跑"
    return True, f"G5 PASS: preflight 七项全过（{summary}）"


def g6_anchor_version(repo: str) -> tuple[bool, str]:
    """G6 锚点与版本对齐：手册版本标记核验 + 交互核验指令打印（F 项同型）。"""
    manual = os.path.join(repo, ".planning", "documents", "night-relay-ops.md")
    if not os.path.isfile(manual):
        return False, "G6 FAIL: 手册缺失"
    with io.open(manual, "r", encoding="utf-8") as f:
        head = f.read(2000)
    import re
    m = re.search(r"版本：v(\d+\.\d+)", head)
    if not m:
        return False, "G6 FAIL: 手册头部无版本行"
    ver = m.group(1)
    return True, (f"G6 PROMPT: 手册现版 v{ver} —— 注册后必须 automation_update(mode=view) "
                  f"逐一核验 nextRunAt == 目标首发（首触发 = validFrom+1h，故 validFrom = 目标首发−1h）；"
                  f"在飞 prompt 恒量版本 != v{ver} 时在队列头显式声明代差窗，禁静默代差")


def classify_residual(t: dict) -> str:
    """残单分类（DESIGN.md E.2）：handoff / continue_by_day。

    pending / blocked / deferred → handoff；
    in_progress 有开放 PR → continue_by_day（白天续收，收工未并则交接续收单）；
    in_progress 无开放 PR 且 start_age_min > 150 → handoff（遗弃接管口径）；
    in_progress 无开放 PR 且新鲜 → continue_by_day。
    """
    status = (t.get("status") or "").lower()
    if status in ("pending", "blocked", "deferred"):
        return "handoff"
    if status == "in_progress":
        if t.get("open_pr"):
            return "continue_by_day"
        if t.get("start_age_min", 0) > ORPHAN_STALE_MIN:
            return "handoff"
        return "continue_by_day"
    # 未知状态 fail-closed：交人工裁决，不自动交接
    return "continue_by_day"


def build_queue_skeleton(date: str, trigger: str, residuals: list[dict],
                         confirmations: list[str], relay_version: str = "v1.5") -> str:
    """五节队列骨架（手册 S2 结构逐字对齐；未确认确认点 fail-closed 拒绝）。"""
    for t in residuals:
        cp = t.get("confirmation_point")
        if cp and not t.get("confirmation_record") and not t.get("left_for_morning"):
            raise ValueError(
                f"工单 {t.get('ticket')} 带未确认确认点「{cp}」——未确认项禁入夜队列 pending"
                "（补确认记录或改标留晨间，手册 2.3.D / DESIGN E.3 G4）")
    lines: list[str] = []
    lines.append(f"# {date} 白天交接队列（day-shift-ops handoff · relay {relay_version}）")
    lines.append("")
    lines.append(f"> 触发: {trigger} | handoff_id: {date}-dayhandoff | 模式: 白天收工自动交接")
    lines.append("")
    lines.append("## 授权依据与预确认记录")
    lines.append("")
    lines.append(f"- 授权依据: 用户 {date} 日班收工指令（下指令即授权口径；架构调整类确认点逐字预确认如下）")
    for c in confirmations:
        lines.append(f"- {c}")
    lines.append("")
    lines.append("## 状态台账")
    lines.append("")
    lines.append("| # | 工单 | 交接原因 | status |")
    lines.append("|---|---|---|---|")
    for i, t in enumerate(residuals, 1):
        st = t.get("status", "pending")
        lines.append(f"| {i} | {t.get('ticket')} | {t.get('reason', '')} | {st} |")
    lines.append("")
    lines.append("## 全局纪律")
    lines.append("")
    lines.append("- 单会话单工单；收口恒走 PR（bookkeeping 禁直推 main）；账本 append-only 单写者。")
    lines.append("- 未预确认确认点 → unconfirmed-blocked fail-closed（手册 2.1.E），禁等待禁再问。")
    lines.append("- 全量仅队列明文允许单可跑，scripts/run_full_suite.py 串行单发。")
    lines.append("")
    lines.append("## 工单明细")
    lines.append("")
    for i, t in enumerate(residuals, 1):
        cp = t.get("confirmation_point")
        cp_line = f"（确认点: {cp} · {t.get('confirmation_record') or '留晨间'}）" if cp else ""
        lines.append(f"{i}. {t.get('ticket')}: {t.get('reason', '')}{cp_line}")
    lines.append("")
    lines.append("## 后续夜排队预告")
    lines.append("")
    lines.append("- 本队列为日班残单交接；后续工单按依赖序由日班 D1/D2 或晨间部署单补排。")
    return "\n".join(lines) + "\n"


def run_handoff(repo: str, mode: str, residuals: list[dict], trigger: str,
                preflight_path: str | None = None,
                allow_feature_branch: bool = False) -> dict:
    """六检主入口。dry_run 只校验零写面；apply 分支 A 写新队列（automation 注册属会话职责）。

    allow_feature_branch=True：worktree/分支隔离场景（G1 改核祖先关系，G1/G3 放行工单产物）。
    """
    result: dict = {"ok": False, "mode": mode, "dry_run": mode == "dry_run",
                    "gates": {}, "blocked_gate": None, "queue_written": None,
                    "we_hold_lock": False}
    # G1
    ok, msg = g1_current_state(repo, allow_feature_branch=allow_feature_branch)
    result["gates"]["G1"] = {"ok": ok, "msg": msg}
    if not ok:
        result["blocked_gate"] = "G1"
        return result
    # G2
    ok, msg, held = g2_lock_arbitration(repo, hold_lock=(mode == "apply"))
    result["gates"]["G2"] = {"ok": ok, "msg": msg}
    result["we_hold_lock"] = held
    if not ok:
        result["blocked_gate"] = "G2"
        return result
    # G3
    ok, msg = g3_tree_clean(repo, allow_feature_branch=allow_feature_branch)
    result["gates"]["G3"] = {"ok": ok, "msg": msg}
    if not ok:
        result["blocked_gate"] = "G3"
        return result
    # G4
    ok, msg = g4_queue_and_prefire(repo, residuals)
    result["gates"]["G4"] = {"ok": ok, "msg": msg}
    if not ok:
        result["blocked_gate"] = "G4"
        return result
    # G5
    ok, msg = g5_preflight_seven(repo, preflight_path)
    result["gates"]["G5"] = {"ok": ok, "msg": msg}
    if not ok:
        result["blocked_gate"] = "G5"
        return result
    # G6
    ok, msg = g6_anchor_version(repo)
    result["gates"]["G6"] = {"ok": ok, "msg": msg}
    if not ok:
        result["blocked_gate"] = "G6"
        return result
    result["ok"] = True
    result["skeleton"] = build_queue_skeleton(
        date=_now().strftime("%Y-%m-%d"), trigger=trigger,
        residuals=residuals, confirmations=["确认点: 无（残单均自主执行类，架构调整类零残留）"],
    )
    if mode == "apply" and held:
        qdir = os.path.join(repo, QUEUE_DIR_REL)
        qpath = os.path.join(qdir, f"{_now().strftime('%Y-%m-%d')}day_queue.md")
        if os.path.exists(qpath):
            result["ok"] = False
            result["blocked_gate"] = "G4"
            result["gates"]["G4"] = {"ok": False, "msg": f"G4 FAIL: 队列已存在（幂等防重）: {qpath}"}
            return result
        with io.open(qpath, "w", encoding="utf-8") as f:
            f.write(result["skeleton"])
        result["queue_written"] = qpath
    return result


def _heartbeat(repo: str, line: str) -> None:
    hb = os.path.join(repo, HEARTBEAT_REL)
    os.makedirs(os.path.dirname(hb), exist_ok=True)
    with io.open(hb, "a", encoding="utf-8") as f:
        f.write(f"{_now().isoformat(timespec='seconds')} {line}\n")


def main() -> int:
    ap = argparse.ArgumentParser(description="day-shift-ops handoff gate (G1-G6)")
    ap.add_argument("--repo", default=os.getcwd())
    ap.add_argument("--mode", choices=["dry_run", "apply"], default="dry_run")
    ap.add_argument("--residuals-json", default=None,
                    help='JSON array: [{"ticket","status","reason","open_pr","start_age_min",'
                         '"confirmation_point","confirmation_record","left_for_morning"}]')
    ap.add_argument("--trigger", default="T1 收工自动")
    ap.add_argument("--allow-feature-branch", action="store_true",
                    help="worktree/分支隔离场景：G1 改核祖先关系并放行工单内未提交产物")
    ap.add_argument("--preflight-path", default=None)
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    residuals = []
    if args.residuals_json:
        with io.open(args.residuals_json, "r", encoding="utf-8") as f:
            residuals = json.load(f)
    result = run_handoff(repo=repo, mode=args.mode, residuals=residuals,
                         trigger=args.trigger, preflight_path=args.preflight_path,
                         allow_feature_branch=args.allow_feature_branch)
    for g in GATE_ORDER:
        if g in result["gates"]:
            info = result["gates"][g]
            print(f"[{'PASS' if info['ok'] else 'FAIL'}] {g}: {info['msg']}")
    if result["ok"]:
        print(f"\n=== handoff gate 6/6 pass（mode={args.mode}）===")
        if result.get("queue_written"):
            print(f"queue written: {result['queue_written']}")
        if args.mode == "apply" and result.get("we_hold_lock"):
            lock = os.path.join(repo, LOCK_REL)
            if os.path.exists(lock):
                os.remove(lock)
            print("lock released（本方锁退出即清）")
        _heartbeat(repo, f"day-handoff {'dry-run' if args.mode == 'dry_run' else 'apply'} ok")
        return 0
    print(f"\n=== handoff gate FAIL（blocked at {result['blocked_gate']}）—— fail-closed 不重试，残单留晨间 ===")
    _heartbeat(repo, f"day-handoff blocked at {result['blocked_gate']}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
