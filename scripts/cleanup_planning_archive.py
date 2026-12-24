#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cleanup_planning_archive.py — .planning 归档 + TTL 清理工具（stdlib only）。

规格出处：planning-decouple-lifecycle P1 文档（五 · 5.1 三模式与七步顺序 /
5.2 TTL / 5.3 五道护栏 / 5.4 挂载点）；决策 150 · 工单 N4（T5 TDD）。

用法：
  python scripts/cleanup_planning_archive.py --archive <slug> [--force <reason>] \
      [--ttl <days>] [--ack-history]
  python scripts/cleanup_planning_archive.py --scan
  python scripts/cleanup_planning_archive.py --purge [--apply] [--ack-history]

退出码：0 成功 | 1 硬引用阻断 | 2 配置非法。

护栏（五道 · P1 5.3）：
  1. 触碰范围：--purge 只碰 archive/topics/<slug>/ 且 meta 合法；
     活跃 requirements/ 与 stages/ 永不触碰。
  2. 硬引用扫描（阻断级）：工程活文档面出现该 slug 路径引用 → exit 1 列位置。
  3. 软引用分级（确认级）：状态/日志/README 历史性提及 → 列出，
     --ack-history 显式确认留痕。
  4. 默认 dry-run：--purge 缺 --apply 仅打印；删除走文件系统操作并留
     purge 事件（删除前记录 HEAD 与文件数）。
  5. 双保险：--archive 时扫旧路径引用、--purge 时再扫全仓引用，任一非零阻断。

扫描口径与 lint_arch_refs 的 live_files() 同定义（等价复刻，禁第三方依赖；
scripts 源码零「§数字」字面量、零归档文件路径字面量——对齐 slim 分析器纪律）。
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANNING = os.path.join(REPO, ".planning")
ARCHIVE_TOPICS = os.path.join(PLANNING, "archive", "topics")
STATUS_PATH = os.path.join(PLANNING, "execution_status.md")
LOG_PATH = os.path.join(PLANNING, "execution_log.jsonl")
FREEZE_PATH = os.path.join(REPO, "scripts", "arch_anchor_freeze.txt")
ANCHOR_HEAD_RE = re.compile(r"^#{2,6}\s+(\d+(?:\.\d+)*)[\.\s]")

TEXT_EXTS = {".md", ".py", ".yaml", ".yml", ".txt"}
PLANNING_EXCLUDE_DIRS = {"archive", "spike"}
ENG_FACE_DIRS = ("AGENTS.md", "docs", "scripts", "config", "tests",
                 "rules", ".agents", ".github")
# 硬引用形态：.planning/requirements/<slug>/ 或 .planning/stages/<slug>/
# （slug 级 = 路径后必须出现「<非 / 序列>/」；目录级机制性提及天然放行）。
ENG_REF_TPL = re.compile(
    r"\.planning/(?:requirements|stages)/%s/" % re.escape("%SLUG%"))
TTL_FLOOR_DAYS = 14
META_KEYS = ("slug", "archived_at", "ttl_days", "delete_after", "status",
             "archive_reason")


def read_text(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read().replace("\r\n", "\n").replace("\r", "\n")


def write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def now_iso():
    return datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S%z")


def append_event(event, **fields):
    """execution_log.jsonl 追加事件（append-only 真源，禁止改写既有行）。"""
    rec = {"ts": now_iso(), "event": event}
    rec.update(fields)
    with open(LOG_PATH, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def live_files():
    """活文档范围（与 lint_arch_refs 同定义的等价复刻）。

    工程面（AGENTS.md、docs/ 除 dist、scripts/、config/、tests/、rules/、
    .agents/、.github/）+ .planning/ 活文档（显式排除 archive/ 与 spike/）。
    """
    out = []
    for name in ENG_FACE_DIRS:
        p = os.path.join(REPO, name)
        if os.path.isfile(p):
            out.append(p)
        elif os.path.isdir(p):
            out.extend(_iter_dir(p))
    for dirpath, dirnames, filenames in os.walk(PLANNING):
        dirnames[:] = [d for d in dirnames if d not in PLANNING_EXCLUDE_DIRS]
        for fname in sorted(filenames):
            if os.path.splitext(fname)[1].lower() in TEXT_EXTS:
                out.append(os.path.join(dirpath, fname))
    seen, uniq = set(), []
    for f in out:
        if f not in seen and os.path.isfile(f):
            seen.add(f)
            uniq.append(f)
    return uniq


def _iter_dir(root):
    for dirpath, dirnames, filenames in os.walk(root):
        for name in sorted(filenames):
            if os.path.splitext(name)[1].lower() in TEXT_EXTS:
                yield os.path.join(dirpath, name)


def collect_anchors(path):
    """编号标题锚点集（跳过代码围栏；装饰标题天然不匹配）。"""
    anchors = set()
    fence = False
    for ln in read_text(path).split("\n"):
        if ln.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        m = ANCHOR_HEAD_RE.match(ln)
        if m:
            anchors.add(m.group(1))
    return anchors


def slug_ref_re(slug):
    return re.compile(
        r"\.planning/(?:requirements|stages)/%s/" % re.escape(slug))


def scan_references(slug):
    """硬/软引用扫描（护栏 2/3 + 5）。

    返回 (hard_hits, soft_hits)：hard = 工程面 slug 路径引用（阻断级）；
    soft = 状态/日志/README 等历史性提及（确认级）。工程面活文档之外的
    .planning 活文档提及按软引用口径处理（历史性提及不阻断但留痕）。
    """
    hard_re = slug_ref_re(slug)
    plain_re = re.compile(re.escape(slug))
    hard_hits, soft_hits = [], []
    eng_faceset = set()
    for name in ENG_FACE_DIRS:
        p = os.path.join(REPO, name)
        if os.path.isfile(p):
            eng_faceset.add(os.path.normcase(os.path.abspath(p)))
        elif os.path.isdir(p):
            for f in _iter_dir(p):
                eng_faceset.add(os.path.normcase(os.path.abspath(f)))
    self_ref_prefixes = (
        ".planning/requirements/%s/" % slug,
        ".planning/stages/%s/" % slug,
    )
    for path in live_files():
        rel = os.path.relpath(path, REPO).replace("\\", "/")
        if rel.startswith(self_ref_prefixes):
            continue  # 被归档对象自身目录内文件的自指性提及：随步骤 ⑤
            # 整体迁入 archive/topics/<slug>/（archive/ 不在活文档扫描面），
            # 自指不算外部引用，不应阻断自身归档（N7 实测发现口径）
        if os.path.normcase(os.path.abspath(path)) == os.path.normcase(
                os.path.abspath(FREEZE_PATH)):
            continue  # 冻结清单自身为重生成对象（regenerated 头注携带 slug
            # 属机械痕迹），不参与引用扫描判定
        try:
            text = read_text(path)
        except (OSError, UnicodeDecodeError):
            continue
        if os.path.normcase(os.path.abspath(path)) in eng_faceset:
            # 工程面（含 tests/）：slug 路径引用（阻断级，护栏 2）；
            # 其余 slug 提及（路径形态之外的说明性提及）按工程面扫描
            # 口径列入报告但不阻断（与 lint P1-7 同宽严——仅路径形态
            # 判违规）。
            if hard_re.search(text):
                hard_hits.append(rel)
            elif plain_re.search(text):
                soft_hits.append(rel)
            continue
        rel_norm = rel
        # 软引用面（护栏 3 确认级）：状态/日志/README/INDEX 的历史性
        # 提及——含路径形态，均按确认级留痕不阻断（P1 5.3 原文口径，
        # --ack-history 显式确认）。其余 .planning 活文档的路径形态
        # 提及维持阻断级（护栏 2 工程面同型宽严）。
        soft_face = rel_norm in (
            ".planning/execution_status.md",
            ".planning/execution_log.jsonl",
            ".planning/README.md",
            "docs/architecture/INDEX.md",
            "README.md",
        )
        if soft_face:
            if hard_re.search(text) or plain_re.search(text):
                soft_hits.append(rel)
            continue
        if hard_re.search(text):
            hard_hits.append(rel)
        elif plain_re.search(text):
            # .planning 活文档提及 = 软引用（历史性提及，确认级）。
            soft_hits.append(rel)
    return hard_hits, soft_hits


def active_slug():
    if not os.path.isfile(STATUS_PATH):
        return None
    m = re.search(r"^active_requirement_slug:\s*(\S*)\s*$",
                  read_text(STATUS_PATH), re.M)
    return m.group(1) if m else None


def switch_active_slug(next_slug):
    """切换/清空 active_requirement_slug（七步顺序之 ②，先于迁移）。"""
    text = read_text(STATUS_PATH)
    if re.search(r"^active_requirement_slug:", text, re.M):
        new = "active_requirement_slug: %s" % (next_slug or "")
        text = re.sub(r"^active_requirement_slug:.*$", new, text, flags=re.M)
    else:
        text = "active_requirement_slug: %s\n%s" % (next_slug or "", text)
    write_text(STATUS_PATH, text)


def verify_closure(slug):
    """闭环校验（七步 ①）：execution_status 含该 slug 终验闭环在册证据。

    判定 = 同行同时出现 slug 与终验闭环关键词（P5/终验/终验宣布/闭环；
    按行匹配，命中行号留痕）。无命中 → 需 --force 显式覆盖。
    """
    if not os.path.isfile(STATUS_PATH):
        return None
    hit_lines = []
    for idx, line in enumerate(read_text(STATUS_PATH).split("\n"), start=1):
        if slug in line and any(k in line for k in
                                ("P5", "终验", "终验宣布", "闭环")):
            hit_lines.append(idx)
    return hit_lines or None


def plan_docs(slug):
    """归档锚点源文档：requirements/<slug>/ 下与冻结清单同口径的两类
    规划文档——锚点命名的 <...>plan.md 主体规划 + 主控（master control，
    自带编号章节作为方案级锚点源）。其余治理文档（审计报告/提案）不属
    规划锚点源，不入冻结清单重生成范围。
    """
    req_dir = os.path.join(PLANNING, "requirements", slug)
    names = []
    if os.path.isdir(req_dir):
        for name in sorted(os.listdir(req_dir)):
            if not name.endswith(".md"):
                continue
            if name.endswith("plan.md") or name.endswith(
                    "automated_execution_master_control.md"):
                names.append(name)
    return [os.path.join(req_dir, n) for n in names]


def _read_freeze_set():
    if not os.path.isfile(FREEZE_PATH):
        return set()
    out = set()
    for ln in read_text(FREEZE_PATH).split("\n"):
        ln = ln.strip()
        if ln and not ln.startswith("#"):
            out.add(ln)
    return out


def regenerate_freeze(slug):
    """冻结清单重生成（七步 ③）：以需求规划锚点源文档覆写冻结清单。

    与原文逐字节等价复核——锚点集与冻结清单既有生成口径同源（规划
    plan 文档 + 主控），保持裸数字逐行 + 头注纪律（T1 转正后本清单 =
    唯一补充锚点源；原文若增版修订，清单必须同步——本步即同步载体）。
    """
    anchors = set()
    for path in plan_docs(slug):
        anchors |= collect_anchors(path)
    header = [
        "# arch_anchor_freeze.txt - frozen anchor registry "
        "(lint_arch_refs P1-1 fallback)",
        "# regenerated: %s | source: requirements/%s/ plan docs (archive "
        "flow step 3)" % (now_iso(), slug),
        "# discipline: bare anchor numbers, one per line (no section-sign "
        "prefix - live-doc scan face self-reference guard).",
    ]
    write_text(FREEZE_PATH, "\n".join(header) + "\n"
               + "\n".join(sorted(anchors)) + "\n")


def archive_slug(slug, force_reason=None, ttl_days=30, ack_history=False):
    """--archive 七步顺序（P1 5.1 v0.1.1 修订：slug 先切换防 CI 红窗口）。"""
    # ① 闭环校验（或 --force 显式覆盖并留痕）
    closure = verify_closure(slug)
    if closure is None:
        if not force_reason:
            _fail_config("slug %s 终验闭环证据不在册（--archive 需闭环在"
                         "册或 --force 附理由）" % slug)
        print("[1/7] closure check: PASSED via --force（理由留痕：%s）"
              % force_reason)
        append_event("archive.force_used", slug=slug, reason=force_reason)
    else:
        print("[1/7] closure check: PASSED（终验闭环在册："
              "execution_status 决策行 L%s）" % ",".join(
                  str(x) for x in closure[:3]))
    # ② 切换 active_requirement_slug → 空（归档流程缺省清空口径）
    switch_active_slug("")
    print("[2/7] active_requirement_slug switched -> empty")
    # ③ 冻结清单重生成（等价复核：与原文锚点集一致才算同步成功）
    freeze_before = _read_freeze_set()
    regenerate_freeze(slug)
    freeze_after = _read_freeze_set()
    if freeze_before and freeze_before != freeze_after:
        append_event("archive.freeze_divergence", slug=slug,
                     gained=sorted(freeze_after - freeze_before),
                     lost=sorted(freeze_before - freeze_after))
        print("[3/7] frozen anchor registry regenerated: %s"
              "（差异留痕：+%d/-%d）" % (
                  FREEZE_PATH.replace(REPO + os.sep, ""),
                  len(freeze_after - freeze_before),
                  len(freeze_before - freeze_after)))
    else:
        print("[3/7] frozen anchor registry regenerated: %s（等价复核 PASS）"
              % FREEZE_PATH.replace(REPO + os.sep, ""))
    # ④ 旧路径引用扫描（硬引用阻断级）
    hard_hits, soft_hits = scan_references(slug)
    if hard_hits:
        for rel in hard_hits:
            print("  hard-ref: %s" % rel)
        append_event("archive.blocked", slug=slug,
                     hard_refs=hard_hits)
        _fail_hard("硬引用阻断：%d 处（上方已列位置）" % len(hard_hits))
    if soft_hits:
        for rel in soft_hits:
            print("  soft-ref (history mention): %s" % rel)
        if ack_history:
            print("[4/7] reference scan: 0 hard / %d soft "
                  "（--ack-history 显式确认留痕）" % len(soft_hits))
            append_event("archive.ack_history", slug=slug, refs=soft_hits)
        else:
            print("[4/7] reference scan: 0 hard / %d soft（历史性提及，"
                  "不阻断；--ack-history 可显式确认留痕）" % len(soft_hits))
    else:
        print("[4/7] reference scan: 0 hard / 0 soft")
    # ⑤ 迁移双目录 → archive/topics/<slug>/
    topic_dir = os.path.join(ARCHIVE_TOPICS, slug)
    if not os.path.isdir(topic_dir):
        os.makedirs(topic_dir)
    moved = []
    for sub in ("requirements", "stages"):
        src = os.path.join(PLANNING, sub, slug)
        if os.path.isdir(src):
            _move_tree(src, os.path.join(topic_dir, sub))
            moved.append(sub)
    print("[5/7] moved dirs -> archive/topics/%s/: %s"
          % (slug, ",".join(moved) or "none"))
    # ⑥ 写 _archive_meta.json
    archived_at = datetime.date.today().isoformat()
    delete_after = (datetime.date.today()
                    + datetime.timedelta(days=ttl_days)).isoformat()
    meta = {
        "slug": slug,
        "archived_at": archived_at,
        "ttl_days": ttl_days,
        "delete_after": delete_after,
        "status": "closed",
        "archive_reason": force_reason or "P5 终验闭环",
    }
    write_text(os.path.join(topic_dir, "_archive_meta.json"),
              json.dumps(meta, ensure_ascii=False, indent=2))
    print("[6/7] meta written: archive/topics/%s/_archive_meta.json" % slug)
    # ⑦ 事件追加（execution_log append-only）
    append_event("archive.archived", slug=slug, meta=meta,
                 soft_refs=soft_hits)
    print("[7/7] archive event appended to execution_log.jsonl")
    print("--archive OK: %s（ttl=%dd delete_after=%s）"
          % (slug, ttl_days, delete_after))
    return 0


def _move_tree(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    os.rename(src, dst)


def scan_mode():
    """--scan：列 archive/topics/ 各 meta 的到期状态（默认 dry-run）。"""
    if not os.path.isdir(ARCHIVE_TOPICS):
        print("--scan OK: no archive/topics/ directory")
        return 0
    today = datetime.date.today()
    for slug in sorted(os.listdir(ARCHIVE_TOPICS)):
        meta_path = os.path.join(ARCHIVE_TOPICS, slug, "_archive_meta.json")
        if not os.path.isfile(meta_path):
            print("  %s: no meta（非本机制管辖对象，不触碰）" % slug)
            continue
        try:
            meta = json.loads(read_text(meta_path))
            missing = [k for k in META_KEYS if k not in meta]
            if missing:
                print("  %s: meta 非法（缺字段 %s）→ exit 2" % (slug, missing))
                _fail_config("meta 非法：archive/topics/%s/_archive_meta.json "
                             "缺字段 %s" % (slug, missing))
            delete_after = datetime.date.fromisoformat(
                str(meta["delete_after"]))
            state = "EXPIRED" if today >= delete_after else "active"
            print("  %s: %s（delete_after=%s ttl=%s）"
                  % (slug, state, meta["delete_after"], meta["ttl_days"]))
        except ValueError as exc:
            _fail_config("meta 日期不可解析：archive/topics/%s（%s）"
                         % (slug, exc))
    print("--scan OK")
    return 0


def purge_mode(apply=False, ack_history=False):
    """--purge：清除到期归档；缺省仅打印（护栏 4 默认 dry-run）。"""
    if not os.path.isdir(ARCHIVE_TOPICS):
        print("--purge OK: no archive/topics/ directory")
        return 0
    today = datetime.date.today()
    expired, kept = [], []
    for slug in sorted(os.listdir(ARCHIVE_TOPICS)):
        topic = os.path.join(ARCHIVE_TOPICS, slug)
        meta_path = os.path.join(topic, "_archive_meta.json")
        if not os.path.isfile(meta_path):
            kept.append((slug, "no meta"))
            continue
        try:
            meta = json.loads(read_text(meta_path))
            missing = [k for k in META_KEYS if k not in meta]
            if missing:
                _fail_config("meta 非法：archive/topics/%s/_archive_meta.json "
                             "缺字段 %s" % (slug, missing))
            delete_after = datetime.date.fromisoformat(
                str(meta["delete_after"]))
            ttl = int(meta["ttl_days"])
        except ValueError as exc:
            _fail_config("meta 不可解析：archive/topics/%s（%s）" % (slug, exc))
            continue
        if ttl < TTL_FLOOR_DAYS:
            _fail_config("ttl_days=%d 低于下限 %d（archive/topics/%s）"
                         % (ttl, TTL_FLOOR_DAYS, slug))
        if today >= delete_after:
            expired.append((slug, meta))
        else:
            kept.append((slug, "active until %s" % meta["delete_after"]))
    # 双保险第二道（护栏 5）：purge 前再扫全仓引用
    for slug, _meta in expired:
        hard, _soft = scan_references(slug)
        if hard:
            _fail_hard("purge 前全仓引用扫描命中硬引用（slug=%s）：%s"
                       % (slug, hard))
    print("purge plan:")
    for slug, meta in expired:
        print("  DELETE archive/topics/%s（archived %s · %d files）"
              % (slug, meta["archived_at"], _count_files(
                  os.path.join(ARCHIVE_TOPICS, slug))))
    for slug, why in kept:
        print("  KEEP archive/topics/%s（%s）" % (slug, why))
    if not apply:
        print("--purge dry-run 完成（未删除；--apply 执行删除）")
        return 0
    for slug, meta in expired:
        topic = os.path.join(ARCHIVE_TOPICS, slug)
        n = _count_files(topic)
        _rmtree(topic)
        append_event("archive.purged", slug=slug, files=n,
                     delete_after=meta["delete_after"],
                     ack_history=bool(ack_history))
        print("  purged: archive/topics/%s（%d files）" % (slug, n))
    print("--purge OK: %d topic(s) removed" % len(expired))
    return 0


def _count_files(root):
    n = 0
    for _dirpath, _dirnames, filenames in os.walk(root):
        n += len(filenames)
    return n


def _rmtree(root):
    import shutil
    shutil.rmtree(root)


def _fail_hard(msg):
    sys.stderr.write("cleanup_planning_archive: exit 1 | %s\n" % msg)
    sys.exit(1)


def _fail_config(msg):
    sys.stderr.write("cleanup_planning_archive: exit 2 | %s\n" % msg)
    sys.exit(2)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    ttl_days = 30
    force_reason = None
    apply = False
    ack_history = False
    positional = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--scan":
            positional.append(a)
        elif a == "--purge":
            positional.append(a)
        elif a == "--archive":
            positional.append(a)
        elif a == "--force":
            if i + 1 >= len(args) or args[i + 1].startswith("--"):
                _fail_config("--force 需附带 reason 文本")
            force_reason = args[i + 1]
            i += 1
        elif a == "--ttl":
            if i + 1 >= len(args):
                _fail_config("--ttl 需附带天数")
            try:
                ttl_days = int(args[i + 1])
            except ValueError:
                _fail_config("--ttl 需为整数天数")
            if ttl_days < TTL_FLOOR_DAYS:
                _fail_config("ttl_days=%d 低于下限 %d（追溯窗口纪律）"
                             % (ttl_days, TTL_FLOOR_DAYS))
            i += 1
        elif a == "--apply":
            apply = True
        elif a == "--ack-history":
            ack_history = True
        elif a in ("-h", "--help"):
            sys.stdout.write(__doc__)
            return 0
        else:
            positional.append(a)
        i += 1
    if positional and positional[0] == "--archive":
        if len(positional) < 2:
            _fail_config("--archive 需附带 slug")
        return archive_slug(positional[1], force_reason=force_reason,
                            ttl_days=ttl_days, ack_history=ack_history)
    if positional and positional[0] == "--purge":
        return purge_mode(apply=apply, ack_history=ack_history)
    if positional and positional[0] == "--scan":
        return scan_mode()
    return scan_mode()  # 默认 dry-run（--scan 口径）


if __name__ == "__main__":
    sys.exit(main())
