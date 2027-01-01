#!/usr/bin/env python3
"""session_preflight.py — 全会话开工预检 + 主树 claim（P0-1，2027-01-01 拍板）。

背景：R-02 并发规则的 worktree 隔离只覆盖 dev-workflow 派发工单；2027-01-01 实证
临时会话（评估/发布/消融）共用主工作树造成混合未提交改动与 exchange 撕裂孤儿。
本脚本把 day-shift D0「现势核查」扩展为任何会话开工前的机械检查：临时会话要么在
独立 worktree 工作，要么持有主树 claim（exchange/.main_tree.lock，带 PID 的锁文件）。

用法（解释器 = .venvs/pyrit）::
    python scripts/session_preflight.py            # 只读三检：porcelain/claim/活锁
    python scripts/session_preflight.py --claim    # 三检通过后持有主树 claim
    python scripts/session_preflight.py --release  # 释放本人持有的 claim（PID 校验）
    python scripts/session_preflight.py --repo PATH --allow-dirty ...

语义（fail-closed）：
  - porcelain 非洁 → rc=1（--allow-dirty 显式豁免，留事件）；
  - 主树 claim 被存活进程持有 → rc=1，提示改用独立 worktree；
    claim 持有者已死 → 回收 + lock_reclaim_dead_pid 事件（复用 SuiteLock 口径）；
  - exchange/.full_suite.lock 持有者存活 → rc=1（全量套件在跑，禁入共享目录面）；
  - worktree 内运行（git-dir != git-common-dir）→ claim 强制项自动豁免（天然隔离），
    porcelain 与活锁仍检。
输出：单行 JSON（mode/ok/reasons/in_worktree/claim），便于机械断言。
零业务逻辑；纯 stdlib + git 子进程；锁活性判定复用 scripts/run_full_suite.py
的 SuiteLock/_pid_alive（单一出处，不复制实现）。
"""

import argparse
import importlib.util
import json
import os
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]

MAIN_TREE_LOCK_NAME = ".main_tree.lock"


def _load_suite_lock_module():
    runner = REPO / "scripts" / "run_full_suite.py"
    spec = importlib.util.spec_from_file_location("run_full_suite_preflight", runner)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(repo: pathlib.Path, *args) -> str:
    out = subprocess.run(["git", "-C", str(repo), *args],
                         capture_output=True, text=True, encoding="utf-8",
                         errors="replace")
    if out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} rc={out.returncode}: {out.stderr.strip()}")
    return out.stdout


def _git_dirs(repo: pathlib.Path):
    """返回 (git_dir, git_common_dir)。链接 worktree 中二者不等。"""
    git_dir = _git(repo, "rev-parse", "--absolute-git-dir").strip()
    common_dir = _git(repo, "rev-parse", "--path-format=absolute",
                      "--git-common-dir").strip()
    return git_dir, common_dir


def _porcelain_lines(repo: pathlib.Path):
    out = _git(repo, "status", "--porcelain=v1", "--untracked-files=all")
    return [line for line in out.splitlines() if line.strip()]


def _lock_holder_alive(path: pathlib.Path, lock_mod) -> str:
    """返回 'free' | 'alive' | 'dead' | 'absent'。"""
    if not path.is_file():
        return "absent"
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
        pid = body.get("pid") if isinstance(body, dict) else None
    except (OSError, ValueError):
        return "dead"          # 损坏锁体 = 无有效持有者（接管/提示清理口径）
    if lock_mod._pid_alive(pid):
        return "alive"
    return "dead"


def _reasons(repo: pathlib.Path, lock_mod, allow_dirty: bool):
    """只读三检。返回 (reasons, in_worktree, claim_state, suite_state)。"""
    reasons = []
    _, common_dir = _git_dirs(repo)
    in_worktree = pathlib.Path(_git(repo, "rev-parse", "--absolute-git-dir")
                               .strip()) != pathlib.Path(common_dir)

    if not allow_dirty:
        dirty = _porcelain_lines(repo)
        if dirty:
            reasons.append({"reason": "porcelain_dirty", "count": len(dirty)})

    exchange = repo / "exchange"
    claim_state = _lock_holder_alive(exchange / MAIN_TREE_LOCK_NAME, lock_mod)
    if not in_worktree and claim_state == "alive":
        reasons.append({"reason": "main_tree_claim_held_live",
                        "hint": "use an independent git worktree for this session"})

    suite_state = _lock_holder_alive(exchange / ".full_suite.lock", lock_mod)
    if suite_state == "alive":
        reasons.append({"reason": "full_suite_running", "hint": "wait for suite lock"})

    return reasons, in_worktree, claim_state, suite_state


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="session_preflight.py",
        description="全会话开工预检 + 主树 claim（fail-closed）")
    parser.add_argument("--repo", default=str(REPO),
                        help="目标仓库根（默认脚本所在仓；测试注入用）")
    parser.add_argument("--claim", action="store_true",
                        help="三检通过后持有主树 claim（exchange/.main_tree.lock）")
    parser.add_argument("--release", action="store_true",
                        help="释放本人持有的 claim（锁体 PID 与本进程不符则拒绝）")
    parser.add_argument("--allow-dirty", action="store_true",
                        help="显式豁免 porcelain 检查（留痕，仅限继续本人未竟工作）")
    args = parser.parse_args(argv)

    repo = pathlib.Path(args.repo).resolve()
    lock_mod = _load_suite_lock_module()
    exchange = repo / "exchange"
    claim_path = exchange / MAIN_TREE_LOCK_NAME

    mode = "release" if args.release else ("claim" if args.claim else "check")

    if mode == "release":
        ok = True
        reasons = []
        if not claim_path.is_file():
            ok, reasons = False, [{"reason": "claim_absent"}]
        else:
            holder = _lock_holder_alive(claim_path, lock_mod)
            try:
                pid = json.loads(claim_path.read_text(encoding="utf-8")).get("pid")
            except (OSError, ValueError):
                pid = None
            if holder != "alive" or pid != lock_mod.os.getpid():
                ok, reasons = False, [{"reason": "claim_not_owned_by_self",
                                       "holder": str(pid)}]
            else:
                claim_path.unlink()
        print(json.dumps({"mode": mode, "ok": ok, "reasons": reasons},
                         ensure_ascii=False))
        return 0 if ok else 1

    reasons, in_worktree, claim_state, _ = _reasons(
        repo, lock_mod, allow_dirty=args.allow_dirty)

    claim_acquired = False
    if not reasons and mode == "claim":
        lock = lock_mod.SuiteLock(claim_path, stale_seconds=1800)
        lock.acquire(timeout=5.0)   # 死 claim 接管 + 台账事件由 SuiteLock 统一落
        # claim 与互斥锁语义不同：锁文件必须留存磁盘（claim 在位 = 文件在场），
        # 故不走 release()（其 unlink 语义会删除锁文件），仅关闭 fd。
        os.close(lock._fd)
        lock._fd = None
        claim_acquired = True
        claim_state = "alive"

    print(json.dumps({"mode": mode, "ok": not reasons,
                      "reasons": reasons, "in_worktree": in_worktree,
                      "claim_state": claim_state,
                      "claim_acquired": claim_acquired},
                     ensure_ascii=False))
    return 0 if not reasons else 1


if __name__ == "__main__":
    sys.exit(main())
