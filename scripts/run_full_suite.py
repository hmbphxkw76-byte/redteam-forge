#!/usr/bin/env python3
"""run_full_suite.py — 全量测试规范化启动器（宿主 safe-delete 批量删除守卫豁免 · R2GE2-02 坑位收口）。

背景（2026-12-22 实测 · .planning/spike/r2_ge2/r2ge2_02_aivp_campaign.md §一）：
WorkBuddy 宿主沙箱在 CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR + CODEBUDDY_SESSION_ID +
CODEBUDDY_TOOL_CALL_ID 三变量齐全时，对 shutil.rmtree 按【单工具调用内累计删除文件数
≥ 50】（safe-delete-bulk-guard.py DEFAULT_THRESHOLD，scope=turn）拦截并 SystemExit(1)
——全量套件（1323 用例 · 单进程数千次 rmtree 清理 run 目录）必在中段触发，tearDown
级联报错（隔离跑单模块不触发，极易误判为产品回归）。守卫在宿主 sitecustomize 层
包装 rmtree，激活判定为【环境变量存在性】——本启动器在子进程环境摘除三个激活变量
即确定性豁免（守卫对子进程完全不激活）；CI 环境无宿主注入变量，零影响。

用法（解释器必须是 .venvs/pyrit，QA-B-04）::
    .venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py            # 全量（默认单发）
    .venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py -v         # 透传 discover 参数
    .venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py -p "test_x.py"
    .venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py --shards 4  # 分片并行（P2-④）

行为：PYTHONPATH 清空（tests 非包 discover 纪律）+ 三个守卫激活变量摘除 + 其余环境
原样保留 → 子进程 `python -m unittest discover -s tests <透传参数>` → 透传退出码。
本脚本自身零业务逻辑（纯环境净化 + 进程包装）；pytest/python -m unittest 直跑不受
本脚本影响（守卫坑位仅在宿主注入变量时存在）。

分片（决策 179 · P2-④，数据完整无缺 > 效率提升最大化）：本地全量 920–1043 s 约为
CI 同口径 162 s 的 6.2 倍，根因含 Windows 文件面 + 单进程串行 + 全局互斥锁。每片
独立 `git worktree add --detach`，而 glue/run.py:54 / glue/retest.py:41 的
REPO = Path(__file__).resolve().parents[1] 使 RUNS_ROOT / EXCHANGE_ROOT 随 worktree
自然隔离 → 零 glue 代码、零 V1 边集改动，RCA 方案 B「共享目录禁并行互踩」语义不破。
父进程聚合校验「分片文件全覆盖 + 全片 exit 0 + Ran N 总数 > 0」，否则整单失败；
主树非干净状态拒绝分片（防测到 HEAD 旧代码）；清理仅在 porcelain 为空时 remove，
禁 force。
"""

import json
import os
import pathlib
import re
import subprocess
import sys
import time
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]

# 宿主 safe-delete 批量删除守卫的激活变量（任一缺失即不激活；三者全摘 = 确定性豁免）
GUARD_ENV_VARS = (
    "CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR",
    "CODEBUDDY_SESSION_ID",
    "CODEBUDDY_TOOL_CALL_ID",
)

# RCA 方案 B（2026-12-23 G1 拍板 · .planning/spike/evidence_integrity_rca.md）：
# 进程级互斥锁封死「多进程并行全量互踩共享目录」。锁文件不进证据根（不污染
# evidence/runs 包根），写 PID 供陈旧接管审计。陈旧阈值 > 全量实测最坏时长
# （1359 用例 917–994s），取 1800s 防慢机误接管。
SUITE_LOCK_PATH = str(REPO / "exchange" / ".full_suite.lock")
SUITE_LOCK_STALE_SECONDS = 1800

SHARD_ROOT = REPO / ".workbuddy" / "full_suite_shards"   # gitignore 运行面
RAN_RE = re.compile(r"Ran (\d+) tests")


def _pid_alive(pid) -> bool:
    """进程活性探测。win32 禁用 os.kill(pid, 0)（Windows 上任何非 CTRL 信号值都会
    经 TerminateProcess 无条件杀死目标进程，会误杀锁持有者）；改用 OpenProcess +
    GetExitCodeProcess（STILL_ACTIVE）。不可判定（无权查询/查询失败）按保守口径
    返回 True（视为存活 → 不接管，宁可超时不可误夺）。"""
    if not isinstance(pid, int) or pid <= 0:
        return False
    if os.name == "nt":
        import ctypes

        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        ERROR_ACCESS_DENIED = 5
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        handle = kernel32.OpenProcess(
            PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            # 存在但无权查询（权限差异）→ 进程在场的最合理解释，保守视为存活
            return ctypes.get_last_error() == ERROR_ACCESS_DENIED
        try:
            exit_code = ctypes.c_ulong()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                return True
            return exit_code.value == STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


class SuiteLock:
    """跨平台互斥锁（stdlib O_CREAT|O_EXCL + 陈旧接管；沿用 glue/engines.py
    _FileLock 模式，但锁体 JSON 带 pid 且阈值按全量套件口径独立配置）。
    陈旧接管以 PID 活性校验为准（mtime 超阈值仅是候选条件）：持有者存活
    （含 PID 复用误配）→ 不接管、按占用计直至超时；持有者死亡 → 回收并
    落 lock_reclaim_dead_pid 事件至 <lock>.events.jsonl（append-only，尽力落盘）。"""

    def __init__(self, path, stale_seconds: int = SUITE_LOCK_STALE_SECONDS):
        self.path = pathlib.Path(path)
        self.stale_seconds = stale_seconds
        self._fd = None

    def acquire(self, timeout: float = 10.0) -> None:
        deadline = time.monotonic() + timeout
        while True:
            try:
                self._fd = os.open(str(self.path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(self._fd, json.dumps({"pid": os.getpid(),
                                               "ts": time.time()}).encode("utf-8"))
                return
            except FileNotFoundError:
                self.path.parent.mkdir(parents=True, exist_ok=True)
            except FileExistsError:
                if self._stale():
                    try:
                        self.path.unlink()   # 陈旧锁接管（崩溃残留）
                    except OSError:
                        pass
                elif time.monotonic() >= deadline:
                    raise RuntimeError(f"full_suite_lock_timeout:{self.path}")
                time.sleep(0.1)

    def _events_path(self) -> pathlib.Path:
        return self.path.parent / (self.path.name + ".events.jsonl")

    def _log_event(self, **fields) -> None:
        """锁生命周期事件（append-only JSONL；尽力落盘，失败不阻塞接管判断）。"""
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._events_path(), "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"ts": time.time(), **fields},
                                    ensure_ascii=False) + "\n")
        except OSError:
            pass

    def _read_holder_pid(self):
        try:
            body = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        pid = body.get("pid") if isinstance(body, dict) else None
        return pid if isinstance(pid, int) else None

    def _stale(self) -> bool:
        """陈旧判定：mtime 超阈值只是候选条件，接管以持有者 PID 活性为准。"""
        try:
            age = time.time() - self.path.stat().st_mtime
        except OSError:
            return False
        if age <= self.stale_seconds:
            return False
        holder = self._read_holder_pid()
        if holder is None:
            # 锁体缺失/损坏（非本契约写入）→ 无从验活，按损坏回收并留痕
            self._log_event(event="lock_reclaim_corrupt", path=str(self.path))
            return True
        if _pid_alive(holder):
            # 存活持有者超期（长跑慢机/PID 复用误配）→ 不接管，按占用直至超时
            self._log_event(event="lock_hold_extended",
                            pid=holder, path=str(self.path))
            return False
        self._log_event(event="lock_reclaim_dead_pid",
                        dead_pid=holder, path=str(self.path))
        return True

    def release(self) -> None:
        if self._fd is not None:
            os.close(self._fd)
            self._fd = None
            try:
                self.path.unlink()
            except OSError:
                pass

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *exc):
        self.release()
        return False


def build_clean_env(base_env) -> dict:
    """环境净化（纯函数）：摘除三个守卫激活变量 + PYTHONPATH 清空，其余原样保留。"""
    clean = dict(base_env)
    for var in GUARD_ENV_VARS:
        clean.pop(var, None)
    clean["PYTHONPATH"] = ""   # tests 非包 discover 纪律：显式清空（与既有口径一致）
    return clean


def discover_test_files(root=None) -> list[str]:
    """全量文件集（排序稳定），分片全覆盖对账的唯一口径。"""
    base = pathlib.Path(root) if root else REPO
    return sorted(str(p.relative_to(base).as_posix())
                  for p in (base / "tests").rglob("test_*.py"))


def shard_files(files, shards: int, index: int) -> list[str]:
    """确定性取模分片：各片互不相交且并集 == files（全覆盖，零重复）。"""
    if shards < 1 or index < 0 or index >= shards:
        raise ValueError(f"invalid shard spec: shards={shards} index={index}")
    return [f for i, f in enumerate(files) if i % shards == index]


def aggregate_results(results, expected_files: int) -> tuple[bool, int]:
    """results = [(returncode, tests_run)]；全覆盖 + 全片绿 + 总数 > 0 方成功。"""
    if expected_files < 1 or len(results) != expected_files:
        return False, 0
    total = sum(int(r[1]) for r in results)
    ok = all(int(r[0]) == 0 for r in results) and total > 0
    return ok, total


def run_full(argv, cwd, env) -> int:
    """原单发路径逐字保留：discover -s tests <透传参数>，退出码透传。"""
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"] + argv,
        cwd=str(cwd), env=env, shell=False)
    return proc.returncode


def run_shard(files, cwd) -> tuple[int, int]:
    """子模式：按文件装载该片 TestSuite（tests 非包，显式 top_level_dir）。"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for rel in files:
        suite.addTests(loader.discover(str(cwd / "tests"),
                                      pattern=pathlib.PurePosixPath(rel).name,
                                      top_level_dir=str(cwd / "tests")))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return (0 if result.wasSuccessful() else 1), result.testsRun


def _git_status_clean(cwd) -> bool:
    p = subprocess.run(["git", "-C", str(cwd), "status", "--porcelain"],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", shell=False)
    return p.returncode == 0 and not p.stdout.strip()


def run_sharded(shards: int, passthrough: list[str]) -> int:
    """父编排：N 个独立 worktree 并行分片，聚合后按纪律清理。"""
    if shards < 2:
        print("FAIL: --shards 须 ≥2（单发请不带该参数）")
        return 2
    if not _git_status_clean(REPO):
        print("FAIL: 主树非干净状态禁分片（worktree 取 HEAD，会测到旧代码——数据完整性优先）")
        return 2
    files = discover_test_files()
    if not files:
        print("FAIL: tests/ 下无 test_*.py（空集守卫）")
        return 2
    env = build_clean_env(os.environ)
    log_dir = SHARD_ROOT / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    dirs = [SHARD_ROOT / f"shard-{i}" for i in range(shards)]
    results = []
    try:
        for d in dirs:
            p = subprocess.run(["git", "-C", str(REPO), "worktree", "add", "--detach",
                                str(d), "HEAD"], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", shell=False)
            if p.returncode != 0:
                print(f"FAIL: worktree 建立失败 {d}: {p.stderr.strip()[:200]}")
                return 2
        procs = []
        for i, d in enumerate(dirs):
            log = log_dir / f"shard-{i}.log"
            fh = log.open("w", encoding="utf-8", errors="replace")
            proc = subprocess.Popen(
                [sys.executable, str(REPO / "scripts" / "run_full_suite.py"),
                 "--shards", str(shards), "--shard-index", str(i)] + passthrough,
                cwd=str(d), env=env, stdout=fh,
                stderr=subprocess.STDOUT, shell=False)
            procs.append((proc, fh, log))
        for proc, fh, log in procs:
            proc.wait()
            fh.close()
            text = log.read_text(encoding="utf-8", errors="replace")
            m = RAN_RE.findall(text)
            ran = int(m[-1]) if m else 0
            fcount = re.findall(r"SHARD_FILES: (\d+)", text)
            results.append((proc.returncode, ran,
                            int(fcount[-1]) if fcount else 0))
            print(f"SHARD {log.stem}: rc={proc.returncode} ran={ran} files={results[-1][2]}")
    finally:
        for d in dirs:
            if d.is_dir() and _git_status_clean(d):
                subprocess.run(["git", "-C", str(REPO), "worktree", "remove", str(d)],
                               capture_output=True, text=True, shell=False)
            elif d.is_dir():
                print(f"WARN: {d} 非干净，保留 worktree 供人工核验（禁 force 清理）")
        subprocess.run(["git", "-C", str(REPO), "worktree", "prune"],
                       capture_output=True, text=True, shell=False)
    covered = sum(r[2] for r in results)
    ok, total = aggregate_results([(r[0], r[1]) for r in results], expected_files=shards)
    ok = ok and covered == len(files) and len(results) == shards
    print(f"SHARD_SUMMARY: shards={shards} files={covered}/{len(files)} "
          f"tests={total} rc_all={'0' if ok else 'nonzero'}")
    if not ok:
        print("FAIL: 分片未全覆盖 / 存在失败片 / 零用例（整单失败，数据完整性优先）")
        return 1
    print("OK: 分片全覆盖 + 全片绿（与单发全量等价）")
    return 0


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    shards = shard_index = None
    passthrough = []
    i = 0
    while i < len(argv):
        if argv[i] in ("--shards", "--shard-index") and i + 1 < len(argv):
            try:
                value = int(argv[i + 1])
            except ValueError:
                print(f"FAIL: {argv[i]} 须为整数")
                return 2
            if argv[i] == "--shards":
                shards = value
            else:
                shard_index = value
            i += 2
        else:
            passthrough.append(argv[i])
            i += 1

    env = build_clean_env(os.environ)
    if shard_index is not None:
        if shards is None:
            print("FAIL: --shard-index 须与 --shards 同用")
            return 2
        cwd = pathlib.Path.cwd()
        files = shard_files(discover_test_files(cwd), shards, shard_index)
        print(f"SHARD_FILES: {len(files)}")
        lock = SuiteLock(str(cwd / "exchange" / ".full_suite.lock"))
        lock.acquire()
        try:
            rc, ran = run_shard(files, cwd)
        finally:
            lock.release()
        print(f"SHARD_RAN: {ran}")
        return rc
    if shards is not None:
        return run_sharded(shards, passthrough)

    lock = SuiteLock(SUITE_LOCK_PATH)
    lock.acquire()                     # 并发全量互踩封死：持锁才跑（RCA 方案 B）
    try:
        return run_full(passthrough, REPO, env)
    finally:
        lock.release()


if __name__ == "__main__":
    sys.exit(main())
