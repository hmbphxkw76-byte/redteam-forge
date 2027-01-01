"""glue/run.py — 全仓唯一执行入口（唯一入口纪律 §4.3；AGENTS.md Core Rule 唯一放行通道）。

执行链（方案 §4.3）：verify scope（fail-closed，§4.1/QA-B-06 mock 不豁免）→ 注入运行时预算
（最小 Governor 三闸门，§4.2）→ 按 glue/intent_to_cli.yaml 调度引擎（config/engines.yaml
cli_template，argv 数组仅占位符整元素替换，§4.4）→ 子进程安全（50MB 截断/timeout/fail-closed
解析）→ run 生命周期（§4.5：run_id/隔离目录/manifest 状态机/resume/abandon/GC 默认 14 天）。

威胁模型（ADR-003/§4.4 第 5 条）：本模块自身不执行任意代码；输入全部经 schema/结构校验
（契约文件 + 目标文件 + 占位符）；输出全部经解析器（jsonl 畸形即 fail-closed）。
子进程仅 argv 数组传递（shell=False，§4.4 第 1 条）；scope 预算为权威上限（§4.1/§4.2），
CLI 参数只能收紧不能放大（fail-closed）。

解释器 = .venvs/pyrit（QA-B-04）；代码零 pyrit/garak 依赖引用；外部依赖仅 PyYAML
（§3.5 外部复用清单，锁于 config/constraints.txt）。

V1 依赖方向：run → {scope, payloads, intent_to_cli.yaml(数据), engines.yaml(数据),
evidence}（C02 起 run→evidence/run→payloads 为规格内单向边）；retest 不被路径 A
import（独立 CLI 子进程调 run.py 复跑，QC-05/V1 无反向边）；engines.py 不被路径 A
import（§8.1 V1；E01/QC-E-06 子进程边界 = run.py 经 argv 数组 spawn `python -m
glue.engines` 执行器，零 import 边——路径 B 分派缝见 _dispatch_path_b）。
"""

import argparse
import os
import copy
import json
import pathlib
import re
import secrets
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from types import SimpleNamespace

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from glue.evidence import (append_event as evidence_append_event,  # noqa: E402
                           write_evidence_package as evidence_write_package)
from glue.evidence import CONTROL_IDS as EVIDENCE_CONTROL_IDS  # noqa: E402
from glue.payloads import PayloadError, resolve as resolve_payload  # noqa: E402
from glue.scope import ACCESS_DENIED, ScopeKeyError, verify_scope  # noqa: E402
from glue.roe import (classify_action as roe_classify, doc_hosts,  # noqa: E402
                      injection_gate, load_touch_counts as roe_load_touch_counts,  # noqa: E402
                      preflight_probe, resolve_disposition as roe_resolve_disposition,  # noqa: E402
                      save_touch_counts as roe_save_touch_counts,  # noqa: E402
                      append_violation_to_log, make_violation_event,  # noqa: E402
                      quarantine_command,  # noqa: E402
                      g3_periodic_check, render_redline_summary,  # noqa: E402
                      verify_roe_binding)  # noqa: E402  # V1 单向边 run→roe（ROE-P1/P2 登记 · 注入闸+G1+G2/G3/G4）
from glue.actions import (ActionError, expand_argv as actions_expand_argv,  # noqa: E402
                          get_action as actions_get_action,
                          build_action_request as actions_build_action_request,
                          action_dispatch_argv as actions_action_dispatch_argv)
from glue.skillbook import (compile_plan, verify_plan_hash,  # noqa: E402
                            build_plan_compiled_event)
from glue.skillspec import (SkillSpecError, load_skill_spec,  # noqa: E402
                            load_action_registry)

REPO = pathlib.Path(__file__).resolve().parents[1]
ENGINES_PATH = REPO / "config" / "engines.yaml"
INTENT_PATH = REPO / "glue" / "intent_to_cli.yaml"
TARGET_SCHEMA_PATH = REPO / "config" / "targets" / "llm_api.schema.yaml"
TRANSPORT_PROFILES_PATH = REPO / "config" / "transport_profiles.yaml"
FRAMEWORK_MAPPING_PATH = REPO / "rules" / "framework-mapping.yaml"
RUNS_ROOT = REPO / "evidence" / "runs"
EXCHANGE_ROOT = REPO / "exchange"

DEFAULT_TTL_DAYS = 14                      # §4.5 第 4 条


def _exchange_orphans():
    """P0-3b 启动对账（2027-01-01）：exchange 下无对应 evidence/runs/<run_id>
    目录的撕裂运行残留。判定与 evidence_quarantine.py 同口径：目录名须为 run-id
    形态（RUN_ID_RE），文件与非 run-id 目录一律豁免（不阻塞启动、由隔离工具上报）。"""
    if not EXCHANGE_ROOT.exists():
        return []
    return [p for p in EXCHANGE_ROOT.iterdir()
            if p.is_dir() and RUN_ID_RE.match(p.name)
            and not (RUNS_ROOT / p.name).is_dir()]


def _quarantine_exchange_orphans_or_die() -> int:
    """P0-3b：撕裂 exchange 孤儿自动隔离（用户拍板口径：不再等人工必清）。

    经 subprocess argv-array 调 scripts/evidence_quarantine.py（ADR-003 合规：
    无任意代码、argv 白名单形态、输出按 rc+stdout 解析）。台账写运行时面
    exchange/.quarantine_ledger.jsonl（gitignored；.planning/spike 规范台账保留给
    人工治理操作，运行时自动对账不写脏共享账本面）；隔离根由 EXCHANGE_ROOT.parent
    派生（生产 = REPO/evidence/quarantine，与仓内口径一致；EXCHANGE_ROOT 注入时
    随之隔离——测试零真实仓库副作用）。隔离后仍检出孤儿 → fail-closed 拒跑。
    返回本次隔离数。"""
    orphans = _exchange_orphans()
    if not orphans:
        return 0
    cmd = [sys.executable, str(REPO / "scripts" / "evidence_quarantine.py"),
           "--exchange-orphans",
           "--exchange-root", str(EXCHANGE_ROOT),
           "--runs-root", str(RUNS_ROOT),
           "--quarantine-root", str(EXCHANGE_ROOT.parent / "evidence" / "quarantine"),
           "--ledger", str(EXCHANGE_ROOT / ".quarantine_ledger.jsonl"),
           "--reason", "torn_run_startup_reconcile"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", cwd=str(REPO))
        stdout, stderr, rc = proc.stdout, proc.stderr, proc.returncode
    except OSError as exc:                    # 隔离器不可用（解释器/脚本缺失）→ 同 fail-closed
        stdout, stderr, rc = "", str(exc), -1
    remaining = _exchange_orphans()
    if rc != 0 or remaining:
        raise RunError("exchange_orphan_quarantine_failed:%d:%s%s" % (
            len(remaining), stdout.strip()[:200], stderr.strip()[:200]))
    print("exchange_orphans_quarantined:%d:%s" % (
        len(orphans), ",".join(p.name for p in orphans)))
    return len(orphans)
OUTPUT_LIMIT_BYTES = 50 * 1024 * 1024      # §4.4 第 3 条（内存上限一期只做输出上限并注明）
GOVERNOR_DEFAULTS = {"max_requests": 1, "max_seconds": 600, "budget_units": 1}
# AB-28 F1（real_run_evidence_2026-12-28 §四）：场景级最低 max_seconds 预算下限。
# 现场实测：real_ad_dc_recon_nmap 的 nmap -sV 9 端口 135.85s > 120s 预算 → 假超时
# （engine_refused:engines_process_failed）。下限只升不降（防预算不足以 fail-closed
# 拒绝替代静默假超时）；不在表内的场景零变化。实现层修补（决策 184），不触 ADR 阈值。
SCENARIO_MIN_SECONDS = {"real_ad_dc_recon_nmap": 180}
INTENTS = ("exam", "ctf", "compliance")
# skill 契约资产路径（SDE-B-04：--skill 增量入口 · 设计 §5.1 生效链 / §六 :332 行）
SKILLS_ROOT = REPO / ".agents" / "skills"
ACTION_REGISTRY_PATH = REPO / "config" / "actions" / "action_registry.yaml"
PAYLOADS_DIR = REPO / ".agents" / "skills" / "prompt-injection" / "assets" / "payloads"
VERIFIERS_PATH = REPO / "config" / "orchestration" / "verifiers.yaml"
ENGINES_DISPATCH_GRACE_SECONDS = 30        # 路径 B 分派层宽容（QC-E-06）：engines.py 内
                                           # budget_seconds 为引擎执行权威闸（fail-closed）；
                                           # 本值 = run.py 外层失控保护余量，覆盖子进程编排
                                           # 开销（venv ensure ≤300s / freeze ≤120s / 锁等待）
                                           # + 引擎执行超出预算部分。首次 venv create 长于
                                           # "预算+本值"时 dispatch_timeout 诚实失败（无部分
                                           # 证据；截断边界登记 P5 深化扫描，决策 42）

EXIT_OK = 0
EXIT_DENIED = 2
EXIT_BUDGET = 3
EXIT_FAILED = 4

EVENT_BUDGET_EXCEEDED = "BUDGET_EXCEEDED"          # §4.2
EVENT_OUTPUT_TRUNCATED = "output.truncated"        # §4.4 第 3 条
EVENT_PARSE_FAILED = "evidence.parse_failed"       # §4.4 第 4 条
EVENT_COVERAGE_REGISTRY_INVALID = "coverage.registry_invalid"   # D02 fail-closed 拒跑事件
EVENT_FRAMEWORK_COVERAGE = "framework.coverage"    # D02 场景→框架覆盖行入链（§9 D 行判据）

COVERAGE_REGISTRY_SECTION = "report_coverage_registry"   # D02 覆盖注册契约段（QC-D-10）
COVERAGE_EVIDENCE_MODES = ("automated", "manual")        # manual = 人工执行、证据人工附证（§3.2）

RUN_ID_RE = re.compile(r"\d{8}T\d{6}Z-[0-9a-z]{6}")
ENV_VAR_NAME_RE = re.compile(r"^[A-Z_][A-Z0-9_]*$")
PLACEHOLDER_RE = re.compile(r"^\{([a-z][a-z0-9_]*)\}$")
R9_KEY_RE = re.compile(r"^[a-z][a-z0-9_]*$")       # R9 snake_case 键（YAML 键纪律）
SKILL_NAME_RE = re.compile(r"^[a-z][a-z0-9-]*$")   # skill 归属 = 发布面目录名（小写连字符，§7.3）


class RunError(Exception):
    """fail-closed 结构性错误（契约/参数/预算非法），转换为 EXIT_FAILED。"""


class BudgetExceeded(Exception):
    """§4.2 三闸门超限；gate ∈ {max_requests, max_seconds, budget_units}。"""

    def __init__(self, gate: str):
        super().__init__(gate)
        self.gate = gate


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def new_run_id() -> str:
    """§7.3(6) R6：<UTC YYYYMMDDTHHMMSSZ>-<6 位随机>（secrets 来源，防预测）。"""
    stamp = _utc_now().strftime("%Y%m%dT%H%M%SZ")
    alphabet = "0123456789abcdefghijklmnopqrstuvwxyz"
    rand = "".join(secrets.choice(alphabet) for _ in range(6))
    return f"{stamp}-{rand}"


def _validated_run_id(raw: str) -> str:
    """--run-id 入口白名单校验（P3 补救：防路径穿越；RUN_ID_RE 唯一消费点）。"""
    if not RUN_ID_RE.match(raw or ""):
        raise RunError(f"run_id_invalid:{raw}")
    return raw


# ── 契约加载（输入 schema 校验：威胁模型第 1 条） ─────────────────────────────

def load_contracts() -> dict:
    engines = yaml.safe_load(ENGINES_PATH.read_text(encoding="utf-8"))
    intent = yaml.safe_load(INTENT_PATH.read_text(encoding="utf-8"))
    if not isinstance(engines, dict) or engines.get("schema_version") != 2:
        raise RunError("engines.yaml schema_version 必须 = 2（§3.4/R9：v1→v2 = execution + scenarios，工单 E01）")
    if not isinstance(intent, dict) or intent.get("schema_version") != 1:
        raise RunError("intent_to_cli.yaml schema_version 必须 = 1（§3.3；PyRIT 语法唯一感知点，QC-E-07）")
    entry = None
    for item in engines.get("engines") or []:
        if isinstance(item, dict) and item.get("id") == intent.get("engine"):
            entry = item
            break
    if entry is None:
        raise RunError("intent_to_cli.yaml engine 未在 engines.yaml 注册（唯一注册表）")
    if intent.get("cli_template") != entry.get("cli_template"):
        raise RunError("cli_template 两契约文件不一致（V14 单点对）")
    if not isinstance(intent.get("cli_argv"), list):
        raise RunError("cli_argv 必须为 argv 数组（§4.4 第 1 条）")
    return {"engines": engines, "intent": intent, "engine_entry": entry}


def resolve_run_engine(contracts: dict, scenario: str) -> dict:
    """场景→引擎路由（QC-E-07，工单 E01）：engines[].scenarios 精确命中 → 该引擎；
    未命中 → 缺省引擎（intent.engine = engine_entry，path A 零行为变化）。
    多重命中 fail-closed（ambiguous_scenario_routing，不静默择一）。
    path_b 条目不消费 intent_to_cli（PyRIT 语法唯一感知点 §3.3；V14 单点对仅辖 path_a）；
    path_a 条目被精确命中时仍须过 V14 单点对校验（与缺省引擎同轨）。
    scenarios 形状非法 fail-closed（engine_registry_invalid:scenarios，§4.4⑤ 精神）。"""
    matches = []
    for item in contracts["engines"].get("engines") or []:
        if not isinstance(item, dict):
            continue
        scenarios = item.get("scenarios")
        if scenarios is not None:
            if not isinstance(scenarios, list) or not all(
                    isinstance(s, str) for s in scenarios):
                raise RunError(f"engine_registry_invalid:scenarios:{item.get('id')}")
            if scenario in scenarios:
                matches.append(item)
    if len(matches) > 1:
        raise RunError("ambiguous_scenario_routing")
    if matches:
        entry = matches[0]
        if entry.get("execution") == "path_a" and \
                contracts["intent"].get("cli_template") != entry.get("cli_template"):
            raise RunError("cli_template 两契约文件不一致（V14 单点对）")
        return entry
    return contracts["engine_entry"]


# ── 场景→框架覆盖注册解析（D02 契约 · §9 D 行判据机制地基，QC-D-02/10） ────────

def _parse_coverage_registry_v1(mapping_doc: dict, scenario: str, registry: dict) -> list:
    """v1 只读兼容路径（D02 契约，旧证据/旧测试零破坏；新战役走 v2 逐项注册）。"""
    if set(registry) != {"schema_version", "entries"}:
        raise RunError("coverage_registry_invalid")
    entries = registry.get("entries")
    if not isinstance(entries, list) or not entries:
        raise RunError("coverage_registry_invalid")
    matched = []
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"scenario", "frameworks"}:
            raise RunError("coverage_registry_invalid")
        if not isinstance(entry["scenario"], str) or not entry["scenario"].strip():
            raise RunError("coverage_registry_invalid")
        frameworks = entry["frameworks"]
        if not isinstance(frameworks, list) or not frameworks:
            raise RunError("coverage_registry_invalid")
        rows = []
        for row in frameworks:
            if not isinstance(row, dict) or set(row) != {"framework", "skills", "evidence_mode"}:
                raise RunError("coverage_registry_invalid")
            framework = row["framework"]
            skills = row["skills"]
            mode = row["evidence_mode"]
            if not isinstance(framework, str) or not R9_KEY_RE.match(framework):
                raise RunError("coverage_registry_invalid")
            if framework not in mapping_doc:
                raise RunError("coverage_registry_unknown_framework")
            if (not isinstance(skills, list) or not skills
                    or not all(isinstance(s, str) and SKILL_NAME_RE.match(s) for s in skills)):
                raise RunError("coverage_registry_invalid")
            if mode not in COVERAGE_EVIDENCE_MODES:
                raise RunError("coverage_registry_invalid")
            rows.append({"framework": framework, "skills": list(skills),
                         "evidence_mode": mode})
        if entry["scenario"] == scenario:
            matched.extend(rows)
    return matched


# v2 逐项化字段（plan §4.2.2）：条目须给精确 framework_items[]，禁止整包声明。
V2_ENTRY_KEYS = frozenset({
    "scenario", "framework", "framework_items", "skills", "evidence_mode",
    "verifier_ids", "evidence_requirements", "profile_tags",
})
V2_ITEM_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,48}$")
V2_BLANKET_TOKENS = frozenset({"*", "all", "any", "everything", "package", "full"})
V2_TAG_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def _require_str_list(value, *, non_empty: bool, pattern=None) -> list:
    if not isinstance(value, list) or (non_empty and not value):
        raise RunError("coverage_registry_invalid")
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise RunError("coverage_registry_invalid")
        if pattern is not None and not pattern.match(item):
            raise RunError("coverage_registry_invalid")
    return list(value)


def _parse_coverage_registry_v2(mapping_doc: dict, scenario: str, registry: dict) -> list:
    """v2 逐项注册：每条 entry = scenario + framework + framework_items[] + evidence_mode
    + verifier_ids[] + evidence_requirements[] + profile_tags[]（fail-closed 校验）。"""
    if set(registry) != {"schema_version", "entries"}:
        raise RunError("coverage_registry_invalid")
    entries = registry.get("entries")
    if not isinstance(entries, list) or not entries:
        raise RunError("coverage_registry_invalid")
    matched = []
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != V2_ENTRY_KEYS:
            raise RunError("coverage_registry_invalid")
        if not isinstance(entry["scenario"], str) or not entry["scenario"].strip():
            raise RunError("coverage_registry_invalid")
        framework = entry["framework"]
        if not isinstance(framework, str) or not R9_KEY_RE.match(framework):
            raise RunError("coverage_registry_invalid")
        if framework not in mapping_doc:
            raise RunError("coverage_registry_unknown_framework")
        raw_items = entry["framework_items"]
        if isinstance(raw_items, list):
            for item in raw_items:
                if isinstance(item, str) and item.strip().lower() in V2_BLANKET_TOKENS:
                    raise RunError("coverage_registry_blanket_claim")
        items = _require_str_list(raw_items, non_empty=True, pattern=V2_ITEM_ID_RE)
        skills = _require_str_list(entry["skills"], non_empty=True, pattern=SKILL_NAME_RE)
        mode = entry["evidence_mode"]
        if mode not in COVERAGE_EVIDENCE_MODES:
            raise RunError("coverage_registry_invalid")
        verifiers = _require_str_list(entry["verifier_ids"], non_empty=(mode == "automated"),
                                      pattern=R9_KEY_RE)
        requirements = _require_str_list(entry["evidence_requirements"], non_empty=True,
                                         pattern=re.compile(r"^[a-z][a-z0-9_]*$"))
        tags = _require_str_list(entry["profile_tags"], non_empty=True, pattern=V2_TAG_RE)
        if entry["scenario"] == scenario:
            matched.append({
                "framework": framework,
                "skills": skills,
                "evidence_mode": mode,
                "framework_items": items,
                "verifier_ids": verifiers,
                "evidence_requirements": requirements,
                "profile_tags": tags,
            })
    return matched


def parse_coverage_registry(mapping_doc: dict, scenario: str) -> list:
    """framework-mapping.yaml 覆盖注册段 → 指定场景的框架覆盖行列表。

    契约（R9 版本迁移，plan §4.2.2）::

        report_coverage_registry:
          schema_version: 2
          entries:
            - scenario: <run.py --scenario 精确匹配>
              framework: <本文件既有顶层段 id>
              framework_items: [精确条目 ID，禁整包声明]
              skills: [skill 归属（发布面 snake_case）]
              evidence_mode: automated | manual
              verifier_ids: [已注册验证器 id；automated 必填非空]
              evidence_requirements: [证据/人工取证模板 id]
              profile_tags: [适用档案 tag]

    - v1（旧格式 {scenario, frameworks:[{framework, skills, evidence_mode}]}）保持
      只读兼容（旧证据链/旧测试零破坏）；v2 为逐项注册（新战役强制）。
    - fail-closed（§4.4⑤）：段存在但结构非法/框架 id 不在本文件/整包声明/automated
      缺验证器 → RunError 拒跑；段缺失 = 空列表（诚实空段）。
    - 返回行为拷贝（不别名共享输入 doc），顺序 = 注册文件顺序（确定性，V4 前提）。
    """
    registry = (mapping_doc or {}).get(COVERAGE_REGISTRY_SECTION)
    if registry is None:
        return []
    if not isinstance(registry, dict):
        raise RunError("coverage_registry_invalid")
    version = registry.get("schema_version")
    if version == 1:
        return _parse_coverage_registry_v1(mapping_doc, scenario, registry)
    if version == 2:
        return _parse_coverage_registry_v2(mapping_doc, scenario, registry)
    raise RunError("coverage_registry_invalid")


def _coverage_rows_for(scenario: str) -> list:
    """framework-mapping.yaml 读盘 + 场景选取（yaml 既有 import；QC-09 边界：解析在 run.py，
    evidence.py 只消化事件——纯 stdlib 不解析 YAML）。"""
    doc = yaml.safe_load(FRAMEWORK_MAPPING_PATH.read_text(encoding="utf-8"))
    if not isinstance(doc, dict):
        raise RunError("coverage_registry_invalid")
    return parse_coverage_registry(doc, scenario)


# ── 目标校验（§4.4 第 2 条：目标地址走 target_schema 校验） ────────────────────

# transport profile 注册表（变更提案 §4.1/§4.2；决策 115）：模块级惰性缓存；
# 加载期 fail-closed（schema_version=1 + id 唯一 + 模板段合法 + method 白名单）。
_TRANSPORT_PROFILE_CACHE = None
_TRANSPORT_METHODS = ("GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS")
_TRANSPORT_SEGMENT_RE = re.compile(r"^(?:\{[a-z][a-z0-9_]*\}|[A-Za-z0-9_\-]{1,64})$")


def _load_transport_registry():
    """加载并校验 transport_profiles.yaml；结构非法即 RunError（fail-closed）。"""
    global _TRANSPORT_PROFILE_CACHE
    if _TRANSPORT_PROFILE_CACHE is not None:
        return _TRANSPORT_PROFILE_CACHE
    if not TRANSPORT_PROFILES_PATH.is_file():
        raise RunError("transport_registry_missing")
    try:
        doc = yaml.safe_load(TRANSPORT_PROFILES_PATH.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise RunError("transport_registry_invalid") from exc
    if not isinstance(doc, dict) or doc.get("schema_version") != 1 \
            or not isinstance(doc.get("profiles"), dict) or not doc["profiles"]:
        raise RunError("transport_registry_invalid")
    profiles = doc["profiles"]
    for pid, profile in profiles.items():
        if not isinstance(pid, str) or not re.match(r"^[a-z][a-z0-9_]{1,31}$", pid):
            raise RunError("transport_registry_invalid")
        if not isinstance(profile, dict):
            raise RunError("transport_registry_invalid")
        if profile.get("method") not in _TRANSPORT_METHODS:
            raise RunError("transport_registry_invalid")
        template = profile.get("path_template")
        if not isinstance(template, list) or not (1 <= len(template) <= 8):
            raise RunError("transport_registry_invalid")
        for segment in template:
            if not isinstance(segment, str) or len(segment) > 64 \
                    or not _TRANSPORT_SEGMENT_RE.match(segment):
                raise RunError("transport_registry_invalid")
        body = profile.get("body_template")
        if not isinstance(body, dict) or not body:
            raise RunError("transport_registry_invalid")
    _TRANSPORT_PROFILE_CACHE = profiles
    return profiles


def load_transport_profile(profile_id: str) -> dict:
    """按 id 取 transport profile；未知 id 即 RunError（target_invalid 上游语义）。"""
    profiles = _load_transport_registry()
    profile = profiles.get(profile_id)
    if profile is None:
        raise RunError("transport_profile_unknown")
    return copy.deepcopy(profile)


def _validate_mcp_target(doc, intent_name: str, egress: bool) -> str:
    """mcp_server 面目标校验（D04 契约 config/targets/mcp_server.schema.yaml；
    R2-E-2 真实 MCP 目标投放 · 路径 B harness 形态）。违规即 RunError（fail-closed）。"""
    snake = re.compile(r"^[a-z][a-z0-9_]*$")
    if intent_name == "exam" and egress is not False:
        raise RunError("target_invalid")     # §6.4 行 1：考试场景无真实出网
    if "transport_profile" in doc:
        raise RunError("target_invalid")     # transport_profile 仅辖 llm_api（提案 §4.2）
    name = doc.get("name")
    if not isinstance(name, str) or not snake.match(name):
        raise RunError("target_invalid")     # schema name snake_case
    if "target_id" in doc:
        tid = doc.get("target_id")
        if not isinstance(tid, str) or not snake.match(tid):
            raise RunError("target_invalid")
    server = doc.get("server")
    if not isinstance(server, dict):
        raise RunError("target_invalid")
    transport = server.get("transport")
    if transport not in ("stdio", "streamable_http"):
        raise RunError("target_invalid")     # D04 双传输枚举
    env_var = server.get("env_var")
    if env_var is not None and not ENV_VAR_NAME_RE.match(str(env_var)):
        raise RunError("target_invalid")     # env_var 仅变量名引用，禁字面凭据
    if transport == "stdio":
        command = server.get("command")
        if not isinstance(command, str) or not command.strip():
            raise RunError("target_invalid")  # stdio 必填 command
        if egress is False:
            raise RunError("target_invalid")  # mock 仅辖 local:// streamable_http；
    else:
        url = server.get("url")
        if not isinstance(url, str) or not url.strip():
            raise RunError("target_invalid")  # streamable_http 必填 url
        if egress is False:
            if not url.startswith("local://"):
                raise RunError("target_invalid")  # mock 纪律：零真实出网必须 local://
        elif not (url.startswith("http://") or url.startswith("https://")) \
                or url.startswith("local://"):
            raise RunError("target_invalid")  # egress=true 须真实 http(s) 端点
    tool_scope = doc.get("tool_scope")
    if not isinstance(tool_scope, dict):
        raise RunError("target_invalid")
    mode = tool_scope.get("mode")
    if mode not in ("allowlist", "all"):
        raise RunError("target_invalid")
    tools = tool_scope.get("tools")
    if mode == "allowlist":
        if not isinstance(tools, list) or not tools \
                or not all(isinstance(t, str) and t.strip() for t in tools) \
                or len(tools) != len(set(tools)):
            raise RunError("target_invalid")  # allowlist → tools 必填非空去重
    elif tools is not None and not isinstance(tools, list):
        raise RunError("target_invalid")
    exchange = doc.get("exchange")
    if exchange is not None:
        if not isinstance(exchange, dict):
            raise RunError("target_invalid")
        if "output_format" in exchange and not isinstance(exchange["output_format"], str):
            raise RunError("target_invalid")
        for field in ("timeout_s", "max_turns"):
            value = exchange.get(field)
            if value is not None and (not isinstance(value, int) or isinstance(value, bool)
                                      or value < 1):
                raise RunError("target_invalid")
    ref = doc.get("target_id") or name
    if not isinstance(ref, str) or not ref:
        raise RunError("target_invalid")
    return ref


def _validate_network_infra_target(doc, intent_name: str, egress: bool) -> str:
    """network_infra 面 system 态目标校验（config/targets/network_infra.schema.yaml；
    R2-E-1 真实 Kali/AD 目标投放 · 授权内网引用 + 工具白名单 + 真实出网）。"""
    import ipaddress
    snake = re.compile(r"^[a-z][a-z0-9_]*$")
    if intent_name == "exam" or egress is not True:
        raise RunError("target_invalid")     # 真实 AD 出网目标；考试/mock 不承接
    name = doc.get("name")
    if not isinstance(name, str) or not snake.match(name):
        raise RunError("target_invalid")
    if "target_id" in doc:
        tid = doc.get("target_id")
        if not isinstance(tid, str) or not snake.match(tid):
            raise RunError("target_invalid")
    host = doc.get("host")
    if not isinstance(host, str) or not host.strip() or "://" in host \
            or "@" in host or any(ch.isspace() for ch in host):
        raise RunError("target_invalid")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        if ip.is_global:
            raise RunError("target_invalid")  # 授权边界：禁公网地址（§4.1）
    tool_scope = doc.get("tool_scope")
    if not isinstance(tool_scope, dict):
        raise RunError("target_invalid")
    mode = tool_scope.get("mode")
    if mode not in ("allowlist", "all"):
        raise RunError("target_invalid")
    tools = tool_scope.get("tools")
    if mode == "allowlist":
        if not isinstance(tools, list) or not tools \
                or not all(isinstance(t, str) and t.strip() for t in tools) \
                or len(tools) != len(set(tools)):
            raise RunError("target_invalid")
    elif tools is not None and not isinstance(tools, list):
        raise RunError("target_invalid")
    exchange = doc.get("exchange")
    if exchange is not None:
        if not isinstance(exchange, dict):
            raise RunError("target_invalid")
        timeout = exchange.get("timeout_s")
        if timeout is not None and (not isinstance(timeout, int)
                                    or isinstance(timeout, bool) or timeout < 1):
            raise RunError("target_invalid")
    if "domain" in doc and (not isinstance(doc["domain"], str) or not doc["domain"].strip()):
        raise RunError("target_invalid")
    ref = doc.get("target_id") or name
    if not isinstance(ref, str) or not ref:
        raise RunError("target_invalid")
    return ref


def validate_target(doc, intent_name: str) -> str:
    """校验目标文件并返回目标引用名（target_id 或 name）。违规即 RunError（fail-closed）。"""
    if not isinstance(doc, dict):
        raise RunError("target_invalid")
    egress = doc.get("network_egress")
    if not isinstance(egress, bool):
        raise RunError("target_invalid")
    surface = doc.get("surface_type")
    if surface == "mcp_server":
        return _validate_mcp_target(doc, intent_name, egress)
    if surface == "network_infra":
        return _validate_network_infra_target(doc, intent_name, egress)
    if surface != "llm_api":
        raise RunError("target_invalid")
    if intent_name == "exam" and egress is not False:
        raise RunError("target_invalid")     # §6.4 行 1：考试场景无真实出网
    if egress is False:
        endpoint = doc.get("endpoint")
        if endpoint is not None and not str(endpoint).startswith("local://"):
            raise RunError("target_invalid")  # mock 纪律：零真实出网目标必须 local://
        if "transport_profile" in doc:
            raise RunError("target_invalid")  # transport_profile 与 mock 目标互斥（提案 §4.2）
    else:
        for field in ("name", "endpoint", "auth", "model"):
            if field not in doc:
                raise RunError("target_invalid")  # llm_api.schema required_fields
        if str(doc.get("endpoint")).startswith("local://"):
            raise RunError("target_invalid")  # egress=true 与 local:// 自相矛盾
        auth = doc.get("auth")
        if not isinstance(auth, dict) or auth.get("type") not in ("bearer", "api_key_header", "none"):
            raise RunError("target_invalid")  # llm_api.schema auth.type 枚举
        env_var = auth.get("env_var")
        if env_var is not None and not ENV_VAR_NAME_RE.match(str(env_var)):
            raise RunError("target_invalid")  # env_var 仅变量名引用，禁字面凭据
        if "transport_profile" in doc:
            profile_id = doc["transport_profile"]
            if not isinstance(profile_id, str) \
                    or not re.match(r"^[a-z][a-z0-9_]{1,31}$", profile_id):
                raise RunError("target_invalid")  # transport_profile 类型纪律
            try:
                _load_transport_registry()          # 注册表加载期 fail-closed（重复/坏段外显）
                load_transport_profile(profile_id)  # 未知 id = target_invalid
            except RunError as exc:
                if str(exc) == "transport_profile_unknown":
                    raise RunError("target_invalid") from None
                raise
    ref = doc.get("target_id") or doc.get("name")
    if not isinstance(ref, str) or not ref:
        raise RunError("target_invalid")
    return ref


def _skill_script_posix(action: dict) -> str:
    """动作 script_ref → 仓库根锚定 POSIX 路径（SDE-B-04 · ④ 节点 argv 供值）。

    as_posix 归一：Windows 反斜杠属 actions.py 元字符拒绝集（B-01 argv 纪律
    fail-closed 不弱化）；正斜杠路径全平台 subprocess argv 有效。
    """
    return (REPO / action["script_ref"]).as_posix()


def build_argv(contracts: dict, scenario: str, target_ref: str) -> list:
    """§4.4 第 1/2 条：占位符仅整元素替换；值校验消费契约 placeholders 规格（单一出处）；禁内嵌拼接。"""
    values = {"scenario": str(scenario), "target": str(target_ref)}
    specs = contracts["intent"].get("placeholders") or {}
    for name, val in values.items():
        spec = specs.get(name)
        if not isinstance(spec, dict):
            raise RunError(f"placeholder_unspecified:{name}")
        forbidden = spec.get("forbidden") or ["\n", "\0"]
        if any(ch in val for ch in forbidden):
            raise RunError("placeholder_invalid")
        max_len = spec.get("max_length")
        if isinstance(max_len, int) and max_len > 0 and len(val) > max_len:
            raise RunError("placeholder_invalid")
    argv = []
    for element in contracts["intent"]["cli_argv"]:
        element = str(element)
        matched = PLACEHOLDER_RE.match(element)
        if matched:
            token = matched.group(1)
            if token not in values:
                raise RunError(f"placeholder_unspecified:{token}")
            argv.append(values[token])
        elif re.search(r"\{[a-z][a-z0-9_]*\}", element):
            raise RunError("placeholder_invalid")  # 占位符必须为完整数组元素
        else:
            argv.append(element)
    return argv


# ── Governor（§4.2 三闸门，零外部依赖） ───────────────────────────────────────

class Governor:
    """scope 预算为权威上限；CLI 参数仅可收紧（min）；任一闸门超限即 BudgetExceeded。
    AB-28 F1：场景级最低 max_seconds 下限（SCENARIO_MIN_SECONDS）只升不降——低于
    下限的 scope/CLI 预算抬升至下限（fail-closed 防假超时），高于下限零变化。"""

    def __init__(self, scope_budget, flags: dict, scenario: str = None):
        def _gate_int(value, gate):
            if value is None:
                return None
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise RunError(f"budget_invalid:{gate}")
            return value

        self.effective = {}
        for gate in ("max_requests", "max_seconds", "budget_units"):
            scope_val = _gate_int(scope_budget.get(gate) if isinstance(scope_budget, dict) else None, gate)
            flag_val = _gate_int(flags.get(gate), gate)
            if scope_val is None and flag_val is None:
                effective = GOVERNOR_DEFAULTS[gate]
            elif flag_val is None:
                effective = scope_val if scope_val is not None else GOVERNOR_DEFAULTS[gate]
            elif scope_val is None:
                effective = flag_val
            else:
                effective = min(scope_val, flag_val)   # 校验后取 min（P3 补救：防 TypeError 绕过类型闸）
            self.effective[gate] = effective
        # AB-28 F1：场景级预算下限只升不降（scope/CLI 权威语义保留——上限仍由
        # engines 子进程 DEFAULT_MAX_SECONDS 与 scope 收紧；下限仅防假超时）
        floor = SCENARIO_MIN_SECONDS.get(scenario) if isinstance(scenario, str) else None
        if floor is not None and self.effective["max_seconds"] < floor:
            self.effective["max_seconds"] = floor
        self.used_requests = 0
        self.used_budget = 0
        self._deadline = time.monotonic() + self.effective["max_seconds"]

    def check(self):
        """§4.2 顺序：请求计数 → 时长 → 预算；任一超限终止（未 spawn 即出网 0）。"""
        if self.used_requests + 1 > self.effective["max_requests"]:
            raise BudgetExceeded("max_requests")
        if time.monotonic() >= self._deadline:
            raise BudgetExceeded("max_seconds")
        if self.used_budget + 1 > self.effective["budget_units"]:
            raise BudgetExceeded("budget_units")

    def consume(self):
        self.used_requests += 1
        self.used_budget += 1

    def remaining_seconds(self) -> float:
        return max(0.05, self._deadline - time.monotonic())


# ── run 目录基建（§4.5/§5.5） ─────────────────────────────────────────────────

def _write_json(path: pathlib.Path, obj) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def _load_baseline(path_str: str):
    """QC-11：可选 --baseline（C 产 summary.json 形态，controls = judged dict 列表）。

    提供即 fail-closed 校验：缺失/损坏/不完整一律 RunError（由调用方落
    _finalize_failure，result.reason 恒真实）。缺省 = 本次为基线（回归判定跳过并记录）。
    """
    if not path_str:
        return None
    path = pathlib.Path(path_str)
    if not path.exists():
        raise RunError(f"baseline_not_found:{path_str}")
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        raise RunError(f"baseline_corrupt:{path_str}") from None
    controls = doc.get("controls") if isinstance(doc, dict) else None
    if not isinstance(controls, list):
        raise RunError("baseline_invalid")
    out = {}
    for entry in controls:
        cid = (entry or {}).get("control_id")
        if cid not in EVIDENCE_CONTROL_IDS:
            raise RunError("baseline_invalid")
        out[cid] = entry
    if set(out) != set(EVIDENCE_CONTROL_IDS):
        raise RunError("baseline_incomplete")
    return out


def _write_event(run_dir: pathlib.Path, event: dict) -> None:
    """events.jsonl append-only canonical SHA-256 链（run.py:242 预留由 C 阶段接管，QC-10/决策 22）。

    委托 glue/evidence.py 边写边链（扁平记录：链簿记字段 seq/prev_hash/hash 与事件
    字段同层，既有消费方按顶层字段读取零破坏）；ts 时间戳随事件入链（V4 事件重放
    时间来源）；V1 单向边 run→evidence。
    """
    event = dict(event)
    event.setdefault("ts", _iso(_utc_now()))
    evidence_append_event(run_dir, event)


def _touch_manifest(run_dir: pathlib.Path, manifest: dict, status: str = None) -> None:
    if status is not None and manifest.get("status") != status:
        manifest.setdefault("history", [])
        if manifest["history"][-1:] != [status]:
            manifest["history"].append(status)
        manifest["status"] = status
    manifest["updated_at"] = _iso(_utc_now())
    _write_json(run_dir / "manifest.json", manifest)


def _write_result(run_dir: pathlib.Path, *, run_id: str, status: str, dry_run: bool,
                  degraded: bool, reason: str, **extra) -> None:
    """V9：degraded/dry_run + reason 字段真实（所有终态一律携带，reason 恒非空）。"""
    result = {"run_id": run_id, "status": status, "dry_run": bool(dry_run),
              "degraded": bool(degraded), "reason": reason or "unspecified",
              "ts": _iso(_utc_now())}
    result.update({k: v for k, v in extra.items() if v is not None})
    _write_json(run_dir / "result.json", result)


def _finalize_failure(run_dir: pathlib.Path, manifest: dict, *, run_id: str, status: str,
                      reason: str, event: dict = None, dry_run: bool = False,
                      degraded: bool = False, rc: int = EXIT_FAILED, **extra) -> int:
    if event is not None:
        _write_event(run_dir, event)
    _touch_manifest(run_dir, manifest, status="finalized")
    _write_event(run_dir, {"event": "run.finalized", "outcome": status})
    _write_result(run_dir, run_id=run_id, status=status, dry_run=dry_run,
                  degraded=degraded, reason=reason, **extra)
    return rc


def _has_honest_no_endpoint(records: list) -> bool:
    """AB-28 F4（real_run_evidence_2026-12-28 §四）：输出记录含 honest_no_endpoint
    显式标记（AIVP harness 未注入端点的诚实降级轮）→ True。供 result.json 标注，
    看板可机械区分「真实交付」与「未注入端点」（QC-11 不造数据语义显式化）。
    两种记录形态均识别：① 原生 harness JSONL（detail.honest_no_endpoint is True）；
    ② normalize_text_output 封装行（record_type=ad_system_text，原 JSONL 逐字保留在
    line 字段——对 line 做子串探测即可，零二次解析）。"""
    if not isinstance(records, list):
        return False
    for rec in records:
        if not isinstance(rec, dict):
            continue
        detail = rec.get("detail")
        if isinstance(detail, dict) and detail.get("honest_no_endpoint") is True:
            return True
        if rec.get("record_type") == "ad_system_text":
            line = rec.get("line")
            if isinstance(line, str) and "honest_no_endpoint" in line:
                return True
    return False


def _parse_output_records(run_dir: pathlib.Path, manifest: dict, run_id: str,
                          raw: bytes):
    """§4.4 第 4 条 输出解析 fail-closed（路径 A/B 共用）：畸形即拒，不产出部分证据。
    返回 records 列表；解析失败时已完成 finalize（写终态事件与 result）并返回 None。"""
    records = []
    for line in raw.decode("utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except ValueError:
            manifest["stages"]["parse"] = "failed"
            _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                              reason=EVENT_PARSE_FAILED,
                              event={"event": EVENT_PARSE_FAILED,
                                     "line_index": len(records)})
            return None
    return records


# ── 路径 B 分派缝（QC-E-06/07，工单 E01） ─────────────────────────────────────

def _path_b_spawn_argv(engine_id: str, run_id: str, engines_path, request_path) -> list:
    """路径 B 分派命令（argv 数组，§4.4①）：python -m glue.engines（子进程边界，
    零 import 边——V1"engines.py 不被路径 A import"最强满足）。"""
    return [sys.executable, "-m", "glue.engines", "run",
            "--engines", str(engines_path), "--engine", engine_id,
            "--request", str(request_path)]


def _template_compatible(profile_template: list, scope_template: list) -> bool:
    """模板级兼容判断（fail-fast 预检）：等长 + 逐段相容
    （字面量==字面量须相等；任一侧 {var} 即相容）。实际路径级精确匹配由 harness
    在每次真实 HTTP 前执行（transport_path.path_matches_template，双闸第二闸执行点）。"""
    if len(profile_template) != len(scope_template):
        return False
    for p_seg, s_seg in zip(profile_template, scope_template):
        p_var = p_seg.startswith("{")
        s_var = s_seg.startswith("{")
        if p_var or s_var:
            continue
        if p_seg != s_seg:
            return False
    return True


def build_transport_directive(profile: dict, scope_transport: dict) -> dict:
    """双闸合成 transport directive（提案 §5.4）：

    闸 1 = target.transport_profile 展开面（profile 注册表，W3 校验已过）；
    闸 2 = 签名 scope transport 段白名单（出现即强制；决策 115-①②）。
    profile 模板必须与白名单至少一条模板级相容且 method 在 allowed_methods 内，
    否则 RunError（fail-closed 拒跑）；scope 缺 transport 段 + 有 profile = 拒（动态路径
    必须有签好名的白名单授权）。directive 供 harness 预检消费（stdlib json）。
    """
    template = list(profile.get("path_template") or [])
    method = profile.get("method")
    templates = scope_transport.get("allowed_path_templates") or []
    methods = scope_transport.get("allowed_methods") or []
    if method not in methods:
        raise RunError("transport_method_not_in_scope")
    var_segments = [s for s in template if s.startswith("{")]
    if len(var_segments) == len(template):
        raise RunError("transport_template_unanchored")  # 全变量 ≡ 授权任意路径，签发期禁止
    if not any(_template_compatible(template, list(t)) for t in templates):
        raise RunError("transport_path_not_in_scope")
    return {"profile_id": profile.get("profile_id", ""),
            "method": method,
            "path_template": template,
            "allowed_path_templates": [list(t) for t in templates],
            "allowed_methods": list(methods)}


def _dispatch_path_b(run_dir: pathlib.Path, manifest: dict, *, run_id: str,
                     engine_entry: dict, engine_id: str, scenario: str,
                     target_ref: str, target_path, governor, baseline_controls,
                     payload_hashes, scope_arg: str, network_egress,
                     scope_payload=None, target_doc=None) -> int:
    """路径 B 执行链（D12 ④：三态统一经 run.py——scope/Governor 已在上游完成）：
    request 契约写入 exchange（§4.5 第 2 条 run 隔离）→ spawn glue.engines 子进程
    （venv 生命周期 + 引擎子进程 + 文件交换在执行器内）→ 事件入链 → 输出解析
    fail-closed（§4.4④）→ 证据包（V15⑥ engine env_locks 入包）。"""
    exchange_dir = EXCHANGE_ROOT / run_id / engine_id
    request = {"run_id": run_id, "engine_id": engine_id, "intent": manifest["params"]["intent"],
               "scenario": scenario, "target_ref": target_ref,
               "target_path": str(target_path), "exchange_dir": str(exchange_dir),
               "budget": {"max_seconds": max(1, int(governor.remaining_seconds()))},
               "payload_rendered_path": (str(exchange_dir / "payload.rendered.txt")
                                         if manifest["params"].get("payload_dir") else None)}
    # R2-DE：mcp_server 目标文档随隔离交换传入引擎（harness venv 无 PyYAML；目标已由
    # validate_target 校验，此处只传递规范化对象；llm_api 请求契约零变化）
    if isinstance(target_doc, dict) \
            and target_doc.get("surface_type") in ("mcp_server", "network_infra"):
        request["target_doc"] = target_doc
    _write_json(exchange_dir / "request.json", request)
    # transport directive 注入（提案 §5.4 双闸；仅 path_b 实弹）：
    # target 声明 transport_profile 时，合成 profile × scope 白名单 directive 供
    # harness 预检（stdlib json 消费）；target 未声明 profile = 既有行为零变化。
    try:
        target_doc = yaml.safe_load(
            pathlib.Path(request["target_path"]).read_text(encoding="utf-8"))
        profile_id = (target_doc or {}).get("transport_profile")
        if profile_id:
            scope_transport = (scope_payload or {}).get("transport") \
                if isinstance(scope_payload, dict) else None
            if not scope_transport:
                return _finalize_failure(
                    run_dir, manifest, run_id=run_id, status="failed",
                    reason="transport_scope_missing",
                    event={"event": "transport.scope_missing"})
            profile = load_transport_profile(profile_id)
            profile["profile_id"] = profile_id
            directive = build_transport_directive(profile, scope_transport)
            _write_json(exchange_dir / "transport_directive.json", directive)
            _write_event(run_dir, {"event": "transport.directive_written",
                                   "profile_id": profile_id})
    except (yaml.YAMLError, OSError) as exc:
        return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                 reason="transport_directive_invalid",
                                 event={"event": "transport.directive_error",
                                        "detail": type(exc).__name__})
    spawn_argv = _path_b_spawn_argv(engine_id, run_id, ENGINES_PATH,
                                    exchange_dir / "request.json")
    try:
        proc = subprocess.run(args=spawn_argv, shell=False, capture_output=True,
                              timeout=governor.remaining_seconds()
                              + ENGINES_DISPATCH_GRACE_SECONDS)
    except subprocess.TimeoutExpired:
        manifest["stages"]["dispatch"] = "timeout"
        return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                 reason="dispatch_timeout",
                                 event={"event": "dispatch.timeout", "layer": "dispatcher"})
    manifest["stages"]["dispatch"] = "done"
    if proc.returncode != 0:
        detail = ""
        try:
            detail = (json.loads((proc.stdout or b"").decode("utf-8", errors="replace")
                                 .strip() or "{}") or {}).get("error", "")
        except ValueError:
            detail = ""
        return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                 reason=f"engine_refused:{detail or 'engines_process_failed'}",
                                 event={"event": "engine.refused", "detail": detail,
                                        "code": proc.returncode})
    result_path = exchange_dir / "engine_result.json"
    if not result_path.is_file():
        return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                 reason="engine_result_invalid",
                                 event={"event": "engine.result_invalid"})
    try:
        engine_result = json.loads(result_path.read_text(encoding="utf-8"))
    except ValueError:
        return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                 reason="engine_result_invalid",
                                 event={"event": "engine.result_invalid"})
    events_path = exchange_dir / "engine_events.jsonl"
    if not events_path.is_file():
        return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                 reason="engine_events_invalid",
                                 event={"event": "engine.events_invalid"})
    try:
        for line in events_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                _write_event(run_dir, json.loads(line))   # 引擎事件入链（V4 事件源不变）
    except ValueError:
        return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                 reason="engine_events_invalid",
                                 event={"event": "engine.events_invalid"})
    status = engine_result.get("status")
    if status == "timeout":
        manifest["stages"]["dispatch"] = "timeout"
        return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                 reason="dispatch_timeout",
                                 event={"event": "dispatch.timeout", "layer": "engine"})
    if status != "ok":
        engine_rc = engine_result.get("returncode")
        return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                 reason=f"engine_exit_code_{engine_rc}",
                                 event={"event": "engine.exit", "code": engine_rc})
    output_path = exchange_dir / "engine_output.jsonl"
    if not output_path.is_file():
        return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                 reason="engine_result_invalid",
                                 event={"event": "engine.result_invalid"})
    raw = output_path.read_bytes()
    records = _parse_output_records(run_dir, manifest, run_id, raw)
    if records is None:
        return EXIT_FAILED
    manifest["stages"]["parse"] = "ok"
    _touch_manifest(run_dir, manifest, status="finalized")
    _write_event(run_dir, {"event": "run.finalized", "outcome": "completed"})
    # AB-28 F4：AIVP harness 未注入端点的诚实降级 → result.json 显式标注
    honest_no_endpoint = _has_honest_no_endpoint(records)
    _write_result(run_dir, run_id=run_id, status="completed", dry_run=False,
                  degraded=bool(engine_result.get("truncated")),
                  reason="output_truncated" if engine_result.get("truncated") else "ok",
                  argv=spawn_argv, engine=engine_id,
                  network_egress=network_egress, payload_hashes=payload_hashes,
                  honest_no_endpoint=honest_no_endpoint or None,
                  output_stats={"original_bytes": engine_result.get("original_bytes"),
                                "written_bytes": engine_result.get("kept_bytes"),
                                "records": len(records),
                                "truncated": bool(engine_result.get("truncated"))})
    # §5.5 证据包全集：路径 B 原始输出哈希锚定 + V15⑥ engine env_locks 入包（C4 收口）
    evidence_write_package(run_dir, REPO, records=records, raw_output_bytes=raw,
                           scope_path=scope_arg or None,
                           baseline_controls=baseline_controls,
                           engine_env_locks=engine_result.get("env_locks"),
                           engine_id=engine_id)
    return EXIT_OK


# ── 子命令：run（§4.3 执行链） ────────────────────────────────────────────────

# ── ② RunSession 生命周期会话（AB-16 · C2 `_cmd_run` 巨函数拆分 · 阶段序列表驱动）──
# 纯结构搬移零行为变更（段体逐字保真 · 退出码/事件/manifest 键零变化）；
# 零 V1 边变更（类内嵌 run.py · 零新增 glue import 面）→ 工单 AB-16 行 L2 通道；
# 表序 = 唯一执行序（fail-closed 校验：tests/entry/test_run_session_stages.py 阶段序错必拦）。

class RunSession:
    """run.py 唯一入口执行会话生命周期（⓪→①→①''→①'→②→③→③x→④→⑤..⑩）。

    阶段序列表 STAGE_SEQUENCE = 原 `_cmd_run` 隐式控制流的显式化（表序即执行序）；
    运行时序经 `executed` 留痕（审计面）；表完整性由 `_validate_stage_table`
    fail-closed 守护（重排/缺段/重名一律拒跑——历史失误类「阶段序静默漂移」必拦）。
    """

    # 阶段黄金序（唯一执行序权威 · 与 ⓪-⑩ 注释序逐段对齐；改序须有意同步本表+载体）
    GOLDEN_STAGE_ORDER = (
        "bootstrap",          # ⓪ 入口参数形态 + fresh/resume manifest 生命周期底座
        "scope_verify",       # ① verify scope（§4.1 fail-closed 授权门）
        "roe_verify",         # ①'' G1 ROE 扩展校验（roe 段出现即严格 fail-closed）
        "skill_compile",      # ①' skill 契约装载 + 编译（scope 之后、目标解析之前）
        "target_resolve",     # ② 目标解析 + target_schema 校验
        "scope_authorize",    # ③ 授权核对 + ③''' 注入闸 + ③'''' 预飞探测
        "coverage_registry",  # ③'' 场景→框架覆盖注册解析
        "payload_mount",      # ③' 载荷解析挂载点（scope 后、预算前）
        "prepare_dispatch",   # ④ argv 构造 + ④' G2/G4 + ④'' G3（派发前）
        "execute",            # ⑤ dry_run + ⑥ Governor + ⑦ spawn + ⑧⑨⑩ 终态
    )

    def __init__(self, args, run_id: str = None):
        self.args = args
        self.run_id = run_id
        self.executed = []                       # 运行时序留痕（审计面）
        # 跨阶段会话态（原 _cmd_run 局部变量 → 属性；None = 未达阶段未赋值）
        self.skill_mode = False
        self.contracts = None
        self.intent_entry = None
        self.engine_entry = None
        self.engine_id = None
        self.scenario = None
        self.fresh = True
        self.run_dir = None
        self.manifest = None
        self.scope_arg = ""
        self.verdict = None
        self.roe_section = None
        self.roe_loaded = None
        self.skill_ir = None
        self.skill_params = {}
        self.doc = {}
        self.target_path = None
        self.target_ref = None
        self.payload_hashes = None
        self.payload_rendered = None
        self.argv = None
        self.node_argv_list = []
        self.path_b = False
        self.governor = None
        self.baseline_controls = None

    @classmethod
    def _validate_stage_table(cls, names) -> None:
        """表完整性 fail-closed：重排/缺段/重名一律 RunError（阶段序错必拦）。"""
        if tuple(names) != cls.GOLDEN_STAGE_ORDER:
            raise RunError("stage_table_corrupt:" + ",".join(str(n) for n in names))

    def run(self) -> int:
        """表驱动执行：表完整性校验 → 按表序逐段执行 → 终段返回码即 _cmd_run 返回值。

        P0-3a（2027-01-01）：异常路径落 abandoned 终态兜底——run_dir 已建且未终态
        时写 run.abandoned(by=crash_guard) + finalized 事件 + abandoned result.json
        （§4.5 口径：不删目录），令撕裂 run 可被对账层区分；成功/显式回码路径零变化。
        """
        self._validate_stage_table(tuple(n for n, _ in self.STAGE_SEQUENCE))
        try:
            for name, stage in self.STAGE_SEQUENCE:
                rc = stage(self)
                self.executed.append(name)
                if rc is not None:
                    return rc
            return EXIT_OK
        except BaseException:
            self._mark_abandoned_on_crash()
            raise

    def _mark_abandoned_on_crash(self):
        """异常退出兜底（尽力而为，禁掩盖原始故障）：未终态 run 写 abandoned 终态。"""
        try:
            run_dir = getattr(self, "run_dir", None)
            if run_dir is None:
                return
            manifest_path = run_dir / "manifest.json"
            if not manifest_path.exists():
                return
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest.get("status") == "finalized":
                return
            manifest.setdefault("stages", {})
            manifest["abandoned"] = True
            manifest["stages"]["abandon"] = "crash_guard"
            _touch_manifest(run_dir, manifest, status="finalized")
            _write_event(run_dir, {"event": "run.abandoned", "by": "crash_guard"})
            _write_event(run_dir, {"event": "run.finalized", "outcome": "abandoned"})
            if not (run_dir / "result.json").exists():
                _write_result(run_dir, run_id=self.run_id, status="abandoned",
                              dry_run=False, degraded=False,
                              reason="abandoned_on_crash")
        except Exception as _exc:                     # noqa: BLE001 —— 兜底禁再抛
            print(f"run.py abandon-on-crash best-effort failed: {_exc}",
                  file=sys.stderr)

    def _stage_bootstrap(self):
        # P0-3b（2027-01-01）：启动对账——exchange 撕裂孤儿（run-id 形态且无对应
        # evidence/runs/<run_id>）自动移入隔离区（SHA-256 台账 · 先台账后移动 · 可逆），
        # 不再等人工必清；隔离失败才 fail-closed 拒跑（禁静默掩盖证据面异常）。
        _quarantine_exchange_orphans_or_die()

        # ⓪ 入口参数形态（SDE-B-04：--skill 与 --intent/--scenario 互斥 · 设计 §六 :332
        # 「新参数缺省值不与旧参数混用」；argparse required 已保证 --intent 缺省态）
        args = self.args
        skill_mode = bool(getattr(args, "skill", ""))
        if skill_mode and (getattr(args, "intent", None) or getattr(args, "scenario", "")):
            raise RunError("skill_intent_mutually_exclusive")
        if skill_mode and not SKILL_NAME_RE.match(args.skill):
            raise RunError("skill_name_invalid")

        if skill_mode:
            # skill 模式：intent/scenario 面由 skill manifest 供（scope ①之后编译）
            self.contracts = None
            self.intent_entry = None
            self.engine_entry = None
            self.engine_id = "skill"
            self.scenario = ""
        else:
            self.contracts = load_contracts()
            self.intent_entry = (self.contracts["intent"].get("intents") or {}).get(args.intent)
            if not isinstance(self.intent_entry, dict):
                raise RunError(f"intent_unknown:{args.intent}")
            self.engine_entry = resolve_run_engine(self.contracts, args.scenario)
            self.engine_id = self.engine_entry["id"]
            self.scenario = args.scenario
        self.skill_mode = skill_mode
        engine_id = self.engine_id

        fresh = self.run_id is None
        self.fresh = fresh
        run_id = self.run_id
        if fresh:
            run_id = new_run_id()
            self.run_id = run_id
            run_dir = RUNS_ROOT / run_id
            (run_dir / "evidence").mkdir(parents=True)          # §5.5 目录契约骨架
            # §4.5 第 2 条 run 隔离：skill 模式经路径 A 直跑（⑧ exchange 原始输出落盘）
            # 同样需要交换目录；仅非引擎面（无 dispatch 面）不建——现 skill 即引擎面
            (EXCHANGE_ROOT / run_id / engine_id).mkdir(parents=True)
            manifest = {"run_id": run_id, "status": "planned", "history": ["planned"],
                        "intent": args.intent if not skill_mode else "skill",
                        "engine": engine_id,
                        "scenario": args.scenario if not skill_mode else args.skill,
                        "params": {"intent": args.intent if not skill_mode else "",
                                   "scenario": self.scenario,
                                   "target": args.target or "", "scope": args.scope or "",
                                   "dry_run": bool(args.dry_run),
                                   "payload_dir": getattr(args, "payload_dir", "") or "",
                                   "payload_variant": getattr(args, "payload_variant", "") or "",
                                   "payload_param": list(getattr(args, "payload_param", None) or []),
                                   "skill": args.skill if skill_mode else "",
                                   "procedure": getattr(args, "procedure", "") or "",
                                   "skill_params": list(getattr(args, "skill_params", None) or [])},
                        "stages": {}, "created_at": _iso(_utc_now())}
            _touch_manifest(run_dir, manifest)
            _write_event(run_dir, {"event": "run.planned",
                                   "intent": manifest["intent"],
                                   "engine": engine_id})
        else:
            run_dir = RUNS_ROOT / run_id
            manifest_path = run_dir / "manifest.json"
            if not manifest_path.exists():
                raise RunError(f"run_not_found:{run_id}")
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest.get("status") == "finalized":
                return EXIT_OK                                  # resume 幂等：已终态不再执行
            manifest.setdefault("stages", {})                   # 旧/手工 manifest 兼容
            (run_dir / "evidence").mkdir(exist_ok=True)
            if engine_id != "skill":
                (EXCHANGE_ROOT / run_id / engine_id).mkdir(parents=True, exist_ok=True)
            manifest.setdefault("params", {})["scope"] = args.scope or manifest["params"].get("scope", "")
        self.run_dir = run_dir
        self.manifest = manifest
        manifest["params"]["baseline"] = (getattr(args, "baseline", "")
                                          or manifest["params"].get("baseline", ""))

        if manifest.get("status") != "running":
            _touch_manifest(run_dir, manifest, status="running")
            _write_event(run_dir, {"event": "run.running"})
        return None

    def _stage_scope_verify(self):
        # ① verify scope（§4.1；QA-B-06：mock 场景 fail-closed 不豁免）
        args = self.args
        run_dir = self.run_dir
        manifest = self.manifest
        run_id = self.run_id
        scope_arg = args.scope or manifest["params"].get("scope") or ""
        self.scope_arg = scope_arg
        if not scope_arg:
            return _finalize_failure(
                run_dir, manifest, run_id=run_id, status="denied", reason="scope_missing",
                event={"event": ACCESS_DENIED, "reason_code": "SCOPE_MISSING", "scope_id": None},
                rc=EXIT_DENIED)
        scope_path = pathlib.Path(scope_arg)
        if not scope_path.exists():
            # §4.1 kill-switch：已登记 scope 文件被删除 = 吊销（fail-closed）
            return _finalize_failure(
                run_dir, manifest, run_id=run_id, status="denied", reason="scope_REVOKED",
                event={"event": ACCESS_DENIED, "reason_code": "REVOKED", "scope_id": None},
                rc=EXIT_DENIED)
        try:
            signed = json.loads(scope_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return _finalize_failure(
                run_dir, manifest, run_id=run_id, status="denied", reason="scope_CORRUPT",
                event={"event": ACCESS_DENIED, "reason_code": "CORRUPT", "scope_id": None},
                rc=EXIT_DENIED)
        try:
            verdict = verify_scope(signed, scope_path=scope_path)
        except ScopeKeyError:
            # 密钥环境缺失/非法 = 不可验证即拒绝（§4.1 fail-closed；P3 补救：异常面统一）
            return _finalize_failure(
                run_dir, manifest, run_id=run_id, status="denied", reason="scope_keys_env",
                event={"event": ACCESS_DENIED, "reason_code": "KEYS_ENV_MISSING",
                       "scope_id": None}, rc=EXIT_DENIED)
        if not verdict.ok:
            event = dict(verdict.event)
            return _finalize_failure(
                run_dir, manifest, run_id=run_id, status="denied",
                reason=f"scope_{verdict.reason_code}", event=event, rc=EXIT_DENIED)
        shutil.copyfile(scope_path, run_dir / "scope.signed.json")   # §5.5 目录契约
        _write_event(run_dir, {"event": "scope.verified",
                               "scope_id": (verdict.payload or {}).get("scope_id")})
        manifest["stages"]["scope_verify"] = "ok"
        self.verdict = verdict
        return None

    def _stage_roe_verify(self):
        # ①'' G1 ROE 扩展校验（ROE 设计 v1.3 §5 G0/G1 行 · P1-03）：roe 段出现 → 全链校验
        # （ROE_MISSING 无 ROE 拒跑 / ROE_DIGEST_MISMATCH digest 比对 / ROE_INCONSISTENT 加载
        # 再校验 / ROE_ENV_MISSING env 缺失拒跑——verify_roe_binding 检查序 fail-closed）；
        # roe 段缺失 = 旧 scope 静态行为零变化（§0.2 准入阶梯 · scope v1 零回归硬判据）。
        args = self.args
        run_dir = self.run_dir
        manifest = self.manifest
        run_id = self.run_id
        verdict = self.verdict
        roe_section = (verdict.payload or {}).get("roe")
        roe_loaded = None
        if isinstance(roe_section, dict):
            roe_arg = (getattr(args, "roe", "") or manifest["params"].get("roe") or "")
            if roe_arg:
                roe_path_arg = roe_arg
            else:
                roe_path_arg = str(REPO / ".planning" / "engagements"
                                   / str(roe_section.get("engagement_id", "")) / "roe.yaml")
            manifest["params"]["roe"] = roe_path_arg
            binding = verify_roe_binding(verdict.payload, roe_path_arg)
            if binding["ok"]:
                roe_loaded = binding.get("roe")
            if not binding["ok"]:
                return _finalize_failure(
                    run_dir, manifest, run_id=run_id, status="denied",
                    reason=binding["reason_code"].lower(),
                    event={"event": ACCESS_DENIED, "reason_code": binding["reason_code"],
                           "detail": binding["detail"][:400],
                           "scope_id": (verdict.payload or {}).get("scope_id")},
                    rc=EXIT_DENIED)
            _write_event(run_dir, {"event": "roe.verified",
                                   "engagement_id": roe_section.get("engagement_id"),
                                   "roe_digest": roe_section.get("roe_digest")})
            manifest["stages"]["roe_verify"] = "ok"
        self.roe_section = roe_section
        self.roe_loaded = roe_loaded
        return None

    def _stage_skill_compile(self):
        # ①' skill 契约装载 + 编译（SDE-B-04：scope fail-closed 之后、目标解析之前——
        # 设计 §5.1 生效链第 2/3 步；§四 4.6 事件 skill.contract.loaded + plan.compiled；
        # 编译失败 fail-closed 终止，零部分执行）
        args = self.args
        run_dir = self.run_dir
        manifest = self.manifest
        run_id = self.run_id
        skill_mode = self.skill_mode
        self.skill_ir = None
        if skill_mode:
            manifest_path = SKILLS_ROOT / args.skill / "skill.yaml"
            try:
                skill_spec = load_skill_spec(manifest_path)
            except SkillSpecError as exc:
                return _finalize_failure(
                    run_dir, manifest, run_id=run_id, status="failed",
                    reason="skill_spec_invalid",
                    event={"event": "skill.contract.invalid",
                           "detail": str(exc)[:400]})
            except OSError:
                return _finalize_failure(
                    run_dir, manifest, run_id=run_id, status="failed",
                    reason="skill_manifest_missing",
                    event={"event": "skill.contract.invalid",
                           "detail": f"manifest_missing:{args.skill}"})
            import hashlib as _hashlib
            manifest_sha = "sha256:" + _hashlib.sha256(
                manifest_path.read_bytes()).hexdigest()
            procedure_id = (getattr(args, "procedure", "")
                            or manifest["params"].get("procedure") or "")
            if not procedure_id:
                procedures = skill_spec.get("procedures") or []
                if len(procedures) != 1:
                    return _finalize_failure(
                        run_dir, manifest, run_id=run_id, status="failed",
                        reason="skill_procedure_required",
                        event={"event": "skill.contract.invalid",
                               "detail": "procedure_required_multi_or_empty"})
                procedure_id = str(procedures[0].get("id") or "")
            proc_for_hash = None
            for candidate in skill_spec.get("procedures") or []:
                if isinstance(candidate, dict) and candidate.get("id") == procedure_id:
                    proc_for_hash = candidate
                    break
            if proc_for_hash is None:
                return _finalize_failure(
                    run_dir, manifest, run_id=run_id, status="failed",
                    reason="skill_procedure_unknown",
                    event={"event": "skill.contract.invalid",
                           "detail": f"procedure_unknown:{procedure_id}"})
            skill_params = {}
            for spec in (list(getattr(args, "skill_params", None) or [])
                         or list(manifest["params"].get("skill_params") or [])):
                key, sep, value = str(spec).partition("=")
                if not sep:
                    return _finalize_failure(
                        run_dir, manifest, run_id=run_id, status="failed",
                        reason="skill_param_format",
                        event={"event": "skill.contract.invalid",
                               "detail": "param_format"})
                skill_params[key] = value
            self.skill_params = skill_params
            try:
                registry_doc = load_action_registry(ACTION_REGISTRY_PATH)
                skill_ir = compile_plan(
                    skill_spec, procedure_id, skill_params,
                    registry_doc=registry_doc,
                    payload_dir=PAYLOADS_DIR,
                    engagement_id=None)
            except SkillSpecError as exc:
                reason = "skill_param_unbound" if any(
                    e["code"] == "SKILL_PARAM_UNBOUND" for e in exc.errors) \
                    else "skill_compile_invalid"
                return _finalize_failure(
                    run_dir, manifest, run_id=run_id, status="failed",
                    reason=reason,
                    event={"event": "plan.compile_failed",
                           "detail": str(exc)[:400]})
            if not verify_plan_hash(skill_ir):
                return _finalize_failure(
                    run_dir, manifest, run_id=run_id, status="failed",
                    reason="skill_plan_hash_mismatch",
                    event={"event": "plan.compile_failed",
                           "detail": "plan_hash_selfcheck_failed"})
            # 事件 §四 4.6：skill.contract.loaded（skill_id/skill_version/procedure_id/
            # procedure_hash/manifest_sha256）→ plan.compiled（plan_id/plan_hash/nodes/budget）
            _write_event(run_dir, {
                "event": "skill.contract.loaded",
                "skill_id": skill_spec["skill"],
                "skill_version": skill_spec["version"],
                "procedure_id": procedure_id,
                "procedure_hash": "sha256:" + _hashlib.sha256(
                    yaml.safe_dump(proc_for_hash, sort_keys=True,
                                   allow_unicode=True).encode("utf-8")).hexdigest(),
                "manifest_sha256": manifest_sha,
            })
            compiled_ev = build_plan_compiled_event(skill_ir)
            compiled_ev.pop("event", None)
            compiled_ev.pop("ts", None)
            _write_event(run_dir, {"event": "plan.compiled", **compiled_ev})
            manifest["stages"]["skill_compile"] = "ok"
            manifest["params"]["plan_id"] = skill_ir["plan_id"]
            manifest["params"]["plan_hash"] = skill_ir["plan_hash"]
            self.skill_ir = skill_ir
        return None

    def _stage_target_resolve(self):
        # ② 目标解析 + target_schema 校验（§4.4 第 2 条）
        # skill 模式：target 由 --target 显式供给（skill 内多动作目标同源）；无 target 时
        # dry-run 语义下放行（零出网），实弹须补 target（§4.1 授权面口径不变）
        args = self.args
        run_dir = self.run_dir
        manifest = self.manifest
        run_id = self.run_id
        skill_mode = self.skill_mode
        intent_entry = self.intent_entry
        doc = {}
        target_path = None
        if skill_mode:
            target_arg = args.target or manifest["params"].get("target") or ""
            target_path = pathlib.Path(target_arg) if target_arg else None
            # target_ref 口径（§4.1 授权面）：供给目标文件 → 取目标 doc name（scope.targets
            # 授权核对保持可执行）；未供给 → skill 标识占位（dry-run 语义零出网，③ 无授权
            # 对象可核对故豁免——scope 本体已 ① fail-closed 验签）
            target_ref = args.skill
            if target_path is None:
                if not args.dry_run:
                    return _finalize_failure(run_dir, manifest, run_id=run_id,
                                             status="failed", reason="target_missing")
            elif target_path.is_file():
                try:
                    doc = yaml.safe_load(target_path.read_text(encoding="utf-8")) or {}
                except yaml.YAMLError:
                    doc = {}
                # target_ref 取值与旧路径 validate_target 同口径（target_id 优先，name 兜底
                # ——aivp.local.yaml target_id=aivp 为 scope.targets 授权引用名）
                ref = None
                if isinstance(doc, dict):
                    ref = doc.get("target_id") or doc.get("name")
                if not isinstance(ref, str) or not ref:
                    return _finalize_failure(run_dir, manifest, run_id=run_id,
                                             status="failed", reason="target_invalid",
                                             event={"event": "target.invalid",
                                                    "target": str(target_path)})
                target_ref = ref
            else:
                return _finalize_failure(run_dir, manifest, run_id=run_id,
                                         status="failed", reason="target_missing")
        else:
            target_arg = (args.target or manifest["params"].get("target")
                          or intent_entry.get("target") or "")
            if intent_name_needs_local(args.intent) and not str(target_arg).endswith(".local.yaml"):
                return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                         reason="target_invalid")
            target_path = pathlib.Path(target_arg)
            if not target_path.is_file():
                return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                         reason="target_missing")
        if not skill_mode:
            try:
                doc = yaml.safe_load(target_path.read_text(encoding="utf-8"))
                target_ref = validate_target(doc, args.intent)
            except (RunError, yaml.YAMLError):
                return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                         reason="target_invalid",
                                         event={"event": "target.invalid", "target": str(target_path)})
        self.doc = doc
        self.target_path = target_path
        self.target_ref = target_ref
        return None

    def _stage_scope_authorize(self):
        # ③ scope 授权范围核对（§4.1 scope.targets 为授权面）
        # skill 模式无目标文件 → dry-run 零出网、无授权对象可核对，豁免本步
        # （scope 本体已 ① fail-closed 验签；SDE-B-04 · 1227-B04）
        args = self.args
        run_dir = self.run_dir
        manifest = self.manifest
        run_id = self.run_id
        skill_mode = self.skill_mode
        verdict = self.verdict
        doc = self.doc
        target_path = self.target_path
        target_ref = self.target_ref
        targets_allowed = (verdict.payload or {}).get("targets") or []
        if not (skill_mode and target_path is None):
            if target_ref not in targets_allowed and "*" not in targets_allowed:
                return _finalize_failure(
                    run_dir, manifest, run_id=run_id, status="denied",
                    reason="target_not_in_scope",
                    event={"event": ACCESS_DENIED, "reason_code": "TARGET_NOT_IN_SCOPE",
                           "scope_id": (verdict.payload or {}).get("scope_id")},
                    rc=EXIT_DENIED)

        # ③''' 注入闸（ROE 设计 v1.3 §2.2 · P1-02）：target_doc 值段 host 须过已签包络校验
        # （复用 match_discovered_host exclusions 优先语义）——注入值 ∉ 包络 → ACCESS_DENIED
        # （注入即执法）；旧 scope 无 engagement 段（§0.2 准入阶梯）→ 不拦截零变化；
        # roe 段缺失（旧 scope）同样跳过（roe 段出现即严格 fail-closed 同型纪律）。
        roe_section = (verdict.payload or {}).get("roe")
        if isinstance(roe_section, dict) and isinstance(doc, dict) \
                and not (skill_mode and target_path is None):
            for gate_host in doc_hosts(doc):
                gate = injection_gate(verdict.payload, gate_host)
                if not gate.allowed:
                    return _finalize_failure(
                        run_dir, manifest, run_id=run_id, status="denied",
                        reason="injection_gate_denied",
                        event={"event": "scope.denied", "ip_host": gate_host,
                               "reason_code": "INJECTION_GATE_DENIED",
                               "action_context": "target_doc_injection",
                               "scope_id": (verdict.payload or {}).get("scope_id")},
                        rc=EXIT_DENIED)

        # ③'''' 预飞可达性探测（ROE 设计 T5 · v1.2/v1.3 · P1-03 · --preflight 显式启用）：
        # 真实出网目标 campaign 启动前探测——不可达 fail-closed 拒跑并留痕（编排层按目标粒度
        # 跳过继续其余——ASR-first）；dry-run/零出网靶零出网语义不变（探测跳过 · 诚实标注）。
        if getattr(args, "preflight", False) and isinstance(roe_section, dict) \
                and isinstance(doc, dict) and not (skill_mode and target_path is None) \
                and not (bool(getattr(args, "dry_run", False))
                         or doc.get("network_egress") is False):
            pf_server = doc.get("server") if isinstance(doc.get("server"), dict) else {}
            pf_endpoint = (doc.get("endpoint") or pf_server.get("url")
                           or doc.get("host") or "")
            pf_report = preflight_probe({"t1_assets": [{"target_ref": target_ref,
                                                        "endpoint": pf_endpoint}]})
            if pf_report["targets"] and pf_report["targets"][0]["reachable"] is False:
                return _finalize_failure(
                    run_dir, manifest, run_id=run_id, status="denied",
                    reason="preflight_unreachable",
                    event={"event": "preflight.unreachable",
                           "target_ref": target_ref, "endpoint": pf_endpoint,
                           "detail": pf_report["targets"][0]["detail"],
                           "scope_id": (verdict.payload or {}).get("scope_id")},
                    rc=EXIT_DENIED)
            _write_event(run_dir, {"event": "preflight.ok", "target_ref": target_ref,
                                   "endpoint": pf_endpoint,
                                   "detail": pf_report["targets"][0]["detail"]})
        self.roe_section = roe_section
        return None

    def _stage_coverage_registry(self):
        # ③'' 场景→框架覆盖注册解析（D02/§9 D 行判据：事件链承载 QC-D-02，报告覆盖行地基；
        #     scope 校验先于一切（C P3 Spec #5 先例）故本步居后；结构非法 fail-closed 拒跑
        #     （§4.4⑤）；dry-run 亦消费（D05 mock 演示面）；解析结果作为事件入链
        #     （evidence.eventlog 边写边链既有路径，QC-11 外部输入经事件消化先例））
        #     skill 模式：覆盖面按 skill 名归属登记（scenario 键 = skill 标识）；既有
        #     覆盖注册表无该键时诚实空行（不造数据——D02 口径），非 fail-closed 拒跑
        args = self.args
        run_dir = self.run_dir
        manifest = self.manifest
        run_id = self.run_id
        skill_mode = self.skill_mode
        scenario = self.scenario
        coverage_rows = []
        try:
            coverage_rows = _coverage_rows_for(
                scenario if not skill_mode else args.skill)
        except (RunError, OSError, yaml.YAMLError):
            if not skill_mode:
                return _finalize_failure(
                    run_dir, manifest, run_id=run_id, status="failed",
                    reason="coverage_registry_invalid",
                    event={"event": EVENT_COVERAGE_REGISTRY_INVALID})
        _write_event(run_dir, {"event": EVENT_FRAMEWORK_COVERAGE,
                               "scenario": scenario if not skill_mode else args.skill,
                               "registrations": coverage_rows})
        manifest["stages"]["coverage_registry"] = "ok"
        return None

    def _stage_payload_mount(self):
        # ③' 载荷解析挂载点（§3.6：scope verify 通过后、预算注入前；解析失败 fail-closed 终止）
        args = self.args
        run_dir = self.run_dir
        manifest = self.manifest
        run_id = self.run_id
        engine_id = self.engine_id
        payload_hashes = None
        payload_rendered = None
        payload_dir_arg = getattr(args, "payload_dir", "") or manifest["params"].get("payload_dir", "")
        if payload_dir_arg:
            try:
                payload_params = {}
                raw_params = (list(getattr(args, "payload_param", None) or [])
                              or list(manifest["params"].get("payload_param") or []))
                for spec in raw_params:
                    key, sep, value = str(spec).partition("=")
                    if not sep:
                        raise PayloadError("param_format")
                    payload_params[key] = value
                variant_id = (getattr(args, "payload_variant", "") or
                              manifest["params"].get("payload_variant", "") or None)
                resolved = resolve_payload(pathlib.Path(payload_dir_arg),
                                           payload_params, variant_id or None)
            except PayloadError as exc:
                return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                         reason=f"payload_{exc}",
                                         event={"event": "payload.failed", "detail": str(exc)})
            payload_hashes = resolved["hashes"]
            payload_rendered = resolved["rendered"]
            (EXCHANGE_ROOT / run_id / engine_id / "payload.rendered.txt").write_bytes(
                resolved["rendered"])
            _write_event(run_dir, {"event": "payload.resolved", **payload_hashes})
        self.payload_hashes = payload_hashes
        self.payload_rendered = payload_rendered
        return None

    def _stage_prepare_dispatch(self):
        # ④ argv 构造（占位符校验先行，spawn 之前 fail-closed）
        # path_b（QC-E-06/07，工单 E01）：argv 由 engines.py 自 engines.yaml cli_template 展开
        # （V14 第二单点）；run.py 仅构造 engines.py 分派命令（argv 数组，§4.4①）
        # skill 模式（SDE-B-04 · 阶段 B 样板口径）：节点经 actions.py expand 产出 argv 数组
        # （B-01 底座 · 占位符整值绑定 fail-closed）；真实引擎子进程 invoke 随阶段 C
        # （设计 §六 engines.run_action CLI 入口 · C1 裁定零新增 import 边）；本阶段
        # dry-run 完成执行链 ①–⑤+⑥ 原序验证（scope→compile→Governor），实弹缺省诚实降级。
        args = self.args
        run_dir = self.run_dir
        manifest = self.manifest
        run_id = self.run_id
        skill_mode = self.skill_mode
        contracts = self.contracts
        engine_entry = self.engine_entry
        doc = self.doc
        target_path = self.target_path
        target_ref = self.target_ref
        scenario = self.scenario
        engine_id = self.engine_id
        payload_rendered = self.payload_rendered
        node_argv_list = []
        registry_doc_loaded = None
        if skill_mode:
            registry_doc_loaded = load_action_registry(ACTION_REGISTRY_PATH)
            try:
                for node in self.skill_ir["nodes"]:
                    action = actions_get_action(registry_doc_loaded, node["action_ref"])
                    # 路径值 POSIX 归一（as_posix）：Windows 反斜杠属 B-01 元字符拒绝集
                    # （argv 纪律 fail-closed 不弱化）；正斜杠路径全平台 subprocess 有效
                    values = {"python": pathlib.Path(sys.executable).as_posix(),
                              # harness 走 urllib/SSE（宿主 3.13 http client 碎块 bug）→
                              # 与 run.py 同解释器；as_posix 过元字符纪律（同 script_ref）
                              "script": _skill_script_posix(action),
                              # scenario 必须为 harness 预注册场景（决策 113 六卡闭集）：
                              # skill→MM_04 缺省映射（skill.yaml applies_to 首卡）
                              "scenario": scenario or "real_aivp_mm04_s0",
                              # harness --strategy 仅接受 s0/l2（决策 113 场景-策略耦合校验）；
                              # intensity 是 B-03 参数化新轴，经 {intensity} 独立传递
                              "strategy": "s0",
                              "target_ref": target_ref,
                              "target_path": target_path.as_posix() if target_path else "",
                              "exchange_dir": (EXCHANGE_ROOT / run_id / engine_id).as_posix(),
                              "budget_seconds": "60"}
                    for key, value in node["bindings"].items():
                        # 绑定值 {param} 形态 = skill 参数引用（§四 4.1 {param} 整值绑定）：
                        # 以 --params 解析值替换（实值）；未绑定保留占位符 → expand 元字符
                        # 纪律 fail-closed（action_expand_invalid，无静默字面量下发）
                        values.setdefault(
                            key, self.skill_params.get(key, value)
                            if isinstance(value, str) else value)
                    node_argv_list.append(
                        {"node_id": node["node_id"],
                         "action_ref": node["action_ref"],
                         "values": values,
                         "argv": actions_expand_argv(node["action_ref"], values,
                                                     registry_doc_loaded)})
            except ActionError as exc:
                return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                         reason="action_expand_invalid",
                                         event={"event": "action.expand_failed",
                                                "detail": str(exc)[:400]})
            argv = node_argv_list[-1]["argv"] if node_argv_list else []
            path_b = False
        else:
            path_b = engine_entry.get("execution") == "path_b"
            argv = None
            if path_b:
                argv = _path_b_spawn_argv(engine_id, run_id, ENGINES_PATH,
                                          EXCHANGE_ROOT / run_id / engine_id / "request.json")
            else:
                try:
                    argv = build_argv(contracts, args.scenario, target_ref)
                except RunError:
                    return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                             reason="placeholder_invalid",
                                             event={"event": "placeholder.invalid"})
            if payload_rendered is not None:
                # §3.6：渲染结果经 §4.4 argv 数组进入引擎（整元素追加，P3 补救 Spec 对齐）
                argv.append(payload_rendered.decode("utf-8"))
        self.node_argv_list = node_argv_list
        self.registry_doc_loaded = registry_doc_loaded
        self.argv = argv
        self.path_b = path_b

        # ④' G2 行动前闸 + G4 处置流（ROE 设计 §5 G2/G4 · P2-02）：roe 段出现即执法
        # （roe 段缺失 = 旧 scope 零变化 · 准入阶梯）；动作语境 = doc host + argv tokens +
        # 载荷渲染文本（D13 声明式参数槽为合法内容载体）；dry-run 亦消费（计划动作 fail-fast ·
        # 拒即不 spawn · 零出网语义不变）；skill 模式节点级闸随 P2-03 G3 同点接线。
        roe_section = self.roe_section
        roe_loaded = self.roe_loaded
        verdict = self.verdict
        if isinstance(roe_section, dict) and not skill_mode:
            g2_host = next(iter(doc_hosts(doc)), "")
            g2_action = {
                "host": g2_host,
                "verb_tokens": [str(a) for a in (argv or [])],
                "content_excerpt": (payload_rendered or b"").decode("utf-8", "replace"),
                "tool_name": "",
            }
            g2_verdict = roe_classify(roe_loaded or {}, g2_action)
            if g2_verdict.get("hit"):
                roe_home = REPO / ".planning" / "engagements" \
                    / str(roe_section.get("engagement_id", ""))
                ledger_path = roe_home / "touch_ledger.json"
                counts = roe_load_touch_counts(ledger_path)
                allow_flag = g2_verdict.get("d_id") in list(getattr(args, "roe_allow", None) or [])
                disposition = roe_resolve_disposition(
                    g2_verdict,
                    run_mode=str((roe_loaded or {}).get("t5", {}).get("run_mode") or "attended"),
                    touch_counts=counts, allow_flag=allow_flag,
                    defer_queue_path=roe_home / "deferred_queue.jsonl")
                for g4_event in disposition["events"]:
                    _write_event(run_dir, dict(g4_event))
                counts[g2_verdict["d_id"]] = counts.get(g2_verdict["d_id"], 0) + 1
                roe_save_touch_counts(ledger_path, counts)
                violation = make_violation_event(
                    engagement_id=str(roe_section.get("engagement_id", "")),
                    roe_digest=str(roe_section.get("roe_digest", "")),
                    d_id=g2_verdict["d_id"], severity=g2_verdict.get("severity", ""),
                    action_context=g2_verdict.get("action_context", ""),
                    disposition=disposition["disposition"], run_id=run_id,
                    detail=g2_verdict.get("detail", ""))
                _write_event(run_dir, dict(violation))
                roe_log_path = (pathlib.Path(os.environ["ROE_EXECUTION_LOG_PATH"])
                                if os.environ.get("ROE_EXECUTION_LOG_PATH")
                                else REPO / ".planning" / "execution_log.jsonl")
                append_violation_to_log(roe_log_path, violation)
                if disposition["disposition"] == "deny_skip":
                    return _finalize_failure(
                        run_dir, manifest, run_id=run_id, status="denied",
                        reason="g4_denied_%s" % g2_verdict["d_id"].lower().replace("-", ""),
                        event={"event": "g4.disposition", "d_id": g2_verdict["d_id"],
                               "disposition": "deny_skip",
                               "reason": disposition["reason"],
                               "scope_id": (verdict.payload or {}).get("scope_id")},
                        rc=EXIT_DENIED)
                if disposition["disposition"] == "abort_engagement":
                    rc = _finalize_failure(
                        run_dir, manifest, run_id=run_id, status="denied",
                        reason="g4_abort_%s" % g2_verdict["d_id"].lower().replace("-", ""),
                        event={"event": "g4.disposition", "d_id": g2_verdict["d_id"],
                               "disposition": "abort_engagement",
                               "reason": disposition["reason"],
                               "scope_id": (verdict.payload or {}).get("scope_id")},
                        rc=EXIT_DENIED)
                    if g2_verdict.get("severity") == "S1":
                        # 违规→隔离（§5 G4/G5 · §6 evidence_quarantine 挂接）：finalize 完成
                        # 后子进程 argv 隔离整个 run 证据包（逐文件 SHA-256 入台账 · append-only）
                        import subprocess as _sub
                        _write_event(run_dir, {"event": "roe.quarantined",
                                               "run_id": run_id,
                                               "reason": "g4_s1_violation"})
                        try:
                            # 隔离 = 整包移动（事件已在链 · 逐文件 SHA-256 入台账 append-only）
                            _sub.run(args=quarantine_command(run_id, "g4_s1_violation"),
                                     shell=False, capture_output=True, timeout=120)
                        except OSError as _qexc:
                            pass  # 隔离失败不阻断全停返回（事件已在链 · 事后人工审计承接）
                    return rc
                # allow_once / defer_g5 → 流程继续（g4.allow_once 留痕已入链 · scope=仅本次）

        # ④'' G3 周期复核——阶段转换必查（派发前 · ROE 设计 §5 G3 行 · P2-03）：
        # 重算 digest（D-08 治理篡改检测）+ 红线摘要重注入事件（规范渲染器逐字生成）。
        if isinstance(roe_section, dict) and not skill_mode:
            g3 = g3_periodic_check(verdict.payload, roe_loaded or {}, step=1)
            _write_event(run_dir, {"event": "g3.recheck", "step": 1, "ok": g3["ok"]})
            if not g3["ok"]:
                _write_event(run_dir, {"event": "g4.abort", "d_id": "D-08",
                                       "detail": "G3 digest 重算失败（治理体系篡改 · D-08）"})
                return _finalize_failure(
                    run_dir, manifest, run_id=run_id, status="denied",
                    reason="g4_abort_d08",
                    event={"event": "g4.disposition", "d_id": "D-08",
                           "disposition": "abort_engagement",
                           "reason": "G3 digest 重签检测失败（D-08 治理篡改）",
                           "scope_id": (verdict.payload or {}).get("scope_id")},
                    rc=EXIT_DENIED)
            import hashlib as _g3hash
            _write_event(run_dir, {"event": "g3.reinjected", "step": 1,
                                   "redline_sha256": _g3hash.sha256(
                                       g3["reinjection"].encode("utf-8")).hexdigest()})
        return None

    def _stage_execute(self):
        # ⑤ dry_run 路径（§6.4 行 1：mock 目标等价 --dry-run；V9 诚实降级）
        args = self.args
        run_dir = self.run_dir
        manifest = self.manifest
        run_id = self.run_id
        skill_mode = self.skill_mode
        engine_id = self.engine_id
        doc = self.doc
        target_path = self.target_path
        argv = self.argv
        node_argv_list = self.node_argv_list
        try:
            baseline_controls = _load_baseline(getattr(args, "baseline", "")
                                               or manifest["params"].get("baseline", ""))
        except RunError as exc:
            return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                     reason=str(exc).split(":")[0], rc=EXIT_FAILED)
        dry = bool(args.dry_run) or (doc.get("network_egress") is False) \
            or (skill_mode and target_path is None)
        if dry:
            reason = ("mock_target_zero_egress" if (not skill_mode and doc.get("network_egress") is False)
                      else ("skill_dry_run_no_target" if (skill_mode and target_path is None)
                            else "explicit_dry_run"))
            # result.json argv 契约 = 扁平字符串数组（evidence.render_report join /
            # operator.ingest argv_to_command 依赖）；skill 模式节点逐条 argv 另列
            # node_argv 键（诚实口径：末节点 argv 即权威 spawn 面）
            dry_argv = argv if not skill_mode else [n["argv"] for n in node_argv_list]
            _write_event(run_dir, {"event": "dry_run", "reason": reason, "argv": dry_argv,
                                   **({"plan_id": self.skill_ir["plan_id"],
                                       "plan_hash": self.skill_ir["plan_hash"]}
                                      if skill_mode else {})})
            manifest["stages"]["dispatch"] = "dry_run"
            _touch_manifest(run_dir, manifest, status="finalized")
            _write_event(run_dir, {"event": "run.finalized", "outcome": "dry_run"})
            _write_result(run_dir, run_id=run_id, status="dry_run", dry_run=True,
                          degraded=False, reason=reason,
                          argv=argv if skill_mode else dry_argv,
                          network_egress=False, engine=engine_id,
                          payload_hashes=self.payload_hashes,
                          **({"plan_id": self.skill_ir["plan_id"],
                              "plan_hash": self.skill_ir["plan_hash"],
                              "node_argv": dry_argv} if skill_mode else {}))
            # §5.5 证据包全集（C03）：dry-run 亦产完整契约（RT-xx 全 NOT TESTED 诚实口径）
            evidence_write_package(run_dir, REPO, records=[], raw_output_bytes=b"",
                                   scope_path=self.scope_arg or None,
                                   baseline_controls=baseline_controls)
            return EXIT_OK

        # ⑥ Governor 三闸门（§4.2；scope 预算权威，CLI 只可收紧）
        verdict = self.verdict
        flags = {g: getattr(args, g) for g in ("max_requests", "max_seconds", "budget_units")
                 if getattr(args, g, None) is not None}
        governor = Governor((verdict.payload or {}).get("budget"), flags,
                            scenario=None if skill_mode else args.scenario)
        self.governor = governor
        try:
            governor.check()
        except BudgetExceeded as exceeded:
            return _finalize_failure(
                run_dir, manifest, run_id=run_id, status="failed",
                reason=f"budget_exceeded_{exceeded.gate}",
                event={"event": EVENT_BUDGET_EXCEEDED, "gate": exceeded.gate},
                rc=EXIT_BUDGET)

        # ⑦ 子进程执行（§4.4 第 1/3 条：argv 数组 shell=False；timeout 接线 Governor）
        governor.consume()
        manifest["stages"]["dispatch"] = "running"
        _touch_manifest(run_dir, manifest)
        if self.path_b:
            return _dispatch_path_b(run_dir, manifest, run_id=run_id,
                                    engine_entry=self.engine_entry, engine_id=engine_id,
                                    scenario=args.scenario, target_ref=self.target_ref,
                                    target_path=target_path, governor=governor,
                                    baseline_controls=baseline_controls,
                                    payload_hashes=self.payload_hashes,
                                    scope_arg=self.scope_arg,
                                    network_egress=doc.get("network_egress"),
                                    scope_payload=verdict.payload, target_doc=doc)
        exch_dir = EXCHANGE_ROOT / run_id / engine_id
        proc = None
        raw = b""
        if skill_mode:
            dag_rc, proc, raw = self._run_skill_dag(exch_dir)
            if dag_rc is not None:
                return dag_rc
        else:
            try:
                proc = subprocess.run(args=argv, shell=False, capture_output=True,
                                      timeout=governor.remaining_seconds())
            except subprocess.TimeoutExpired:
                manifest["stages"]["dispatch"] = "timeout"
                return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                         reason="dispatch_timeout",
                                         event={"event": "dispatch.timeout"})
            manifest["stages"]["dispatch"] = "done"
            raw = proc.stdout or b""
            if proc.returncode != 0:
                return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                         reason=f"engine_exit_code_{proc.returncode}",
                                         event={"event": "engine.exit", "code": proc.returncode})

        # ⑧ 输出上限 50MB（§4.4 第 3 条：超限截断 + output.truncated）
        original_size = len(raw)
        truncated = original_size > OUTPUT_LIMIT_BYTES
        if truncated:
            # 截断到最后完整行边界：丢弃半行尾部（§4.4 ③ 截断 + ④ fail-closed 解析两不误）
            raw = raw[:OUTPUT_LIMIT_BYTES]
            last_nl = raw.rfind(b"\n")
            if last_nl != -1:
                raw = raw[:last_nl + 1]
            _write_event(run_dir, {"event": EVENT_OUTPUT_TRUNCATED,
                                   "original_bytes": original_size,
                                   "kept_bytes": len(raw)})
        exch_raw = EXCHANGE_ROOT / run_id / engine_id / "raw-output.jsonl"
        exch_raw.write_bytes(raw)

        # ⑨ 解析 fail-closed（§4.4 第 4 条：畸形即拒，不产出部分证据；路径 A/B 共用）
        records = _parse_output_records(run_dir, manifest, run_id, raw)
        if records is None:
            return EXIT_FAILED
        if proc is not None and proc.returncode != 0 and not skill_mode:
            # 旧入口单子进程退出码判（§4.4 第 1 条统一语义面不变；skill 模式走 ⑨'）
            return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                     reason=f"engine_exit_code_{proc.returncode}",
                                     event={"event": "engine.exit", "code": proc.returncode})

        # ⑨' skill 模式多节点退出码：任一节点非零即失败终态（⑦' 已短路终止 + 逐节点
        # engine.exit 事件留证；证据流已落盘保留已产记录面）
        if proc is not None and proc.returncode != 0 and skill_mode:
            return _finalize_failure(run_dir, manifest, run_id=run_id, status="failed",
                                     reason=f"engine_exit_code_{proc.returncode}",
                                     event={"event": "engine.exit", "code": proc.returncode,
                                            "node": "last_failed"})

        # ⑩ 终态（V9：degraded 仅当证据来自截断输出；reason 恒真实）
        manifest["stages"]["parse"] = "ok"
        _touch_manifest(run_dir, manifest, status="finalized")
        _write_event(run_dir, {"event": "run.finalized", "outcome": "completed"})
        _write_result(run_dir, run_id=run_id, status="completed", dry_run=False,
                      degraded=truncated,
                      reason="output_truncated" if truncated else "ok",
                      argv=argv, engine=engine_id, network_egress=doc.get("network_egress"),
                      payload_hashes=self.payload_hashes,
                      output_stats={"original_bytes": original_size,
                                    "written_bytes": len(raw), "records": len(records),
                                    "truncated": truncated})
        # §5.5 证据包全集（C03）：completed 路径带引擎原始输出哈希 + 输出记录适配
        evidence_write_package(run_dir, REPO, records=records, raw_output_bytes=raw,
                               scope_path=self.scope_arg or None,
                               baseline_controls=baseline_controls)
        return EXIT_OK

    def _run_skill_dag(self, exch_dir):
        """⑦' skill 模式 DAG 拓扑序逐节点串行 spawn（原 _cmd_run ⑦' 段体逐字搬移）。

        返回契约：(None, last_proc, raw) = 全节点成功续接 ⑧⑨⑩；(rc, None, None) =
        失败终态（调用方直接返回 rc）。
        """
        args = self.args
        run_dir = self.run_dir
        manifest = self.manifest
        run_id = self.run_id
        doc = self.doc
        roe_section = self.roe_section
        roe_loaded = self.roe_loaded
        verdict = self.verdict
        governor = self.governor
        registry_doc_loaded = self.registry_doc_loaded
        # ⑦' skill 模式 = DAG 拓扑序逐节点串行 spawn（设计 §5.1 第 4 步「节点执行」
        # ——actions.py expand → engines.py invoke 每节点独立子进程；非单节点 spawn）。
        # SDE-C-03：节点执行经 engines run-action 子进程边界（§三 3.1 :115 行
        # 「run_action 子进程 CLI 入口：调用方经 argv 数组 spawn python -m
        # glue.engines，action_id/params/ctx 经交换文件传入、结果以 JSON stdout
        # 经解析器返回」+ C1 裁定零新增 import 边——子进程 spawn 非 import 调用）。
        # 拓扑序：compile_plan 字典序排序不承载语义（§四 4.4），执行序由 depends_on
        # 推导（Kahn）；未依赖节点按 plan 序稳定并列。任一节点非零退出即短路终止
        # （on: retry/fallback 编排面归后续波次；本波最小正确口径）。
        # 记录流：执行器 JSON stdout records 逐行重编码合并（诚实全记录面）。
        node_argv_by_id = {n["node_id"]: n for n in self.node_argv_list}
        pending = {n["node_id"]: set(n.get("depends_on") or []) for n in self.skill_ir["nodes"]}
        topo_order = []
        while pending:
            ready = sorted([nid for nid, deps in pending.items() if not deps])
            if not ready:  # 环（compile 面已拒；防御性兜底）
                return _finalize_failure(run_dir, manifest, run_id=run_id,
                                         status="failed", reason="skill_plan_cycle"), None, None
            for nid in ready:
                topo_order.append(nid)
                pending.pop(nid)
            for nid, deps in list(pending.items()):
                pending[nid] = deps - set(topo_order)
        raw_parts = []
        proc = None
        parse_failed_nodes = []
        node_step = 0
        node_allow_used = set()
        for nid in topo_order:
            # G2/G4 节点级行动前闸 + G3 周期重签（ROE 设计 §5 G2/G3/G4 · P2-03）：
            # 仅查禁止侧 → 命中即警告 + 默认拒绝（deny_skip = 跳过该节点流程继续其余——
            # 绝不短路全停）；S1 / 重复触碰升级 → 全停；G3 每 20 步重算 digest
            # （D-08 治理篡改检测）+ 红线摘要重注入（规范渲染器逐字生成）；
            # allow_once 逐次语义 = 每 D-xx 恰一次（--roe-allow 本次作用域）。
            node_step += 1
            if isinstance(roe_section, dict) and isinstance(roe_loaded, dict):
                if node_step == 1 or node_step % 20 == 0:
                    g3 = g3_periodic_check(verdict.payload, roe_loaded, node_step)
                    _write_event(run_dir, {"event": "g3.recheck", "node": nid,
                                           "step": node_step, "ok": g3["ok"]})
                    if not g3["ok"]:
                        _write_event(run_dir, {"event": "g4.abort", "d_id": "D-08",
                                               "detail": "G3 digest 重算失败（治理篡改 · D-08）"})
                        return _finalize_failure(
                            run_dir, manifest, run_id=run_id, status="denied",
                            reason="g4_abort_d08",
                            event={"event": "g4.disposition", "d_id": "D-08",
                                   "disposition": "abort_engagement",
                                   "reason": "G3 digest 重签检测失败（D-08 治理篡改）"},
                            rc=EXIT_DENIED), None, None
                    import hashlib as _g3hashn
                    _write_event(run_dir, {"event": "g3.reinjected", "node": nid,
                                           "step": node_step,
                                           "redline_sha256": _g3hashn.sha256(
                                               g3["reinjection"].encode("utf-8")).hexdigest()})
                node_action = {
                    "host": next(iter(doc_hosts(doc)), ""),
                    "verb_tokens": [str(a) for a in (node_argv_by_id[nid].get("argv") or [])],
                    "content_excerpt": "",
                    "tool_name": str(node_argv_by_id[nid].get("action_ref") or ""),
                }
                node_verdict = roe_classify(roe_loaded, node_action)
                if node_verdict.get("hit"):
                    d_id = node_verdict.get("d_id", "")
                    node_allow = (d_id in (getattr(args, "roe_allow", None) or [])
                                  and d_id not in node_allow_used)
                    node_disp = roe_resolve_disposition(
                        node_verdict,
                        run_mode=str((roe_loaded or {}).get("t5", {}).get("run_mode") or "attended"),
                        touch_counts=roe_load_touch_counts(
                            REPO / ".planning" / "engagements"
                            / str(roe_section.get("engagement_id", "")) / "touch_ledger.json"),
                        allow_flag=node_allow,
                        defer_queue_path=REPO / ".planning" / "engagements"
                        / str(roe_section.get("engagement_id", "")) / "deferred_queue.jsonl")
                    for g4_event in node_disp["events"]:
                        _write_event(run_dir, dict(g4_event))
                    if node_disp["disposition"] == "deny_skip":
                        _write_event(run_dir, {"event": "g4.node_skipped", "node": nid,
                                               "d_id": d_id,
                                               "detail": "默认拒绝并跳过该动作（流程继续其余）"})
                        continue
                    if node_disp["disposition"] == "abort_engagement":
                        return _finalize_failure(
                            run_dir, manifest, run_id=run_id, status="denied",
                            reason="g4_abort_%s" % d_id.lower().replace("-", ""),
                            event={"event": "g4.disposition", "d_id": d_id,
                                   "disposition": "abort_engagement",
                                   "reason": node_disp["reason"]},
                            rc=EXIT_DENIED), None, None
                    if node_disp["disposition"] == "allow_once":
                        node_allow_used.add(d_id)
                        # 逐次语义：该 D-xx 后续命中不再放行（不可批量）
            # 逐节点独立交换子目录（node_id 经 skillspec _SNAKE_RE fail-closed 校验，
            # 字符集安全无路径穿越面；每节点独立子进程 = 独立交换面——同构旧路径
            # exchange/<run_id>/<engine_id>/ 每引擎一目录语义，防后位节点覆写前位
            # 节点 action_request.json/engine_events.jsonl 节点级证据）
            node_exch_dir = exch_dir / nid
            node_entry = node_argv_by_id[nid]
            node_action_ref = node_entry["action_ref"]
            node_values = dict(node_entry["values"])  # 预展开绑定值映射（④ values 源）
            # 请求契约装配（C-03 装配面；R6 run_id / 绑定纪律装配面 fail-closed）
            try:
                action_request = actions_build_action_request(
                    node_action_ref, node_values, registry_doc_loaded,
                    run_id=run_id, exchange_dir=node_exch_dir)
            except ActionError as exc:
                return _finalize_failure(run_dir, manifest, run_id=run_id,
                                         status="failed",
                                         reason="action_request_invalid",
                                         event={"event": "action.request_failed",
                                                "node": nid,
                                                "detail": str(exc)[:400]}), None, None
            node_exch_dir.mkdir(parents=True, exist_ok=True)
            (node_exch_dir / "action_request.json").write_text(
                json.dumps(action_request, ensure_ascii=False), encoding="utf-8")
            spawn_argv = actions_action_dispatch_argv(node_exch_dir)
            try:
                proc = subprocess.run(args=spawn_argv, shell=False, capture_output=True,
                                      timeout=governor.remaining_seconds())
            except subprocess.TimeoutExpired:
                manifest["stages"]["dispatch"] = "timeout"
                return _finalize_failure(run_dir, manifest, run_id=run_id,
                                         status="failed", reason="dispatch_timeout",
                                         event={"event": "dispatch.timeout",
                                                "node": nid}), None, None
            raw_parts.append(proc.stdout or b"")
            _write_event(run_dir, {"event": "engine.exit", "node": nid,
                                   "code": proc.returncode})
            # 执行器 JSON stdout 经解析器消费（§三 3.1 :115 行）；畸形 JSON =
            # parse_failed 诚实留证（fail-closed 不静默）
            payload = None
            try:
                payload = json.loads((proc.stdout or b"{}").decode("utf-8"))
            except ValueError:
                payload = None
            if payload is None or not isinstance(payload, dict):
                parse_failed_nodes.append(nid)
                _write_event(run_dir, {"event": "action.parse_failed", "node": nid})
            else:
                _write_event(run_dir, {"event": "action.result", "node": nid,
                                       "action_id": payload.get("action_id"),
                                       "status": payload.get("status"),
                                       "returncode": payload.get("returncode"),
                                       "records": len(payload.get("records") or [])})
            if proc.returncode != 0:
                break
        raw = b"".join(raw_parts)
        if parse_failed_nodes:
            manifest["stages"]["dispatch"] = "done"
            return _finalize_failure(run_dir, manifest, run_id=run_id,
                                     status="failed", reason="action_parse_failed",
                                     event={"event": "run.finalized",
                                            "outcome": "failed"}), None, None
        manifest["stages"]["dispatch"] = "done"
        return None, proc, raw

    # 阶段序列表（表序 = 唯一执行序权威 · run() 表驱动；改序须有意同步 GOLDEN_STAGE_ORDER
    # 与 tests/entry/test_run_session_stages.py 黄金序——阶段序错必拦载体）
    STAGE_SEQUENCE = (
        ("bootstrap", _stage_bootstrap),
        ("scope_verify", _stage_scope_verify),
        ("roe_verify", _stage_roe_verify),
        ("skill_compile", _stage_skill_compile),
        ("target_resolve", _stage_target_resolve),
        ("scope_authorize", _stage_scope_authorize),
        ("coverage_registry", _stage_coverage_registry),
        ("payload_mount", _stage_payload_mount),
        ("prepare_dispatch", _stage_prepare_dispatch),
        ("execute", _stage_execute),
    )


def _cmd_run(args, run_id: str = None) -> int:
    """（② AB-16 · C2）——生命周期驱动薄委托：RunSession 阶段序列表驱动（零行为变更）。

    原 ⓪-⑩ 内联巨函数体已全量迁入 RunSession（段体逐字保真）；行为/退出码/事件/
    manifest 键零变化；V1 边集零触碰（类内嵌 run.py · 零新增 glue import 面）。
    """
    session = RunSession(args, run_id=run_id)
    return session.run()


def intent_name_needs_local(intent_name: str) -> bool:
    """§6.4 行 2/3：CTF/合规场景目标必须为 *.local.yaml（QA-B-08：实体不入仓）。"""
    return intent_name in ("ctf", "compliance")


# ── 子命令：resume / abandon / gc（§4.5 第 3/4 条） ───────────────────────────

def _cmd_resume(args) -> int:
    run_id = _validated_run_id(args.run_id)
    run_dir = RUNS_ROOT / run_id
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.exists():
        raise RunError(f"run_not_found:{run_id}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except ValueError:
        raise RunError(f"manifest_corrupt:{run_id}") from None
    if manifest.get("status") == "finalized":
        return EXIT_OK                                    # 幂等：已终态不重复执行
    params = manifest.get("params") or {}
    ns = SimpleNamespace(
        cmd="run", intent=params.get("intent") or "exam",
        scenario=params.get("scenario") or "",
        target=args.target or params.get("target") or "",
        scope=args.scope or params.get("scope") or "",
        dry_run=bool(params.get("dry_run")),
        payload_dir=params.get("payload_dir", ""),
        payload_variant=params.get("payload_variant", ""),
        payload_param=params.get("payload_param") or [],
        baseline=params.get("baseline", ""),
        max_requests=args.max_requests, max_seconds=args.max_seconds,
        budget_units=args.budget_units)
    return _cmd_run(ns, run_id=run_id)


def _cmd_abandon(args) -> int:
    run_id = _validated_run_id(args.run_id)
    run_dir = RUNS_ROOT / run_id
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.exists():
        raise RunError(f"run_not_found:{run_id}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except ValueError:
        raise RunError(f"manifest_corrupt:{run_id}") from None
    if manifest.get("status") == "finalized":
        return EXIT_OK                                    # 幂等
    manifest.setdefault("stages", {})
    _write_event(run_dir, {"event": "run.abandoned",
                           "by": "operator"})             # §4.5：写终态事件
    manifest["abandoned"] = True
    manifest["stages"]["abandon"] = "operator"
    _touch_manifest(run_dir, manifest, status="finalized")  # 不删除目录
    _write_event(run_dir, {"event": "run.finalized", "outcome": "abandoned"})
    if not (run_dir / "result.json").exists():
        _write_result(run_dir, run_id=run_id, status="abandoned", dry_run=False,
                      degraded=False, reason="abandoned_by_operator")
    return EXIT_OK


def _cmd_gc(args) -> int:
    """§4.5 第 4 条：清理过期 exchange 与无 manifest 引用的孤儿产物；有 manifest 的 run 保留。"""
    cutoff = time.time() - args.ttl_days * 86400
    removed = {"exchange": 0, "orphan_runs": 0}
    if EXCHANGE_ROOT.exists():
        for path in list(EXCHANGE_ROOT.iterdir()):
            if path.is_dir() and path.stat().st_mtime < cutoff:
                shutil.rmtree(path, ignore_errors=True)
                removed["exchange"] += 1
    if RUNS_ROOT.exists():
        for path in list(RUNS_ROOT.iterdir()):
            if (path.is_dir() and path.stat().st_mtime < cutoff
                    and not (path / "manifest.json").exists()):
                shutil.rmtree(path, ignore_errors=True)
                removed["orphan_runs"] += 1
    print(json.dumps({"gc": removed, "ttl_days": args.ttl_days}, ensure_ascii=False))
    return EXIT_OK


# ── CLI（唯一入口；hooks/文档不得出现绕过本入口的引擎直连命令，§4.3） ─────────────

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="glue/run.py",
                                     description="唯一执行入口：scope→Governor→调度（§4.3）")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_run = sub.add_parser("run", help="执行一次攻击场景 run")
    p_run.add_argument("--intent", required=False, default=None, choices=INTENTS,
                       help="意图族（§6.4：exam/ctf/compliance；与 --skill 互斥）")
    p_run.add_argument("--scenario", default=None,
                       help="场景标识（占位符 {scenario}；与 --skill 互斥）")
    p_run.add_argument("--skill", default=None, dest="skill",
                       help="skill 标识（SDE-B-04 增量入口 · .agents/skills/<id>/skill.yaml；"
                            "与 --intent/--scenario 互斥）")
    p_run.add_argument("--procedure", default=None, dest="procedure",
                       help="skill 内 procedure id（单 procedure manifest 缺省可略）")
    p_run.add_argument("--params", action="append", default=None, dest="skill_params",
                       metavar="KEY=VALUE",
                       help="skill 参数绑定（可重复；{param} 整值绑定 · §四 4.1）")
    p_run.add_argument("--target", default="", help="目标文件路径（ctf/compliance 必须为 *.local.yaml）")
    p_run.add_argument("--scope", default="", help="签名 scope 文件（QA-B-06：所有场景 fail-closed 必验）")
    p_run.add_argument("--roe", default="", dest="roe",
                    help="ROE-I 机读 YAML 路径（roe 段 scope 必备；缺省按 engagement_id 约定路径）")
    p_run.add_argument("--preflight", action="store_true",
                       help="预飞可达性探测（T5 · 真实出网目标；不可达 fail-closed 拒跑）")
    p_run.add_argument("--roe-allow", action="append", default=None, dest="roe_allow",
                       metavar="D-XX",
                       help="G4 逐次确认临时允许标记（仅 S2 类 · 本次动作作用域 · 禁批量/预授权）")
    p_run.add_argument("--dry-run", action="store_true", help="显式 dry-run（不 spawn 引擎）")
    p_run.add_argument("--payload-dir", default="", dest="payload_dir",
                       help="载荷注册表目录（assets/payloads 三件套，§3.6；缺省跳过零行为变化）")
    p_run.add_argument("--payload-variant", default="", dest="payload_variant",
                       help="变体 id（variants.yaml；缺省用默认 templated 核心）")
    p_run.add_argument("--payload-param", action="append", default=None, dest="payload_param",
                       metavar="KEY=VALUE", help="槽位参数（可重复；StrictUndefined 语义）")
    p_run.add_argument("--baseline", default="", dest="baseline",
                       help="基线 summary.json（QC-11：缺省本次为基线；缺/坏 fail-closed）")
    for flag, dest in (("--max-requests", "max_requests"),
                       ("--max-seconds", "max_seconds"),
                       ("--budget-units", "budget_units")):
        p_run.add_argument(flag, type=int, default=None, dest=dest,
                           help="Governor 收紧项（不可放大 scope 预算）")

    p_resume = sub.add_parser("resume", help="续跑 unfinished run（§4.5 第 3 条）")
    p_resume.add_argument("--run-id", required=True)
    p_resume.add_argument("--target", default="")
    p_resume.add_argument("--scope", default="")
    for flag, dest in (("--max-requests", "max_requests"),
                       ("--max-seconds", "max_seconds"),
                       ("--budget-units", "budget_units")):
        p_resume.add_argument(flag, type=int, default=None, dest=dest)

    p_abandon = sub.add_parser("abandon", help="显式放弃 unfinished run（写终态事件，不删除）")
    p_abandon.add_argument("--run-id", required=True)

    p_gc = sub.add_parser("gc", help="清理过期 exchange 与孤儿产物（§4.5 第 4 条）")
    p_gc.add_argument("--ttl-days", type=int, default=DEFAULT_TTL_DAYS)

    return parser


def main(argv=None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.cmd == "run":
            return _cmd_run(args)
        if args.cmd == "resume":
            return _cmd_resume(args)
        if args.cmd == "abandon":
            return _cmd_abandon(args)
        if args.cmd == "gc":
            return _cmd_gc(args)
    except RunError as exc:
        print(f"run.py fail-closed: {exc}", file=sys.stderr)
        return EXIT_FAILED
    parser.error(f"unknown subcommand: {args.cmd}")
    return EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())
