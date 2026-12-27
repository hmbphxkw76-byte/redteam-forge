#!/usr/bin/env python3
"""ci_test_selector.py — CI 步骤 A 影响面分层选测载体（决策 179 · P2-①/③ 配套）。

背景（2026-12-27 实测）：`ci.yml:108` 步骤名「单元级测试全量（QA-B-03 + V14 单点 +
R5/R9 枚举/snake_case + V11/V7/V9/V1 单测级）」实际执行完整
`python -m unittest discover -s tests -v`（1801 用例 / 均值 140.9 s，占 static-checks
94%）。`c738a5b` 的 QA-B-03 裁决把 schema 校验器落在 `tests/`，CI 只能靠全量 discover
覆盖；用例数自 94 增至 1801 后步骤名与命令长期失配。

设计（数据完整无缺 > 对齐最佳实践 > 效率提升最大化）：
- Tier-0（纯 .planning/** 或 *.md 的文档/台账类变更）→ 常驻快速集 FAST_TEST_FILES，
  精确覆盖步骤名所列验收项；V2/G1/G8/版本号/validate_skill/V16 六道静态门禁不变。
- Tier-2（glue/config/tests/scripts/.github/.agents/rules/commands/agents/evidence 或
  任何未识别路径）→ 逐字保留原 `discover -s tests -v` 命令，用例数零缩水。
- fail-closed：空 diff、未知路径、路径逃逸、git 失败、未知参数一律回退 Tier-2；
  不引入 paths 过滤、不产生 skipped required check、四 job 与四条必检零变化。

用法（CI 静态 job，宿主解释器即可，stdlib only）::
    python scripts/ci_test_selector.py --tier auto --base origin/main --head HEAD
    python scripts/ci_test_selector.py --tier fast
    python scripts/ci_test_selector.py --tier auto --base X --head HEAD --print-files
"""

from __future__ import annotations

import argparse
import os
import pathlib
import subprocess
import sys
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
TESTS_DIR = REPO / "tests"

# 步骤名所列验收项的常驻载体（逐字对齐 ci.yml:108 名称，禁止臆造路径）
FAST_TEST_FILES = (
    "engines/test_engines_schema.py",          # QA-B-03 + V14 前置 + R5/R9 枚举/snake_case
    "entry/test_mcp_target_schema.py",         # target_schema 单点
    "orchestration/test_contract_schemas.py",  # V11/V7/V9 契约 schema
    "entry/test_scope.py",                     # V11 scope fail-closed
    "evidence/test_integration_verify.py",     # V1 边集
    "governance/test_full_suite_runner.py",    # 全量启动器契约（含分片）
    "governance/test_ci_efficiency.py",        # 选测/闭包载体契约
)

# 代码/行为面：任何命中即全量（数据完整性优先）
CODE_PREFIXES = (
    "glue/", "config/", "tests/", "scripts/", ".github/", ".agents/",
    "rules/", "commands/", "agents/", "evidence/",
)

# 文档/台账面：仅这两类可走快速集
DOC_ONLY_PREFIX = ".planning/"


def changed_files(base: str, head: str = "HEAD", cwd=None) -> list[str] | None:
    """`git diff --name-only base...head`；任何失败返回 None（调用方回退全量）。"""
    if not base:
        return None
    try:
        proc = subprocess.run(
            ["git", "diff", "--name-only", f"{base}...{head}"],
            cwd=str(cwd or REPO), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=60, shell=False)
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def classify_paths(paths) -> tuple[str, str]:
    """影响面 → (层级, 判定理由)；无法确定一律 'full'（fail-closed，禁静默跳过回归）。"""
    if not paths:
        return "full", "fail-closed full (no/unknown diff)"
    for raw in paths:
        p = str(raw).replace("\\", "/").strip()
        parts = pathlib.PurePosixPath(p).parts
        if not p or p.startswith("/") or ".." in parts:
            return "full", "fail-closed full (invalid/escape path)"
        if p.startswith(CODE_PREFIXES):
            return "full", "code-impact full"
        if p.endswith(".md"):
            continue
        if p.startswith(DOC_ONLY_PREFIX):
            # P4 收紧：.planning/** 下仅 .md 是文档面；治理脚本（skills/*/scripts/*.py）、
            # jsonl 账本等非 .md 是可执行/数据面，必须全量（禁静默跳过治理回归）。
            return "full", "code-impact full (planning non-md)"
        return "full", "fail-closed full (unrecognized path)"
    return "fast", "doc-only diff"


def select_tier(paths) -> str:
    return classify_paths(paths)[0]


def full_command(sys_executable: str = None) -> list[str]:
    """Tier-2 命令逐字对齐原 CI 步骤（零漏测口径）。"""
    return [sys_executable or sys.executable, "-m", "unittest", "discover",
            "-s", "tests", "-v"]


def run_fast(rel_files=FAST_TEST_FILES, start_dir=None) -> tuple[int, int]:
    """按文件装载常驻快速集（tests 非包：top_level_dir 显式指定）。"""
    base = pathlib.Path(start_dir) if start_dir else TESTS_DIR
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for rel in rel_files:
        pattern = pathlib.PurePosixPath(rel).name
        suite.addTests(loader.discover(str(base), pattern=pattern,
                                      top_level_dir=str(base)))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return (0 if result.wasSuccessful() else 1), result.testsRun


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="CI impact-based unittest tier selector")
    ap.add_argument("--tier", choices=("auto", "fast", "full"), default="auto")
    ap.add_argument("--base", default=None, help="PR: origin/<base_ref>; push: event.before")
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--print-files", action="store_true",
                    help="仅打印选定文件集，不执行测试（供 CI 证据对账）")
    args = ap.parse_args(list(sys.argv[1:] if argv is None else argv))

    paths = None
    if args.tier == "auto":
        paths = changed_files(args.base, args.head)
        tier, reason = classify_paths(paths)
        print(f"SELECTOR: tier={tier} changed={len(paths) if paths is not None else 'N/A'} "
              f"reason={reason}")
    else:
        tier = args.tier
        print(f"SELECTOR: tier={tier} (explicit)")

    if tier == "fast":
        print("SELECTOR_FILES: " + ", ".join(FAST_TEST_FILES))
        if args.print_files:
            return 0
        rc, ran = run_fast()
        print(f"SELECTOR_RAN: {ran} tests (fast tier)")
        return rc

    print("SELECTOR_FILES: FULL_DISCOVER (1801 baseline, zero shrink)")
    if args.print_files:
        return 0
    env = dict(os.environ)
    env["PYTHONPATH"] = ""   # 与 run_full_suite.py 同口径，tests 非包 discover 纪律
    return subprocess.run(full_command(), cwd=str(REPO), env=env, shell=False).returncode


if __name__ == "__main__":
    sys.exit(main())
