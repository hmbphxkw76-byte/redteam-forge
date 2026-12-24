#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""增补区去重候选分析器（analyze-only，只读不写）。

为架构文档精简（增补区纯文字压缩）产出机械底稿：扫描 chapters 全部章节，在增补区
（llm-opt-supplement 标记块）内识别与基线区/其他章节重复或近重复的正文行段，输出
按章分组的候选清单。写回不归本工具：仍走既有人工一次确认 + 按章串行 +
lint_arch_refs.py 与 generate_arch_docs.py --check 双绿闸门。

判定口径（与 lint_arch_refs.py 对齐）：
- 硬保护行 = frontmatter / 标记行 / 标题行（含【原优化方案】装饰标题）/ 代码围栏内行
- 引用行不阻断候选：引用语义为「出现的引用须可解析」，纯删除不产生悬空引用
- 签名归一化仅用于比对：NFKC + casefold + 剥引用 token 与 md 装饰 + 折叠空白

算法：行级精确匹配（exact）+ 相邻二元 shingle（near），零阈值、零第三方依赖；
单趟索引 + 单趟查询，亚秒级，输出确定性（同输入同报告，可 diff 复验）。

用法：
  python scripts/dedup_supplement_report.py                 # 报告输出到 stdout
  python scripts/dedup_supplement_report.py --out 报告.md   # 落盘仅限 .planning/ 活区（禁 archive|spike）

退出码：0 正常（含零候选）| 1 结构异常 | 2 参数非法
"""
from __future__ import annotations

import argparse
import io
import os
import re
import sys
import unicodedata
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import generate_arch_docs as gen  # noqa: E402

MARKER_RE = re.compile(r"^\s*<!--\s*llm-opt-supplement:(start|end)\b")
HEAD_RE = re.compile(r"^#{1,6}\s")
CITE_RE = re.compile(r"§\s*\d+(?:\.\d+)*")
MD_RE = re.compile(r"[*_`>#|\-]+")
WS_RE = re.compile(r"\s+")
EXCERPT = 60
ZONE_CN = {"base": "基线区", "suppl": "增补区"}
# 与 lint_arch_refs.py 的 .planning 排除子目录对齐：报告禁落只读留存区
OUT_DENY_DIRS = {"archive", "spike"}


def read_text(path):
    with io.open(path, "r", encoding="utf-8") as fh:
        return fh.read().replace("\r\n", "\n").replace("\r", "\n")


def norm(line):
    s = CITE_RE.sub(" ", unicodedata.normalize("NFKC", line).casefold())
    return WS_RE.sub(" ", MD_RE.sub(" ", s)).strip()


def parse_chapter(path):
    """切分标记块并做行六分类；结构异常（不配对/嵌套/未闭合）进 errors。"""
    rows, errors, zone, fence = [], [], "base", False
    lines = read_text(path).split("\n")
    fm_open = lines[0].strip() == "---" if lines else False
    starts = ends = 0
    for i, raw in enumerate(lines, 1):
        kind, sig = "", ""
        if fm_open:
            kind = "fm"
            if i > 1 and raw.strip() == "---":
                fm_open = False
        elif fence:
            kind = "fence"
            if raw.lstrip().startswith("```"):
                fence = False
        else:
            m = MARKER_RE.match(raw)
            if m:
                kind = "marker"
                if m.group(1) == "start":
                    if zone == "suppl":
                        errors.append("L%d: start 标记嵌套" % i)
                    starts += 1
                    zone = "suppl"
                else:
                    if zone == "base":
                        errors.append("L%d: end 标记无配对 start" % i)
                    ends += 1
                    zone = "base"
            elif raw.lstrip().startswith("```"):
                kind, fence = "fence", True
            elif HEAD_RE.match(raw):
                kind = "head"
            else:
                sig = norm(raw)
                kind = "blank" if not sig else "text"
        cites = len(CITE_RE.findall(raw)) if kind == "text" else 0
        rows.append((i, raw, sig, zone if kind == "text" else "", kind, cites))
    if fm_open:
        errors.append("frontmatter 未闭合")
    if starts != ends:
        errors.append("标记不配对: start=%d end=%d" % (starts, ends))
    if fence:
        errors.append("代码围栏未闭合")
    return rows, errors


def build_index(all_rows):
    """单趟建双索引：整行签名 → 位置；相邻文本二元签名 → 前行位置。"""
    exact, pair = defaultdict(list), defaultdict(list)
    for fname in sorted(all_rows):
        prev = None
        for lineno, _, sig, zone, kind, _ in all_rows[fname]:
            if kind != "text":
                prev = None
                continue
            exact[sig].append((fname, lineno, zone))
            if prev is not None and prev[0] + 1 == lineno:
                pair[(prev[1], sig)].append((fname, prev[0], zone))
            prev = (lineno, sig)
    return exact, pair


def _pick(cands):
    """目标优选：基线区优先，其次文件序、行序——去重主方向是压缩回基线。"""
    return sorted(cands, key=lambda p: (0 if p[2] == "base" else 1, p[0], p[1]))[0]


def query(all_rows, exact, pair):
    """增补区逐行查询 → 相邻命中合并为段；cls=exact 要求段内全部行 exact。"""
    segs = []
    for fname in sorted(all_rows):
        rows = all_rows[fname]
        flagged = []
        for idx, (lineno, raw, sig, zone, kind, cites) in enumerate(rows):
            if kind != "text" or zone != "suppl":
                continue
            others = [p for p in exact[sig] if p[:2] != (fname, lineno)]
            tag, tgt = None, None
            if others:
                tag, tgt = "exact", _pick(others)
            else:
                near = []
                if idx > 0 and rows[idx - 1][4] == "text":
                    near += [p for p in pair[(rows[idx - 1][2], sig)]
                             if p[:2] != (fname, lineno - 1)]
                if not near and idx + 1 < len(rows) and rows[idx + 1][4] == "text":
                    near += [p for p in pair[(sig, rows[idx + 1][2])]
                             if p[:2] != (fname, lineno)]
                if near:
                    tag, tgt = "near", _pick(near)
            if tag:
                flagged.append((lineno, tag, cites, tgt, raw.strip()))
        runs = []
        for lineno, tag, cites, tgt, raw in flagged:
            if runs and lineno == runs[-1]["end"] + 1:
                r = runs[-1]
                r["end"], r["cites"] = lineno, r["cites"] + cites
                r["tags"] = r["tags"] + [tag]
                r["raws"].append(raw)
                if r["tgt"] is None:
                    r["tgt"] = tgt
            else:
                runs.append({"start": lineno, "end": lineno, "tags": [tag],
                             "cites": cites, "tgt": tgt, "raws": [raw]})
        for r in runs:
            r["cls"] = "exact" if all(t == "exact" for t in r["tags"]) else "near"
            segs.append((fname, r))
    return segs


def render(segs, stats, names):
    ex = [r for _, r in segs if r["cls"] == "exact"]
    ne = [r for _, r in segs if r["cls"] == "near"]
    exl = sum(r["end"] - r["start"] + 1 for r in ex)
    nel = sum(r["end"] - r["start"] + 1 for r in ne)
    out = ["# 增补区去重候选报告（analyze-only；写回须走人工确认 + 按章串行双绿闸门）", "",
           "语料：%d 章｜基线区 %d 行｜增补区 %d 行" % (len(names), stats["base"], stats["suppl"]),
           "候选：exact %d 段/%d 行（建议压缩）｜near %d 段/%d 行（需人工判读）" % (
               len(ex), exl, len(ne), nel)]
    quiet = [n for n in names if n not in {f for f, _ in segs}]
    cur = None
    for fname, r in segs:
        if fname != cur:
            cur = fname
            out += ["", "## %s" % fname]
        loc = ""
        if r["tgt"]:
            loc = " → %s#L%d（%s）" % (r["tgt"][0], r["tgt"][1],
                                       ZONE_CN.get(r["tgt"][2], r["tgt"][2]))
        out.append("- [%s] L%d-L%d（%d 行，含 %d 处引用）%s" % (
            r["cls"], r["start"], r["end"], r["end"] - r["start"] + 1,
            r["cites"], loc))
        first = r["raws"][0]
        out.append("  「%s」" % (first[:EXCERPT] + ("…" if len(first) > EXCERPT else "")))
    if quiet:
        out += ["", "零候选章节：%s" % "、".join(quiet)]
    out.append("")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="增补区去重候选分析（只读）")
    ap.add_argument("--out", default=None,
                    help="报告落盘路径（仅限 .planning/ 活区，禁 archive|spike）")
    args = ap.parse_args(argv)
    if args.out:
        full = os.path.normpath(os.path.abspath(args.out))
        parts = full.split(os.sep)
        if ".planning" not in parts:
            print("FAIL: --out 仅允许落在 .planning/ 下（SSOT 目录边界）", file=sys.stderr)
            return 2
        if OUT_DENY_DIRS & set(parts[parts.index(".planning") + 1:-1]):
            print("FAIL: --out 禁止落入 .planning/archive|spike（只读留存区，对齐 lint 排除集）",
                  file=sys.stderr)
            return 2
        if not os.path.isdir(os.path.dirname(full)):
            print("FAIL: --out 父目录不存在: %s" % os.path.dirname(full), file=sys.stderr)
            return 2
    names = list(gen.chapter_files())
    all_rows, stats, fatal = {}, {"base": 0, "suppl": 0}, []
    for name in names:
        rows, errors = parse_chapter(os.path.join(gen.CH_DIR, name))
        for r in rows:
            if r[4] == "text":
                stats[r[3]] += 1
        if errors:
            fatal.append("%s: %s" % (name, "; ".join(errors)))
        all_rows[name] = rows
    if fatal:
        print("FAIL: 结构异常——拒绝分析：\n" + "\n".join(fatal), file=sys.stderr)
        return 1
    exact, pair = build_index(all_rows)
    text = render(query(all_rows, exact, pair), stats, names)
    if args.out:
        with io.open(os.path.abspath(args.out), "w", encoding="utf-8") as fh:
            fh.write(text)
        print("报告已写入 %s" % args.out)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
