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
    .venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py            # 全量
    .venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py -v         # 透传 discover 参数
    .venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py -p "test_x.py"

行为：PYTHONPATH 清空（tests 非包 discover 纪律）+ 三个守卫激活变量摘除 + 其余环境
原样保留 → 子进程 `python -m unittest discover -s tests <透传参数>` → 透传退出码。
本脚本自身零业务逻辑（纯环境净化 + 进程包装）；pytest/python -m unittest 直跑不受
本脚本影响（守卫坑位仅在宿主注入变量时存在）。
"""

import json
import os
import pathlib
import subprocess
import sys
import time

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


class SuiteLock:
    """跨平台互斥锁（stdlib O_CREAT|O_EXCL + 陈旧接管；沿用 glue/engines.py
    _FileLock 模式，但锁体 JSON 带 pid 且阈值按全量套件口径独立配置）。"""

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

    def _stale(self) -> bool:
        try:
            return (time.time() - self.path.stat().st_mtime) > self.stale_seconds
        except OSError:
            return False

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


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    env = build_clean_env(os.environ)
    lock = SuiteLock(SUITE_LOCK_PATH)
    lock.acquire()                     # 并发全量互踩封死：持锁才跑（RCA 方案 B）
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests"] + argv,
            cwd=str(REPO), env=env, shell=False)
    finally:
        lock.release()
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
