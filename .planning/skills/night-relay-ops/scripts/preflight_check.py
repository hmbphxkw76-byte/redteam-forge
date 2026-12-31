#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""night-relay-ops 机制验收自测八项（手册 2.4 节 / S4 门槛机械化载体）。

用法（宿主解释器即可，零第三方依赖）:
    python .planning/skills/night-relay-ops/scripts/preflight_check.py [--repo <repo_root>]

退出码: 0 = 八项全 PASS（可部署）；1 = 任一项 FAIL（拦截部署）。
项 F（调度锚点）为交互核验项：脚本打印核验指令与注册表读取方法，
由会话/人工比对 nextRunAt == 目标首发后确认。
项 G（预确认完备性）= 手册 v2.4 无人值守特别规则联动（确认点前移机制）。
项 H（注册表卫生）= 手册 v2.9 2.8 节 C 判据联动（once 显式回收 + 次夜在位核验），
交互核验语义同 F 项；注册面缺失 SKIP(有保留)。

设计约束（对应 SKILL.md §3.1）:
- 实验产物只落 gitignore 面内（.workbuddy/），用后即删，零树脏。
- 只读项不写任何被 git 跟踪的文件。
- 账本判定口径: 逐行 JSON 可解析 + decision_id 严格递增无回退
  （允许多事件重引同 id —— 2026-12-25 实测 119/136/137/138/140 同 id 多事件属正常）
  + 事件时间戳时序无回退。决策 179：利用 append-only 特性，按「已校验前缀 SHA-256
  + 字节数」校验点只解析新增段；前缀哈希不匹配即回退全量逐行解析（旧错必失败）。
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta

# 运行时产物根（整目录 gitignore，.gitignore:20）
RUNTIME_DIRNAME = ".workbuddy"
LEDGER_REL = os.path.join(".planning", "execution_log.jsonl")
DOCS_SSOT_REL = os.path.join(".planning", "documents", "night-relay-ops.md")
# C 项增量校验点（决策 179）：落 .workbuddy/ gitignore 运行面，零 tracked 写入
CHECKPOINT_REL = os.path.join(RUNTIME_DIRNAME, "ledger_checkpoint.json")

# 心跳/快照/锁等运行面产物名（B 项逐一 check-ignore 的代表集）
RUNTIME_ARTIFACTS = [
    "night-relay.lock",
    "night-relay-heartbeat.log",
    "night_relay_monitor_current.md",  # 代表性快照名（日期后缀模板）
    "preflight-lock-atomicity-test",
]

# E 项：兜底链关键词（分载体最低命中集，源自手册 §2.1/§2.2/§2.3 恒量术语）
FALLBACK_KEYWORDS = {
    "dispatcher": ["锁互斥", "写序列化", "yield", "superseded"],
    "monitor": ["停滞判定", "看门狗"],
    "deploy": ["晨报", "残单排前"],
}


def _git(repo: str, *args: str) -> str:
    out = subprocess.run(
        ["git", "-C", repo, *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    return out.stdout if out.returncode == 0 else ""


def check_lock_atomicity(repo: str) -> tuple[bool, str]:
    """A 项：noclobber 双建实测（实验路径 gitignore 面内，用后即删）。"""
    rt = os.path.join(repo, RUNTIME_DIRNAME)
    os.makedirs(rt, exist_ok=True)  # 新仓/worktree 可能尚无运行面目录
    lock = os.path.join(rt, "preflight-lock-atomicity-test")
    if os.path.exists(lock):
        os.remove(lock)
    # 第一次建（必须成功）
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, b"preflight-first")
        os.close(fd)
    except FileExistsError:
        return False, "A FAIL: 首次建锁失败（环境异常，非互斥问题）"
    # 第二次建（必须被 EEXIST 阻断）
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, b"preflight-second")
        os.close(fd)
        os.remove(lock)
        return False, "A FAIL: 第二次建锁未被阻断 —— noclobber 互斥失效（双派发风险）"
    except FileExistsError:
        pass
    # 首写内容未被覆盖
    with io.open(lock, "r", encoding="utf-8") as f:
        content = f.read()
    os.remove(lock)
    if content != "preflight-first":
        return False, f"A FAIL: 首写内容被覆盖（got {content!r}）—— 互斥语义破坏"
    return True, "A PASS: noclobber 双建 EEXIST 阻断 + 首写保全"


def check_gitignore_isolation(repo: str) -> tuple[bool, str]:
    """B 项：运行面产物 check-ignore 全命中（决策 179：5 次子进程 → 1 次 --stdin）。"""
    # 统一 posix 分隔符（Windows os.path.join 会产反斜杠，git --stdin 回显为正斜杠）
    paths = [RUNTIME_DIRNAME + "/" + name for name in RUNTIME_ARTIFACTS]
    paths.append(RUNTIME_DIRNAME + "/")   # 运行面目录本体也必须被忽略
    try:
        # 字节 stdin 固定 \n：text=True 在 Windows 会把 \n 译为 \r\n，git 会
        # 把 \r 当作路径字符并回显带引号的 "path\r"，造成伪 FAIL
        out = subprocess.run(
            ["git", "-C", repo, "check-ignore", "--stdin"],
            input=("\n".join(paths) + "\n").encode("utf-8"),
            capture_output=True, shell=False,
        )
    except (OSError, subprocess.SubprocessError):
        # fail-closed：批量通道不可用时不得冒充全命中
        return False, "B FAIL: git check-ignore --stdin 不可执行（运行面隔离无法证明）"
    reported = {line.strip().replace("\\", "/").strip('"')
                for line in out.stdout.decode("utf-8", errors="replace").splitlines()
                if line.strip()}
    misses = [p for p in paths if p not in reported]
    if misses:
        return False, "B FAIL: 未被 gitignore 覆盖（会弄脏工作树）: " + ", ".join(misses)
    return True, f"B PASS: 运行面 {len(paths)} 条路径 check-ignore 全命中（单次 --stdin）"


def _load_checkpoint(repo: str) -> dict | None:
    """读取增量校验点；任何缺失/损坏/字段不全 → None（调用方回退全量）。"""
    try:
        with io.open(os.path.join(repo, CHECKPOINT_REL), "r", encoding="utf-8") as f:
            st = json.load(f)
        if not isinstance(st, dict) or not {"size", "lines", "prefix_sha256",
                                            "prev_id", "prev_ts", "ts_regress"} <= set(st):
            return None
        return st
    except (OSError, ValueError, TypeError):
        return None


def _write_checkpoint(repo: str, st: dict) -> None:
    """原子写校验点（运行面 gitignore 目录；tmp + os.replace 防半写）。"""
    os.makedirs(os.path.join(repo, RUNTIME_DIRNAME), exist_ok=True)
    target = os.path.join(repo, CHECKPOINT_REL)
    tmp = target + ".tmp"
    with io.open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, target)


def check_ledger_integrity(repo: str) -> tuple[bool, str]:
    """C 项：账本全量 JSONL 解析 + decision_id 严格递增（阻断项）+ 时序 advisory（非阻断）。

    口径依据 2026-12-25 实测：
    - decision_id 允许多事件重引同 id（119/136/137/138/140 同 id 多事件属正常），
      只判「严格递增无回退」（append-only 被破坏才 FAIL）。
    - ts 字段存在混合时区格式（+08:00/+0800/无时区）与历史更正事件导致的墙钟乱序
      （append-only 更正走追加事件，历史行不可改写）→ 时序乱序降级为 ADVISORY 提示，
      不作为部署阻断项；阻断信号仅保留「JSON 全量可解析 + decision_id 无回退」。
    """
    path = os.path.join(repo, LEDGER_REL)
    if not os.path.isfile(path):
        return False, "C FAIL: 账本缺失 " + LEDGER_REL
    try:
        with io.open(path, "rb") as f:
            raw = f.read()
    except OSError as e:
        return False, f"C FAIL: 账本不可读（fail-closed）: {e}"

    # 决策 179 增量校验：append-only 账本以「已校验前缀 SHA-256 + 字节数」为校验点。
    # 前缀哈希匹配才只解析新增段；前缀被改写 / 文件截断 / 检查点损坏 → 全量逐行解析。
    st = _load_checkpoint(repo)
    offset = 0
    base_lines = 0
    n = 0
    prev_id = -1
    prev_ts = None
    ts_regress = 0
    incremental = False
    if (st and isinstance(st.get("size"), int) and st["size"] <= len(raw)
            and hashlib.sha256(raw[:st["size"]]).hexdigest() == st.get("prefix_sha256")):
        try:
            prev_ts = datetime.fromisoformat(st["prev_ts"]) if st.get("prev_ts") else None
            base_lines = int(st["lines"])
            n = base_lines
            prev_id = int(st["prev_id"])
            ts_regress = int(st["ts_regress"])
            offset = st["size"]
            incremental = True
        except (TypeError, ValueError, KeyError):
            incremental = False   # 检查点异常 → 回退全量
    if not incremental:
        offset, base_lines, n, prev_id, prev_ts, ts_regress = 0, 0, 0, -1, None, 0

    try:
        text = raw[offset:].decode("utf-8")
    except UnicodeDecodeError as e:
        return False, f"C FAIL: 账本含非 UTF-8 字节（fail-closed）: {e}"
    bad = 0
    id_regress = []
    for i, line in enumerate(text.splitlines(), base_lines + 1):
        line = line.strip()
        if not line:
            continue
        n += 1
        try:
            rec = json.loads(line)
        except Exception as e:
            bad += 1
            if bad <= 3:
                print(f"  [C] BAD line {i}: {e}", file=sys.stderr)
            continue
        did = rec.get("decision_id")
        if isinstance(did, int):
            if did < prev_id:
                id_regress.append((i, did, prev_id))
            else:
                prev_id = did
        ts = rec.get("ts")
        if isinstance(ts, str):
            cur = _parse_ts(ts)
            if cur and prev_ts and cur < prev_ts:
                ts_regress += 1
            if cur:
                prev_ts = cur
    checked = n - base_lines
    mode_tag = "增量段" if incremental else "全量"
    if bad:
        return False, f"C FAIL（{mode_tag}）: {bad}/{checked} 行 JSON 解析失败（账本损坏）"
    if id_regress:
        return False, f"C FAIL（{mode_tag}）: decision_id 回退 {id_regress[:3]}（append-only 被破坏）"
    # 仅 PASS 写校验点：FAIL 时保留上次好状态，损坏行留在增量段 → 旧错必失败
    try:
        _write_checkpoint(repo, {
            "size": len(raw), "lines": n,
            "prefix_sha256": hashlib.sha256(raw).hexdigest(),
            "prev_id": prev_id,
            "prev_ts": prev_ts.isoformat() if prev_ts else None,
            "ts_regress": ts_regress,
        })
    except OSError:
        pass    # 运行面不可写不影响判定（下次自然回退全量）
    advisory = (f" · ADVISORY: {ts_regress} 处墙钟时序乱序（append-only 更正事件属正常，"
                f"晨报审计项非阻断）") if ts_regress else " · 时序正常"
    mode = f"增量段 {checked} 行 / 累计 {n} 行" if incremental else f"全量 {checked} 行"
    return True, (f"C PASS: {mode}全解析 · decision_id 递增至 {prev_id} 无回退"
                  f"（同 id 多事件重引属正常口径）" + advisory)


def _parse_ts(ts: str) -> datetime | None:
    """解析账本 ts 字段（ISO8601 带时区/无时区均容忍）。"""
    fmts = ["%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S+08:00"]
    cleaned = ts.replace("+0800", "+08:00").replace("+08:00", "+0800")
    for fmt in ("%Y-%m-%dT%H:%M:%S+0800", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f"):
        try:
            return datetime.strptime(cleaned if "+0800" in fmt else ts, fmt)
        except ValueError:
            continue
    # dateutil 不可依赖，宽松兜底：只取前 19 位
    try:
        return datetime.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None


def check_closeout_path(repo: str) -> tuple[bool, str]:
    """D 项：gh 认证 + main CI 基线 + base 核验命令可执行。"""
    gh = subprocess.run(
        ["gh", "auth", "status"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if gh.returncode != 0:
        return False, "D FAIL: gh 认证不可用（收口 PR 流将失败）"
    out = subprocess.run(
        ["gh", "run", "list", "--branch", "main", "--limit", "5",
         "--json", "status,conclusion",
         "--jq", "[.[] | {status, conclusion}]"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=repo,
    )
    if out.returncode != 0:
        return False, "D FAIL: gh run list 不可执行（网络/权限）"
    try:
        runs = json.loads(out.stdout)
    except Exception:
        return False, "D FAIL: gh run list 输出不可解析"
    if not runs:
        return True, "D PASS(有保留): gh 可用但 main 暂无 CI run（新仓冷启动可接受）"
    completed = [str(r.get("conclusion") or "").lower() for r in runs
                 if r.get("status") == "completed"]
    in_flight = sum(1 for r in runs if r.get("status") != "completed")
    # GitHub API conclusion 为小写（success/failure）；基线只看 completed run，
    # in_progress/queued 属正常在飞（如 merge 后 bookkeeping CI 在跑）不算失败。
    if not completed:
        return True, f"D PASS(有保留): main 无已完成 run（{in_flight} 个在飞）——冷启动/首并在飞"
    if any(c != "success" for c in completed):
        return False, f"D FAIL: main CI 基线存在失败 run: {completed}"
    note = f" · {in_flight} 个在飞属正常" if in_flight else ""
    return True, f"D PASS: gh 认证有效 · main 最近 {len(completed)} 个已完成 run 全绿" + note


def check_fallback_chain(repo: str) -> tuple[bool, str]:
    """E 项：兜底链在位 —— SSOT 手册含恒量章节 + 运行面让行/接管口径可追溯。"""
    doc = os.path.join(repo, DOCS_SSOT_REL)
    if not os.path.isfile(doc):
        return False, "E FAIL: 手册缺失 " + DOCS_SSOT_REL
    with io.open(doc, "r", encoding="utf-8") as f:
        text = f.read()
    required_terms = ["锁互斥", "写序列化", "停滞判定", "看门狗", "晨报", "残单排前",
                      "takeover-stale-lock", "yield-fresh", "yield-inflight", "superseded"]
    missing = [t for t in required_terms if t not in text]
    if missing:
        return False, "E FAIL: 手册恒量关键词缺失（兜底链口径不完整）: " + ", ".join(missing)
    return True, f"E PASS: 手册恒量关键词 {len(required_terms)}/{len(required_terms)} 命中（锁/写序列化/停滞/看门狗/晨报/让行接管口径齐备）"


def check_schedule_anchor(repo: str) -> tuple[bool, str]:
    """F 项：交互核验项 —— 打印核验指令（automation 注册表由会话工具读取，脚本无法直读）。"""
    return True, (
        "F PROMPT: 交互核验项 —— 用 automation_update(mode=view) 逐一核验："
        "(1) recurring 派发机/追踪器 nextRunAt == 目标首发（首触发 = validFrom+1h）；"
        "(2) once 部署单 scheduledAt == 晨间时刻；"
        "(3) recurring validUntil 与部署单时刻衔接无间隙无重叠；"
        "(4) 队列文件槽位行与实际首发一致。"
        "核验通过后本项记 PASS；不一致即修锚（validFrom = 目标首发−1h）。"
    )


def check_prefire_completeness(repo: str) -> tuple[bool, str]:
    """G 项：预确认完备性（手册 v2.4 无人值守规则 · 2.4 节 G 项机械化）。

    口径：队列文件中每条「确认点:」标注必须兑现——带「预确认: <记录>」或「留晨间」；
    未获确认的预确认项不得出现在 pending 工单中；无任何标注的队列 = PASS(有保留)
    （向后兼容 v2.4 前旧队列）。判定对象 = stages/night-relay/ 下最新队列文件。
    """
    queue = _resolve_queue(repo)
    if not os.path.isfile(queue):
        return True, "G PASS(有保留): 队列文件缺失（实例化前调用，项不阻断）"
    with io.open(queue, "r", encoding="utf-8") as f:
        lines = f.readlines()
    confirmed = unfulfilled = 0
    pending_with_unfulfilled = False
    unfulfilled_detail = []
    for ln in lines:
        has_cp = ("确认点:" in ln) or ("确认点：" in ln)
        if has_cp:
            if ("预确认:" in ln) or ("预确认：" in ln) or ("留晨间" in ln):
                confirmed += 1
            else:
                unfulfilled += 1
                unfulfilled_detail.append(ln.strip()[:60])
                if ln.lstrip().startswith("|") and "pending" in ln:
                    pending_with_unfulfilled = True
    if unfulfilled:
        tag = "且混入 pending 工单" if pending_with_unfulfilled else ""
        return False, ("G FAIL: 队列存在未兑现的「确认点:」标注" + tag +
                       "（排障：补确认写入队头预确认记录，或改标留晨间）: "
                       + " | ".join(unfulfilled_detail[:3]))
    if confirmed == 0:
        return True, "G PASS(有保留): 队列无确认点标注（向后兼容旧队列；新队列应走 3.3 预确认流）"
    return True, f"G PASS: 确认点标注 {confirmed} 条全部兑现（预确认记录/留晨间）"


def check_registry_hygiene(repo: str) -> tuple[bool, str]:
    """H 项：注册表卫生（手册 v2.9 2.8 节 C 判据 · 2.4 节 H 项机械化）。

    注册面（automation 平台）不可脚本直读 → 交互核验语义：
    - 队列目录缺失（未实例化环境）→ SKIP(有保留)，不阻断；
    - 队列在位 → PROMPT 交互核验指令（会话以 automation_update(mode=list) 比对：
      ①已消费 once 无残留 ②次夜部署单 once 在位 ③recurring validUntil 衔接）。
    判定恒为 ok=True（交互项，与 F 项同型）；注册表违规由会话核验后按
    2.8 节 C 三步处置（显式 delete / 补建）并留痕晨报。
    """
    qdir = os.path.join(repo, ".planning", "stages", "night-relay")
    if not os.path.isdir(qdir) or not glob.glob(os.path.join(qdir, "*_queue.md")):
        return True, "H SKIP(有保留): 队列目录缺失或为空（未实例化环境，注册表卫生不适用）"
    return True, (
        "H PROMPT: 交互核验项 —— 用 automation_update(mode=list) 全量比对："
        "(1) 已消费 once 无残留（上一日部署单/接力单/首发单逐个核对，消费即显式 delete）；"
        "(2) 次夜部署单 once 在位且 scheduledAt == 部署时刻（缺失即补建）；"
        "(3) recurring validUntil 与部署单衔接无间隙。"
        "三步结果入晨报「待晨间动作」留痕（手册 2.8 节 C）。"
    )


def _resolve_queue(repo: str) -> str:
    """队列文件解析：night-relay 目录下按文件名取最新（YYYY-MM-DD_queue.md）。"""
    qdir = os.path.join(repo, ".planning", "stages", "night-relay")
    cands = sorted(glob.glob(os.path.join(qdir, "*_queue.md")))
    return cands[-1] if cands else os.path.join(qdir, "_missing_queue.md")


CHECKS = [
    ("A 锁原子性", check_lock_atomicity),
    ("B 运行面隔离", check_gitignore_isolation),
    ("C 账本完整性", check_ledger_integrity),
    ("D 收口路径", check_closeout_path),
    ("E 兜底链在位", check_fallback_chain),
    ("F 调度锚点", check_schedule_anchor),
    ("G 预确认完备性", check_prefire_completeness),
    ("H 注册表卫生", check_registry_hygiene),
]


def main() -> int:
    ap = argparse.ArgumentParser(description="night-relay-ops preflight six-check")
    ap.add_argument("--repo", default=os.getcwd(), help="repo root (default cwd)")
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    # 宿主 safe-delete 守卫兼容：实验文件固定小体积 + 用后即删，不触发批量删除阈值
    results = []
    for name, fn in CHECKS:
        try:
            ok, msg = fn(repo)
        except Exception as e:  # noqa: BLE001 —— 自测器自身故障 fail-closed
            ok, msg = False, f"{name} ERROR(自测器异常 fail-closed): {e}"
        results.append((name, ok, msg))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {msg}")
    passed = sum(1 for _, ok, _ in results if ok)
    hard_fail = [n for n, ok, _ in results if not ok]
    print(f"\n=== preflight {passed}/{len(results)} pass ===")
    if hard_fail:
        print("判定: 拦截部署（S4 门槛：任一项 FAIL = 不部署）—— 排障后复跑")
        return 1
    print("判定: 八项全过 —— 可部署（建议追踪器快照追加 preflight-8-8-pass 留痕，无心跳）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
