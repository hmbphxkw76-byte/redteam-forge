#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""docs/architecture 引用与纪律 lint（ARCH-SSOT-001 · v7.0 治理契约一部分）。

检查项（退出码非零 = 漂移）：
  1. §x.y 引用可解析——实现 = 并集判可解析（v6.8 章锚点 ∪
     scripts/arch_anchor_freeze.txt 冻结清单〔T2 转正后唯一补充源〕；
     带「优化方案」限定词的引用对冻结清单锚点集校验）；
     归档 v6.8 快照中即已悬空的历史溯源引用（逐字吸收保留）不判漂移。
  2. 版本三处一致：INDEX.md = AGENTS.md 头部 = dist/merged_full.md 头部。
  3. 章节锚点唯一 + INDEX 章节注册表与磁盘一致（章文件 frontmatter 固定 schema）。
  4. 重组装 diff 为空（防手改 dist；复用 scripts/generate_arch_docs.py 的组装逻辑）。
  5. 归档纪律：.planning/archive/ 文件指针头齐全；活文档正文不得引用具体归档文件
     （.planning/archive/<文件>.md 形态）为权威来源——目录级机制性提及放行
     （归档机制自身的描述性文字，如「拷入/快照入 .planning/archive/」，含冻结章
     v6.8 原文与自检规则文本；引具体文件仍判漂移）；INDEX.md 吸收映射表、
     execution_status.md 决策日志与architecture_doc_rebuild_execution_prompt.md 任务规格的处置行提及除外。
  6. 工程面反耦合禁令（P1-7）：工程活文档面（AGENTS.md、docs/ 除 dist、scripts/、
     config/、tests/、rules/、.agents/、.github/）禁止出现 .planning 需求/阶段
     暂态件 slug 子目录路径引用（slug 级正则；CI $SLUG 变量形态与目录级机制性
     提及放行；.planning 自身活文档不在本面——暂态件自引合法）。

活文档范围 = AGENTS.md、docs/（不含 dist/）、scripts/、config/、tests/、rules/、
.agents/、.github/、.planning/ 活文档（显式排除 archive/（含 archive/stages/ 与 archive/topics/）、
spike/——归档留历史原貌，不参与校验也不被校验）。仅 stdlib。
"""
from __future__ import annotations

import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import generate_arch_docs as gen  # noqa: E402

REPO = gen.REPO
ARCH = gen.ARCH
CH_DIR = gen.CH_DIR
INDEX_PATH = gen.INDEX_PATH
DIST_PATH = gen.DIST_PATH
AGENTS_PATH = gen.AGENTS_PATH
PLANNING = os.path.join(REPO, ".planning")
ARCHIVE_DIR = os.path.join(PLANNING, "archive")
SNAPSHOT68 = os.path.join(ARCHIVE_DIR, "final_plan_ssot_snapshot.md")
# T2 单源化（v7.6 转正）：TASK_SPEC 常量保留（check_archive allow-list 用途），
# 自持路径拼接不再依赖 REQ_DIR；归档后文件不存在时空匹配无害。
TASK_SPEC = os.path.join(PLANNING, "requirements",
                        "architecture_doc_rebuild_execution_prompt.md")
# T2 转正后唯一补充锚点源（v7.6 转正登记，见文件头注）。
FREEZE = os.path.join(REPO, "scripts", "arch_anchor_freeze.txt")

TEXT_EXTS = {".md", ".py", ".yaml", ".yml", ".txt"}
PLANNING_EXCLUDE_DIRS = {"archive", "spike"}
HEAD_RE = re.compile(r"^(#{2,6})\s+(\d+(?:\.\d+)*)[\.\s]")
REF_RE = re.compile(r"§\s*(\d+(?:\.\d+)*)")
REGISTRY_RE = re.compile(r"^\|\s*§(\d+)\s*\|\s*(chapters/\S+?)\s*\|\s*([^|]+?)\s*\|")
# 具体归档文件引用形态（目录级机制性提及不匹配——路径后须跟文件名）
ARCHIVE_REF_RE = re.compile(r"\.planning/archive/[\w\-.]+\.md")
# P1-7 工程面反耦合禁令：需求/阶段暂态件 slug 子目录路径形态。
# slug 级 = 目录后必须出现「<非 / 序列>/」，故 CI 的 $SLUG 变量形态
# （.planning/requirements/$SLUG/...）与目录级机制性提及（.planning/stages/ 尾）
# 天然放行；.planning 自身活文档不在工程面（check_refs 活文档范围照旧覆盖）。
ENG_FACE_DIRS = ("AGENTS.md", "docs", "scripts", "config", "tests", "rules",
                 ".agents", ".github")
ENG_FACE_RE = re.compile(
    r"\.planning/(?:requirements|stages)/[A-Za-z0-9._\-]+/")


def read_text(path):
    with io.open(path, "r", encoding="utf-8") as fh:
        return fh.read().replace("\r\n", "\n").replace("\r", "\n")


def iter_files(root, recursive=True):
    if os.path.isfile(root):
        yield root
        return
    for dirpath, dirnames, filenames in os.walk(root):
        if not recursive:
            dirnames[:] = []
        for name in sorted(filenames):
            ext = os.path.splitext(name)[1].lower()
            if ext in TEXT_EXTS:
                yield os.path.join(dirpath, name)


def live_files():
    """活文档范围（v1.4 定义）；.planning 剪除排除子目录。"""
    out = [AGENTS_PATH]
    for d in ("docs", "scripts", "config", "tests", "rules", ".agents", ".github"):
        p = os.path.join(REPO, d)
        if os.path.isdir(p):
            out.extend(iter_files(p))
    for dirpath, dirnames, filenames in os.walk(PLANNING):
        dirnames[:] = [d for d in dirnames if d not in PLANNING_EXCLUDE_DIRS]
        for name in sorted(filenames):
            if os.path.splitext(name)[1].lower() in TEXT_EXTS:
                out.append(os.path.join(dirpath, name))
    seen, uniq = set(), []
    for f in out:
        if f not in seen and os.path.isfile(f):
            seen.add(f)
            uniq.append(f)
    return uniq


def collect_anchors(path):
    """编号标题锚点（跳过代码围栏；装饰标题天然不匹配）。"""
    anchors = set()
    fence = False
    for ln in read_text(path).split("\n"):
        if ln.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        m = HEAD_RE.match(ln)
        if m:
            anchors.add(m.group(2))
    return anchors


def v68_anchors():
    out = {}
    for name in gen.chapter_files():
        for a in collect_anchors(os.path.join(CH_DIR, name)):
            out.setdefault(a, []).append(name)
    return out


def parse_frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None
    fm = {}
    for ln in m.group(1).split("\n"):
        if ":" in ln:
            k, v = ln.split(":", 1)
            fm[k.strip()] = v.strip().strip('"')
    return fm


# ---- 检查 1：§ 引用可解析（单源规则：a68 ∪ 冻结清单，实现 = 并集判可解析） ----
def freeze_anchors():
    """冻结锚点清单（裸数字逐行；# 注释行忽略；清单缺失 → 空集）。

    T2 单源化后本清单 = 唯一补充锚点源（v7.6 转正登记，见文件头注）；
    裸数字无 § 前缀不自引自引说明保留。
    """
    if not os.path.isfile(FREEZE):
        return set()
    out = set()
    for ln in read_text(FREEZE).split("\n"):
        ln = ln.strip()
        if ln and not ln.startswith("#"):
            out.add(ln)
    return out


def check_refs(problems):
    a68 = v68_anchors()
    fz = freeze_anchors()
    union = set(a68) | fz
    dup = {k: v for k, v in a68.items() if len(v) > 1}
    if dup:
        problems.append("锚点唯一性违反（v6.8 命名空间重复锚点）：%s" % dup)
    # 历史悬空引用白名单：归档 v6.8 快照中即已悬空的引用（如对已删除《目录结构与
    # 命名清单.md》§2.3 的溯源引用）——逐字吸收保留历史语义，不判漂移。
    snap_dangling = set()
    if os.path.isfile(SNAPSHOT68):
        snap_dangling = set(REF_RE.findall(read_text(SNAPSHOT68))) - union
    for path in live_files():
        rel = os.path.relpath(path, REPO).replace("\\", "/")
        if rel.startswith("docs/architecture/dist/"):
            continue
        try:
            text = read_text(path)
        except (OSError, UnicodeDecodeError):
            continue
        for m in REF_RE.finditer(text):
            ref = m.group(1)
            if ref in snap_dangling:
                continue
            ctx = text[max(0, m.start() - 14):m.start()]
            if "优化方案" in ctx:
                if ref not in fz:
                    problems.append("%s：「优化方案 §%s」在冻结清单锚点集中不可解析"
                                    % (rel, ref))
            elif ref not in union:
                problems.append("%s：悬空引用 §%s（v6.8 ∪ 冻结清单锚点集均无）"
                                % (rel, ref))


# ---- 检查 2：版本三处一致 ----
def check_versions(problems):
    iv, _ = gen.index_version_line()
    av = gen.agents_version()
    dv = None
    m = gen.VERSION_RE.search(read_text(DIST_PATH))
    if m:
        dv = "v" + m.group(1)
    if not (iv == av == dv):
        problems.append("版本三处不一致：INDEX=%s AGENTS=%s dist=%s" % (iv, av, dv))


# ---- 检查 3：INDEX 注册表与磁盘一致（v8.0：frontmatter 仅 {section}） ----
def check_registry(problems):
    rows = {}
    in_table = False
    for ln in read_text(INDEX_PATH).split("\n"):
        if ln.startswith("| §") and "文件路径" not in ln:
            m = REGISTRY_RE.match(ln)
            if m:
                rows[int(m.group(1))] = m.group(2)
            in_table = True
        elif in_table and not ln.startswith("|"):
            break
    if sorted(rows) != list(range(13)):
        problems.append("INDEX 注册表 § 行不完整：%s" % sorted(rows))
        return
    for n, path in rows.items():
        full = os.path.join(ARCH, path)
        if not os.path.isfile(full):
            problems.append("INDEX §%d 指向不存在文件 %s" % (n, path))
            continue
        fm = parse_frontmatter(read_text(full))
        if fm is None:
            problems.append("%s 缺 frontmatter" % path)
            continue
        if fm.get("section") != str(n):
            problems.append("%s frontmatter section=%r != §%d" % (path, fm.get("section"), n))
        extra = sorted(set(fm) - {"section"})
        if extra:
            problems.append("%s frontmatter 出现保留集外字段（R-GOV-01/09，v8.0 仅 {section}）：%s"
                            % (path, extra))
    for name in gen.chapter_files():
        fm = parse_frontmatter(read_text(os.path.join(CH_DIR, name)))
        if not fm or "section" not in fm:
            problems.append("%s frontmatter 缺 section 字段" % name)


# ---- 检查 7：docs/ 过程内容探测器（D-2，v8.0 docs-slim） ----
# 三类过程内容形状：版本台账行 / 评审对照行 / 台账修复行。命中即 FAIL；
# 白名单：ch11 §11.2/§11.3/§11.4 与 ch12 §12.1/§12.2 的单行指针行
# （"载体迁移登记"句式）与治理载体自身（.planning/governance/，不在 docs/ 面）。
PROC_CHANGELOG_ROW = re.compile(r"^\|\s*v\d+\.\d+\s*\|\s*\d{4}-\d{2}-\d{2}\s*\|")
PROC_LEDGER_ROW = re.compile(r"^\|\s*(S-(AR|DE|EX|RB|IC|SE)-\d+|A-\d+|C\d+)\s*\|")
PROC_MIGRATION_NOTE = re.compile(r"载体迁移登记（v8\.0")
PROC_ALLOW_HITS = 0


def check_process_content(problems):
    global PROC_ALLOW_HITS
    for name in gen.chapter_files():
        path = os.path.join(CH_DIR, name)
        hits = 0
        for i, ln in enumerate(read_text(path).split("\n"), 1):
            if PROC_MIGRATION_NOTE.search(ln):
                hits += 1  # 指针行本身含历史节标题词，放行并计数
                continue
            for pat in (PROC_CHANGELOG_ROW, PROC_LEDGER_ROW):
                if pat.search(ln):
                    problems.append(
                        "%s:%d docs/ 出现过程内容（D-2 检查 7；版本台账/评审台账/审计台账"
                        "行禁入 SSOT，迁 .planning/governance/）：%s"
                        % (os.path.relpath(path, REPO).replace("\\", "/"), i,
                           ln[:60]))
                    break
        PROC_ALLOW_HITS += hits


# ---- 检查 9：glue 模块登记对账（v8.4 · 决策 196 SSOT 反向联动闭环） ----
# 双向核对 glue/*.py 文件集 ↔ ch03 §3.3 注册行集：
#   ① glue/*.py 落盘但 ch03 §3.3 无注册行 → SSOT 登记缺口（旧错：roe-implementation
#      实施后 glue/roe.py 零登记，靠人工对齐终验才补 v8.3——决策 195）；
#   ② ch03 §3.3 登记了不存在的 glue 模块 → SSOT 幽灵登记。
# 任一方向漂移即 FAIL，报错指明登记出处（ch03 §3.3 模块表）。
GLUE_REG_ROW = re.compile(r"^\|\s*`glue/([a-z_0-9]+)\.py`")


def check_glue_registration(problems):
    ch03_name = next((n for n in gen.chapter_files() if n.startswith("03_")), None)
    ch03 = os.path.join(CH_DIR, ch03_name) if ch03_name else None
    if not ch03_name or not os.path.isfile(ch03):
        problems.append("ch03 文件缺失，glue 登记对账无法执行（检查 9）")
        return
    registered = set()
    for i, ln in enumerate(read_text(ch03).split("\n"), 1):
        m = GLUE_REG_ROW.match(ln)
        if m:
            registered.add(m.group(1))
    glue_dir = os.path.join(REPO, "glue")
    on_disk = set()
    if os.path.isdir(glue_dir):
        for fn in os.listdir(glue_dir):
            if fn.endswith(".py") and fn != "__init__.py":
                on_disk.add(fn[:-3])
    for stem in sorted(on_disk - registered):
        problems.append(
            "glue/%s.py 已落盘但 ch03 §3.3 无注册行（检查 9 SSOT 反向登记对账；"
            "SSOT v8.3 先例：需求实施引入架构语义须同步登记——走 §0.4 事务在"
            " ch03 §3.3 模块表登记该行）" % stem)
    for stem in sorted(registered - on_disk):
        problems.append(
            "ch03 §3.3 登记了不存在的 glue/%s.py（检查 9 幽灵登记；删除该行"
            "须走 §0.4 变更控制）" % stem)


# ---- 检查 4：重组装 diff 为空 ----
def check_assembly(problems):
    version, date = gen.index_version_line()
    expected = gen.assemble(version, date)
    if not os.path.exists(DIST_PATH):
        problems.append("dist/merged_full.md 不存在")
        return
    if read_text(DIST_PATH) != expected:
        problems.append("dist/merged_full.md 与 chapters/ 重组装不一致（手改 dist 或未重组装）")


# ---- 检查 5：归档纪律 ----
def check_archive(problems):
    if not os.path.isdir(ARCHIVE_DIR):
        return
    # 活文档正文不得引用具体归档文件为权威来源（目录级机制性提及放行）；
    # 允许清单 = INDEX.md（吸收映射表）、execution_status.md（决策日志历史性提及）、
    # architecture_doc_rebuild_execution_prompt.md（任务规格处置行）。
    allow = {os.path.normcase(INDEX_PATH),
             os.path.normcase(os.path.join(PLANNING, "execution_status.md")),
             os.path.normcase(TASK_SPEC)}
    # 任务规格按文件名放行：P1-1 解耦标志测试经本地 rename 验证（路径变、文件名不变）；
    # 语义不变 —— 该文件无论落位何处，其归档历史引用均为受准许的溯源引用。
    allow_names = {os.path.normcase(os.path.basename(TASK_SPEC))}
    for name in sorted(os.listdir(ARCHIVE_DIR)):
        full = os.path.join(ARCHIVE_DIR, name)
        if not os.path.isfile(full):
            continue
        head = "\n".join(read_text(full).split("\n")[:6])
        if "已归档" not in head or "权威去向" not in head:
            problems.append("归档文件 %s 缺指针头（已归档 · 权威去向）" % name)
    for f in live_files():
        if os.path.normcase(f) in allow:
            continue
        if os.path.normcase(os.path.basename(f)) in allow_names:
            continue
        if os.path.normcase(f) == os.path.normcase(DIST_PATH):
            continue
        try:
            text = read_text(f)
        except (OSError, UnicodeDecodeError):
            continue
        if ARCHIVE_REF_RE.search(text.replace("\\", "/")):
            problems.append("活文档 %s 正文引用 .planning/archive/ 归档文件（归档禁作权威来源）"
                            % os.path.relpath(f, REPO))


# ---- 检查 6：工程面反耦合禁令（P1-7） ----
def check_engineering_face(problems):
    """工程活文档面禁引 .planning 需求/阶段暂态件 slug 路径。

    三位一体闭环的第三条腿：冻结清单承接历史锚点引用、active_requirement_slug
    承接流程引用、本禁令保证未来任何工程面提交引入需求级硬路径即 lint 红
    （预防优于事后治理）。dist/ 重组装跟随 chapters/，不单列。
    """
    targets = []
    for name in ENG_FACE_DIRS:
        p = os.path.join(REPO, name)
        if os.path.isfile(p):
            targets.append(p)
        elif os.path.isdir(p):
            targets.extend(iter_files(p))
    for path in targets:
        if os.path.normcase(path) == os.path.normcase(DIST_PATH):
            continue
        if os.path.normcase(os.path.relpath(path, REPO)).replace("\\", "/").startswith("docs/architecture/dist/"):
            continue
        try:
            text = read_text(path)
        except (OSError, UnicodeDecodeError):
            continue
        for m in ENG_FACE_RE.finditer(text):
            problems.append("%s：工程面引用 .planning 需求/阶段暂态件路径（P1-7 反耦合禁令；"
                            "流程引用改 active_requirement_slug 动态承接，历史锚点经 "
                            "scripts/arch_anchor_freeze.txt）：%s"
                            % (os.path.relpath(path, REPO).replace("\\", "/"),
                               m.group(0)))


# ---- 检查 8：文档预算门（B2 · v8.2 docs-slim W2；数量闸与质量闸 1–7 正交） ----
# 用户拍板口径（2026-12-27 · 工单 1227-dplus-slim）：全局软 2090/硬 2200（硬上限
# 无观察期，从首日起阻断）；ch05 单章 = W1 实际 438 × 1.10 ≈ 481（取整 +1 容差
# = 482）；Tier-1 注入面 AGENTS.md ≤130 按手写面计数（剔除 generated:start/end
# 机械生成资产索引块——生成块由 generate_index.py --write 产出、随 repo 资产数
# 自动伸缩，非手写治理内容；2026-12-27 用户拍板），INDEX.md ≤60 全文件计数。
# dist/ 生成物不入预算（禁手改由检查 4 守护）。
BUDGET_CH_TOTAL_SOFT = 2090
BUDGET_CH_TOTAL_HARD = 2200
BUDGET_CH05_CAP = 482
BUDGET_AGENTS_HANDWRITTEN_CAP = 130
BUDGET_INDEX_CAP = 60
GEN_START_MARK = "<!-- generated:start -->"
GEN_END_MARK = "<!-- generated:end -->"


def _handwritten_lines(path):
    """手写面行数：全文件行数剔除 generated:start..end 块（含标记行本身）。

    AB-04 · N1 修复（基线第 7.2 节 N1 / 第 4.6 节建议 5 / 第 3.1 节）：计数
    口径单点 = len(splitlines())，与同文件 check_budget 钦定口径一致（等价于
    wc -l 对尾换行文件的语义）。旧实现 split("\\n") 枚举对尾换行文件多计
    1 幻影行（= 物理行 +1），即「114→104 物理行被门禁读作 105」叙事双口径
    根因；禁回退（tests/governance/test_arch_refs_lint.py 旧错必失败断言钉住）。
    """
    lines = read_text(path).splitlines()
    count = 0
    in_gen = False
    for ln in lines:
        if ln.strip() == GEN_START_MARK:
            in_gen = True
            continue
        if ln.strip() == GEN_END_MARK:
            in_gen = False
            continue
        if not in_gen:
            count += 1
    return count


# ---- 检查 10：G8 豁免声明式 YAML + lint/CI parity 互检（AB-13 · P0b 件二 · P1） ----
# 旧错形态（基线 3.5 P1 / 4.5 / 4.6-1）：G8 豁免以 ci.yml 内联 pathspec 存在——
# 「有声明式载体但无反漂移互检」，lint 与 CI 两清单间无 parity 机械互检。
# 修复 = 豁免单源 config/orchestration/gate_exemptions.yaml（声明式 YAML）；
# CI G8 步骤消费该文件拼装 pathspec（消费端构造，禁字面量回潮）；本检查双向拦截：
#   ① YAML 缺失 / 形态漂移（schema 钉版 / excludes 空列表 fail-closed）→ 单源断裂；
#   ② ci.yml 回潮内联 :(exclude) pathspec 字面量 → 绕过单源必拦。
GATE_EXEMPTIONS_YAML = os.path.join(REPO, "config", "orchestration",
                                    "gate_exemptions.yaml")
CI_YML = os.path.join(REPO, ".github", "workflows", "ci.yml")
_EXCLUDE_PATHSPEC = re.compile(r":\(exclude\)")


def _load_gate_exemptions(path):
    """最小 stdlib YAML 解析（schema_version=1 平铺形态：顶层标量 + g8.excludes
    字符串列表）。lint 保持仅 stdlib（arch-docs-consistency job 无 PyYAML）；
    schema 演进须同步本解析器并递增 schema_version。返回 (data, err)。"""
    data = {}
    current = None      # 当前嵌套 dict（仅支持 g8 一层）
    pending_key = None  # 当前等待列表项的键（仅支持 excludes）
    with io.open(path, "r", encoding="utf-8") as fh:
        for lineno, raw in enumerate(fh, 1):
            line = raw.rstrip("\n").rstrip("\r")
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            indent = len(line) - len(line.lstrip(" "))
            if stripped.startswith("- "):
                if current is not None and pending_key == "excludes" and indent >= 2:
                    current["excludes"].append(stripped[2:].strip().strip("'\""))
                    continue
                return None, "gate_exemptions.yaml:%d 无法解析的列表项（schema_version=1 仅支持 g8.excludes 列表）" % lineno
            if ":" in stripped:
                key, _, val = stripped.partition(":")
                key = key.strip()
                val = val.strip()
                if indent == 0:
                    if val:
                        try:
                            data[key] = int(val)
                        except ValueError:
                            data[key] = val.strip("'\"")
                        current = None
                        pending_key = None
                    elif key == "g8":
                        data[key] = {}
                        current = data[key]
                        pending_key = None
                    else:
                        return None, "gate_exemptions.yaml:%d 不支持的空值顶层键 %r（schema_version=1）" % (lineno, key)
                else:
                    if current is None or val or key != "excludes":
                        return None, "gate_exemptions.yaml:%d 不支持的嵌套形态（schema_version=1 仅 g8.excludes 列表）" % lineno
                    current[key] = []
                    pending_key = "excludes"
                continue
            return None, "gate_exemptions.yaml:%d 无法解析（schema_version=1）" % lineno
    return data, None


def check_gate_parity(problems):
    if not os.path.isfile(GATE_EXEMPTIONS_YAML):
        problems.append("gate_exemptions.yaml 缺失：G8 豁免必须声明式单源"
                        "（config/orchestration/gate_exemptions.yaml；基线 4.6-1）")
    else:
        data, err = _load_gate_exemptions(GATE_EXEMPTIONS_YAML)
        if err:
            problems.append(err)
        elif not isinstance(data, dict) or "schema_version" not in data:
            problems.append("gate_exemptions.yaml 缺 schema_version（schema 钉版，"
                            "基线 4.6-1/P8 同口径）")
        elif data["schema_version"] != 1:
            problems.append("gate_exemptions.yaml schema_version=%r 非 1（lint 解析器"
                            "钉版 v1；升版须同步 _load_gate_exemptions）"
                            % (data["schema_version"],))
        elif not isinstance(data.get("g8"), dict) or "excludes" not in data["g8"]:
            problems.append("gate_exemptions.yaml 缺 g8.excludes 结构"
                            "（schema = {schema_version, g8: {excludes: [...]}}）")
        elif not data["g8"]["excludes"]:
            problems.append("gate_exemptions.yaml g8.excludes 为空（fail-closed 必拦，"
                            "防空豁免静默清空门禁排除集；基线 4.6-1）")
        else:
            for entry in data["g8"]["excludes"]:
                if not isinstance(entry, str) or _EXCLUDE_PATHSPEC.search(entry):
                    problems.append(
                        "gate_exemptions.yaml 条目非法（须纯路径 glob，禁自带"
                        " :(exclude) 前缀——pathspec 由 CI 消费端拼装）：%r" % (entry,))
    if os.path.isfile(CI_YML):
        for i, ln in enumerate(read_text(CI_YML).splitlines(), 1):
            # 注释行豁免（自描述行合法提及标记字面量）；字符串拼装构造的
            # pathspec（赋值/内插形态）不匹配本正则、不被误拦。
            if ln.lstrip().startswith("#"):
                continue
            if _EXCLUDE_PATHSPEC.search(ln.replace("' :(exclude)'", "")
                                        .replace('":(exclude)"', "")):
                problems.append(
                    "ci.yml:%d 内联 :(exclude) pathspec 回潮（G8 豁免必须走"
                    " gate_exemptions.yaml 单源，消费端拼装构造）：\"%s\""
                    % (i, ln.strip()[:80]))


# ---- 检查 11：P7 branch-delete 前树等价核验命令登记载体（AB-13 · P0b 件三） ----
# 旧错形态（基线 3.5 P7 / 4.6-3）：scripts/ 与 .github/ 全树零命中树等价前置命令；
# 核验命令仅以散文散布于治理文档，无机械登记。修复 = 现役登记载体机械钉住
# （三者正文均含 `git diff origin/main` 前置核验命令形态，实核 2026-12-30）：
# 任一载体文件缺失或命令形态失守即 FAIL。载体增删走变更控制同步本元组；
# 核验命令本身仍以文档登记为准（禁新增私有检查脚本，契约不变量 3——删分支前
# 由执行体按登记命令实跑 `git diff origin/main <branch> --stat` 空判定）。
TREE_EQUIV_MARK = "git diff origin/main"
TREE_EQUIV_CARRIERS = (
    os.path.join(REPO, ".planning", "documents", "night-relay-ops.md"),
    os.path.join(REPO, ".planning", "skills", "night-relay-ops", "SKILL.md"),
    os.path.join(REPO, ".planning", "skills", "ops-improvement-loop", "SKILL.md"),
)


def check_tree_equiv_carriers(problems):
    for path in TREE_EQUIV_CARRIERS:
        rel = path if os.path.isabs(path) else \
            os.path.relpath(path, REPO).replace("\\", "/")
        if not os.path.isfile(path):
            problems.append("%s 缺失：P7 树等价核验登记载体失守（基线 4.6-3）" % rel)
            continue
        if TREE_EQUIV_MARK not in read_text(path):
            problems.append("%s 未登记树等价核验命令形态（git diff origin/main 前置"
                            "核验 = 删分支先决；基线 4.6-3/P7）" % rel)


# ---- 检查 12：SSOT 升版涟漪清单机械化（AB-19 · P2 · 基线 4.6 节建议 4） ----
# 旧错形态（基线 3.5 P2）：SSOT plan 版本升版后涟漪点漏改（AGENTS 头部/INDEX/
# dist 头部/changelog 登记行停留旧版本），既有机械面仅有版本三处一致（检查 2）
# 与 CI slug 动态校验，无声明式全量涟漪清单、changelog 登记行零机械覆盖。
# 修复 = 声明式单源 config/orchestration/version_ripples.yaml（{version} 机械
# 替换占位符）+ 本检查逐条目实核；条目削减 = 门禁弱化必拦（测试钉住集），
# 增项走变更控制同步清单与钉住集。
VERSION_RIPPLES_YAML = os.path.join(REPO, "config", "orchestration",
                                    "version_ripples.yaml")
# fixture 免疫（同型先例 = 检查 10/11 恒 live 绝对路径）：检查 12 的解析基面
# 在 import 期捕获 live 根与 live AGENTS.md（测试对 REPO/AGENTS_PATH 的
# patch 不影响本检查语义——声明式清单与版本源恒为 live 仓）。
_RIPPLE_REPO_BASE = REPO
_RIPPLE_AGENTS_PATH = os.path.join(REPO, "AGENTS.md")
_PLAN_VERSION_RE = re.compile(r"plan:\s*v(\d+(?:\.\d+)+)")


def _live_plan_version():
    """SSOT 当前 plan 版本（含 v 前缀；读 live AGENTS.md 头部，fixture 免疫）。
    缺版本行返回 None（fail-closed 由调用方落题）。"""
    m = _PLAN_VERSION_RE.search(read_text(_RIPPLE_AGENTS_PATH))
    return None if m is None else "v" + m.group(1)


def _load_version_ripples(path):
    """最小 stdlib YAML 解析（schema_version=1 平铺形态：顶层标量 + ripples
    平铺 dict 列表，字段 = id/path/pattern/description 字符串标量）。lint 保持
    仅 stdlib（arch-docs-consistency job 无 PyYAML）；schema 演进须同步本解析器
    与测试钉住集并递增 schema_version。返回 (data, err)。"""
    data = {"ripples": []}
    current = None
    in_ripples = False
    try:
        fh = io.open(path, "r", encoding="utf-8")
    except OSError:
        return None, ("version_ripples.yaml 缺失（P2 升版涟漪声明式清单在位性；"
                      "检查 12 fail-closed）")
    with fh:
        for lineno, raw in enumerate(fh, 1):
            line = raw.rstrip("\n").rstrip("\r")
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if stripped == "ripples:":
                in_ripples = True
                continue
            if stripped.startswith("- "):
                if not in_ripples:
                    return None, ("version_ripples.yaml:%d 无法解析的列表项"
                                  "（schema_version=1 仅支持 ripples 平铺列表）"
                                  % lineno)
                current = {}
                data["ripples"].append(current)
                kv = stripped[2:].strip()
                if ":" in kv:
                    k, _, v = kv.partition(":")
                    current[k.strip()] = v.strip().strip("'\"")
                continue
            if ":" in stripped:
                key, _, val = stripped.partition(":")
                key = key.strip()
                val = val.strip().strip("'\"")
                if in_ripples and current is not None:
                    current[key] = val
                elif key == "schema_version" and val:
                    try:
                        data["schema_version"] = int(val)
                    except ValueError:
                        return None, ("version_ripples.yaml:%d schema_version "
                                      "必须为整数" % lineno)
                continue
            return None, ("version_ripples.yaml:%d 无法解析的行"
                          "（schema_version=1 平铺形态）" % lineno)
    return data, None


def check_version_ripples(problems):
    data, err = _load_version_ripples(VERSION_RIPPLES_YAML)
    if err is not None:
        problems.append(err)
        return
    if data.get("schema_version") != 1:
        problems.append("version_ripples.yaml schema_version 钉版 v1（结构变更须"
                        "递增并同步解析器与钉住集；检查 12 · P2）")
        return
    ripples = data.get("ripples") or []
    if not ripples:
        problems.append("version_ripples.yaml ripples 空列表 fail-closed"
                        "（防空豁免；检查 12 · P2）")
        return
    version = _live_plan_version()
    if version is None:
        problems.append("AGENTS.md 头部缺 plan 版本行（检查 12 · P2 版本源 fail-closed）")
        return
    for item in ripples:
        rid = item.get("id") or "<no-id>"
        rel = item.get("path") or ""
        pattern = item.get("pattern") or ""
        if not rel or "{version}" not in pattern:
            problems.append("version_ripples.yaml 条目 %s 形态漂移：path 必填且 "
                            "pattern 必须携带 {version} 占位符（检查 12 · P2）" % rid)
            continue
        full = os.path.join(_RIPPLE_REPO_BASE, rel.replace("/", os.sep))
        if not os.path.isfile(full):
            problems.append("升版涟漪缺口（检查 12 · P2）：条目 %s 路径不存在：%s"
                            % (rid, rel))
            continue
        if pattern.replace("{version}", version) not in read_text(full):
            problems.append("升版涟漪缺口（检查 12 · P2）：条目 %s（%s）未随 SSOT "
                            "%s 升版——升版照单执行（%s）"
                            % (rid, rel, version, VERSION_RIPPLES_YAML))


# ---- 检查 13：口径字面留档纪律（AB-20 · 基线 7.1 C.2 + 7.2 N5/N7/N8/N9） ----
# 旧错形态：「n=21<20」算术错误字面（21 不小于 20）散布历史留档（5 处文件）；
# AB-20 走 execution_log 追加更正事件收口后，该字面仅允许存在于钉住文件集
# （append-only 历史不可改写），钉住集外新增落点 = 口径混用回潮必拦。
CALIBER_FORBIDDEN_LITERAL = "n=21<20"
# fixture 免疫（同检查 12 先例）：解析基面在 import 期捕获 live .planning 根，
# 测试对 PLANNING 的 patch 不影响本检查语义（fixture 仓库无留档集不入扫描面）。
_CALIBER_PLANNING_BASE = PLANNING
# 留档钉住集（archive/spike append-only 历史原文）：字面禁清除；增删走变更控制。
CALIBER_PINNED_PRESENCE = (
    "archive/topics/llm-security-optimization/stages/F/gates/gate-F-2026-12-24.md",
    "archive/topics/llm-security-optimization/stages/R2-GE2/gates/gate-P3-R2GE2-2026-12-23.md",
    "spike/f_metrics_dashboard_2026-12-23.md",
    "spike/r2_ge2/r2ge2_05_o12_verdict_and_sampling.md",
)
# 允许保留字面的完整文件集（历史引用面：账本状态行 / 权威基线引用 / 工单行 /
# 旧队列工单行）；集外任何 .md 出现该字面即回潮必拦。
CALIBER_PINNED_ALLOWED = CALIBER_PINNED_PRESENCE + (
    "execution_status.md",
    "governance/audit_verification_baseline_2026-12-28.md",
    "stages/audit-baseline-optimization-2026-12-28/closed_loop_plan.md",
    "stages/night-relay/2026-12-27CDE_queue.md",
    "stages/night-relay/2026-12-30_queue.md",
)


def check_caliber_literals(problems):
    for rel in CALIBER_PINNED_PRESENCE:
        path = os.path.join(_CALIBER_PLANNING_BASE, rel.replace("/", os.sep))
        if not os.path.isfile(path):
            problems.append("口径留档钉住集文件缺失（检查 13 · AB-20）：%s" % rel)
            continue
        if CALIBER_FORBIDDEN_LITERAL not in read_text(path):
            problems.append("口径留档历史原文被清除（检查 13 · AB-20 append-only "
                            "留档禁改写）：%s" % rel)
    for dirpath, dirnames, filenames in os.walk(_CALIBER_PLANNING_BASE):
        dirnames[:] = [d for d in dirnames
                       if d not in (".venvs", "__pycache__", "node_modules", ".git")]
        for fn in filenames:
            if not fn.endswith(".md"):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, _CALIBER_PLANNING_BASE).replace("\\", "/")
            if rel in CALIBER_PINNED_ALLOWED:
                continue
            if CALIBER_FORBIDDEN_LITERAL in read_text(full):
                problems.append("口径混用回潮（检查 13 · AB-20）：禁止字面 "
                                "'n=21<20' 出现于留档允许集之外：%s（更正走 "
                                "execution_log 追加事件，禁在活文档新落此字面）" % rel)


def check_budget(problems):
    # 行数口径 = len(splitlines())，与批准基线对账口径一致（2089/2350；
    # 等价于 wc -l 对尾换行文件的语义；禁用 count('\n')+1，其多计尾换行 1 行/文件）
    total = 0
    ch05 = 0
    for name in gen.chapter_files():
        n = len(read_text(os.path.join(CH_DIR, name)).splitlines())
        total += n
        if name.startswith("05_"):
            ch05 = n
    if total > BUDGET_CH_TOTAL_HARD:
        problems.append("chapters 总行数 %d 超 硬上限 %d（B2 预算门；超限必须压缩回软上限内才可落盘）"
                        % (total, BUDGET_CH_TOTAL_HARD))
    elif total > BUDGET_CH_TOTAL_SOFT:
        sys.stderr.write("budget warn: chapters 总行数 %d 超 软上限 %d（预警不阻断；"
                         "回软上限内走同章零和或 §0.4 预算交易）\n"
                         % (total, BUDGET_CH_TOTAL_SOFT))
    if ch05 > BUDGET_CH05_CAP:
        problems.append("ch05 单章 %d 行超 单章上限 %d（B2 预算门；= W1 实际 438 × 1.10 校准）"
                        % (ch05, BUDGET_CH05_CAP))
    agents_n = _handwritten_lines(AGENTS_PATH)
    if agents_n > BUDGET_AGENTS_HANDWRITTEN_CAP:
        problems.append("AGENTS.md 手写面 %d 行 超 硬上限 %d（B2 预算门 Tier-1 注入面；"
                        "手写面 = 全文件剔除 generated 资产索引块）"
                        % (agents_n, BUDGET_AGENTS_HANDWRITTEN_CAP))
    index_n = len(read_text(INDEX_PATH).splitlines())
    if index_n > BUDGET_INDEX_CAP:
        problems.append("INDEX.md %d 行 超 硬上限 %d（B2 预算门 Tier-1 注入面）"
                        % (index_n, BUDGET_INDEX_CAP))


def main(argv=None):
    problems = []
    check_refs(problems)
    check_versions(problems)
    check_registry(problems)
    check_assembly(problems)
    check_archive(problems)
    check_engineering_face(problems)
    check_process_content(problems)
    check_glue_registration(problems)
    check_gate_parity(problems)
    check_tree_equiv_carriers(problems)
    check_version_ripples(problems)
    check_caliber_literals(problems)
    check_budget(problems)
    if problems:
        sys.stderr.write("lint_arch_refs: %d 项漂移\n" % len(problems))
        for p in problems[:60]:
            sys.stderr.write("  - %s\n" % p)
        return 1
    sys.stdout.write("lint_arch_refs: OK（引用可解析/版本三处一致/锚点唯一/注册表一致/"
                     "重组装一致/归档纪律/frontmatter 仅 section/过程内容探测/glue 登记对账/"
                     "G8 豁免声明式 parity/树等价登记载体/升版涟漪清单/口径字面留档纪律/预算门全过）\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
