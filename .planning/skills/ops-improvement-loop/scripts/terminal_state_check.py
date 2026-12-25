"""ops-improvement-loop 终态机械化核验（P5 收口门禁，手册 v2.5 配套）。

用法（宿主解释器即可，零第三方依赖）:
    python .planning/skills/ops-improvement-loop/scripts/terminal_state_check.py \
        --repo <repo_root> [--expect "关键词1:相对路径,关键词2:相对路径"]

退出码: 0 = 五组判据全过（终态达成）；1 = 任一 FAIL（fail-closed，禁宣布完成）。

五组判据:
  1. local main == origin main（本地远程一致）
  2. 主树 porcelain 净（零未提交改动）
  3. worktree 唯一（仅主树，无残留隔离检出）
  4. 无主分支扫描：auto/* chore/* wip/* 逐一 git cherry main 核验，
     0 独有提交 = 清理候选（可保留）；>0 = FAIL（有内容未迁移）；
     关联开放 PR 的分支豁免（在飞正常）。
  5. --expect 交付物断言：关键词在指定文件 grep 命中（防「收口了但没带回来」）。
"""

from __future__ import annotations

import argparse
import subprocess
import sys


def _run(cmd: list[str], cwd: str) -> tuple[int, str]:
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", cwd=cwd)
    return r.returncode, (r.stdout or "").strip()


def check_local_remote(repo: str) -> tuple[bool, str]:
    rc, local = _run(["git", "rev-parse", "main"], repo)
    if rc != 0:
        return False, "1 FAIL: 本地 main 不存在"
    _run(["git", "fetch", "origin"], repo)
    rc2, remote = _run(["git", "rev-parse", "origin/main"], repo)
    if rc2 != 0:
        return False, "1 FAIL: origin/main 不可解析"
    if local != remote:
        return False, f"1 FAIL: local={local[:8]} != remote={remote[:8]}"
    return True, f"1 PASS: local==remote=={local[:8]}"


def check_porcelain(repo: str) -> tuple[bool, str]:
    rc, out = _run(["git", "status", "--porcelain"], repo)
    if rc != 0:
        return False, "2 FAIL: git status 不可执行"
    if out:
        n = len(out.splitlines())
        return False, f"2 FAIL: 主树 {n} 处未提交改动"
    return True, "2 PASS: 主树干净"


def check_worktree(repo: str) -> tuple[bool, str]:
    rc, out = _run(["git", "worktree", "list", "--porcelain"], repo)
    if rc != 0:
        return False, "3 FAIL: worktree list 不可执行"
    n = sum(1 for block in out.split("\n\n") if block.strip())
    if n != 1:
        return False, f"3 FAIL: 存在 {n} 个 worktree（残留隔离检出）"
    return True, "3 PASS: worktree 唯一"


def check_stray_branches(repo: str) -> tuple[bool, str]:
    rc, out = _run(["gh", "pr", "list", "--state", "open",
                    "--json", "headRefName"], repo)
    open_heads: list[str] = []
    if rc == 0 and out:
        import json
        try:
            open_heads = [it["headRefName"].removeprefix("origin/")
                          for it in json.loads(out)]
        except Exception:
            open_heads = []
    rc, out = _run(["git", "branch", "-r"], repo)
    if rc != 0:
        return False, "4 FAIL: branch -r 不可执行"
    remote_heads = [ln.strip().removeprefix("origin/")
                    for ln in out.splitlines()
                    if ln.strip() and "HEAD" not in ln
                    and ln.strip() != "origin/main"]
    strays = [b for b in remote_heads
              if b.startswith(("auto/", "chore/", "wip/"))]
    problems, ok_notes = [], []
    for b in strays:
        if b in open_heads:
            ok_notes.append(f"{b}(PR在飞豁免)")
            continue
        rc2, cherry = _run(["git", "cherry", "main", f"origin/{b}"], repo)
        if rc2 != 0:
            problems.append(f"{b}(cherry核验失败)")
            continue
        unique = sum(1 for ln in cherry.splitlines() if ln.startswith("+"))
        if unique > 0:
            problems.append(f"{b}({unique}个独有提交未迁移)")
        else:
            ok_notes.append(f"{b}(0独有,清理候选)")
    if problems:
        return False, f"4 FAIL: {problems}"
    note = "；".join(ok_notes) if ok_notes else "无无主分支"
    return True, f"4 PASS: {note}"


def check_expectations(repo: str, expects: list[tuple[str, str]]) -> tuple[bool, str]:
    if not expects:
        return True, "5 PASS(跳过): 未指定 --expect"
    misses = []
    for kw, rel in expects:
        path = f"{repo.rstrip('/')}/{rel}"
        rc, out = _run(["grep", "-c", kw, path], repo)
        if rc != 0 or out == "0":
            misses.append(f"「{kw}」未命中 {rel}")
    if misses:
        return False, f"5 FAIL: {'; '.join(misses)}"
    return True, f"5 PASS: {len(expects)} 项交付物断言全命中"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--expect", default="",
                    help="格式: 关键词:相对路径[,关键词:相对路径...]")
    args = ap.parse_args()
    repo = args.repo

    results = [
        check_local_remote(repo),
        check_porcelain(repo),
        check_worktree(repo),
        check_stray_branches(repo),
        check_expectations(repo, [
            (seg.split(":", 1)[0], seg.split(":", 1)[1])
            for seg in args.expect.split(",") if ":" in seg
        ]),
    ]
    for name, msg in results:
        print(msg)
    hard_fail = [msg for ok, msg in results if not ok]
    if hard_fail:
        print(f"\n=== terminal_state: {len(results) - len(hard_fail)}/5 pass —— "
              f"拦截宣布完成（fail-closed）")
        return 1
    print(f"\n=== terminal_state 5/5 PASS —— 终态达成（本地远程一致·树净·无残留·交付物在位）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
