#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""docs/architecture 生成器与版本一致性工具（ARCH-SSOT-001 · v7.0 治理契约一部分）。

用法：
  python scripts/generate_arch_docs.py             # 组装 chapters/ -> dist/merged_full.md
  python scripts/generate_arch_docs.py --check    # 重组装比对 + 版本三处一致（漂移 => exit 1）
  python scripts/generate_arch_docs.py --sync-version  # 显式确认后同步 AGENTS.md 头部版本行

行为契约（docs/architecture/chapters/08_acceptance_ci.md §8.3，v7.0）：
  - dist/merged_full.md = 生成物，禁手改；组装 = 章文件 frontmatter 剥离后按 § 号顺序拼接，
    版本行注入自 INDEX.md 版本行（plan: vX.Y | 日期）。
  - 版本三处一致 = INDEX.md = AGENTS.md 头部 = dist 头部；本脚本校验并可显式同步 AGENTS.md。
仅 stdlib；不读取仓库外路径（G8 口径）。
"""
from __future__ import annotations

import argparse
import io
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCH = os.path.join(REPO, "docs", "architecture")
CH_DIR = os.path.join(ARCH, "chapters")
DIST_PATH = os.path.join(ARCH, "dist", "merged_full.md")
INDEX_PATH = os.path.join(ARCH, "INDEX.md")
AGENTS_PATH = os.path.join(REPO, "AGENTS.md")

VERSION_RE = re.compile(r"plan:\s*v(\d+(?:\.\d+)+)\s*\|\s*(\d{4}-\d{2}-\d{2})")
FRONTMATTER_RE = re.compile(r"^---\n.*?\n---\n", re.S)
CH_FILE_RE = re.compile(r"^(\d{2})_[a-z0-9_]+\.md$")


def fail(msg):
    sys.stderr.write("FAIL: %s\n" % msg)
    sys.exit(1)


def read_text(path):
    with io.open(path, "r", encoding="utf-8") as fh:
        return fh.read().replace("\r\n", "\n").replace("\r", "\n")


def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def index_version_line():
    m = VERSION_RE.search(read_text(INDEX_PATH))
    if not m:
        fail("INDEX.md 缺 'plan: vX.Y | 日期' 版本行")
    return "v" + m.group(1), m.group(2)


def agents_version():
    head = "\n".join(read_text(AGENTS_PATH).split("\n")[:6])
    m = re.search(r"plan:\s*v(\d+(?:\.\d+)+)", head)
    if not m:
        fail("AGENTS.md 头部缺 plan: vX.Y 版本行")
    return "v" + m.group(1)


def chapter_files():
    names = sorted(n for n in os.listdir(CH_DIR) if CH_FILE_RE.match(n))
    if not names:
        fail("chapters/ 无章文件")
    nums = [CH_FILE_RE.match(n).group(1) for n in names]
    if nums != ["%02d" % i for i in range(13)]:
        fail("chapters/ 编号非 00-12 连续：%s" % names)
    return names


def strip_frontmatter(text):
    m = FRONTMATTER_RE.match(text)
    return text[m.end():] if m else text


def assemble(version, date):
    """组装 dist 全文：头部（版本行）+ 13 章正文（frontmatter 剥离）以 --- 分隔。"""
    header = [
        "# redteam-forge 架构方案（合并全文）",
        "",
        "> plan: %s | %s | SSOT: docs/architecture/INDEX.md | 本文件为生成物"
        "（scripts/generate_arch_docs.py 产出），禁手改；重组装 diff 校验由 CI "
        "arch-docs-consistency job 强制" % (version, date),
    ]
    bodies = []
    for name in chapter_files():
        body = strip_frontmatter(read_text(os.path.join(CH_DIR, name))).strip("\n")
        if not body:
            fail("章文件 %s 正文为空" % name)
        bodies.append(body)
    return "\n\n".join(["\n".join(header)] + bodies) + "\n"


def cmd_write():
    version, date = index_version_line()
    write_text(DIST_PATH, assemble(version, date))
    sys.stdout.write("OK: dist/merged_full.md 已组装（plan: %s）\n" % version)
    return 0


def cmd_check():
    version, date = index_version_line()
    expected = assemble(version, date)
    if not os.path.exists(DIST_PATH):
        fail("dist/merged_full.md 不存在（先运行 generate_arch_docs.py）")
    actual = read_text(DIST_PATH)
    if actual != expected:
        sys.stderr.write(
            "FAIL: dist/merged_full.md 与 chapters/ 重组装不一致（dist 被手改或未重组装）\n")
        return 1
    av = agents_version()
    if not (version == av):
        sys.stderr.write(
            "FAIL: 版本不一致——INDEX.md %s != AGENTS.md 头部 %s\n" % (version, av))
        return 1
    sys.stdout.write("OK: 重组装 diff 为空；版本三处一致（INDEX = AGENTS 头部 = dist 头部 = %s）\n"
                     % version)
    return 0


def cmd_sync_version():
    version, _ = index_version_line()
    av = agents_version()
    if av == version:
        sys.stdout.write("OK: AGENTS.md 头部已是 %s，无需同步\n" % version)
        return 0
    lines = read_text(AGENTS_PATH).split("\n")
    for i, ln in enumerate(lines[:6]):
        new = re.sub(r"plan:\s*v\d+(?:\.\d+)+", "plan: " + version, ln, count=1)
        if new != ln:
            lines[i] = new
            write_text(AGENTS_PATH, "\n".join(lines))
            sys.stdout.write("OK: AGENTS.md 头部版本行已同步 %s -> %s（显式 --sync-version）\n"
                             % (av, version))
            return 0
    fail("AGENTS.md 头部未找到可替换的版本行")


def main(argv=None):
    ap = argparse.ArgumentParser(description="docs/architecture 生成器与版本一致性工具")
    ap.add_argument("--check", action="store_true", help="重组装比对 + 版本一致校验")
    ap.add_argument("--sync-version", action="store_true",
                    help="显式确认后将 AGENTS.md 头部版本行同步为 INDEX 版本")
    args = ap.parse_args(argv)
    if args.check:
        return cmd_check()
    if args.sync_version:
        return cmd_sync_version()
    return cmd_write()


if __name__ == "__main__":
    sys.exit(main())
