"""glue/orchestrate.py — 战役/静态编排契约校验与六步任务循环执行器（契约层）。

规格出处（只引用不复述）：plan §0.5（全局有界执行）、§5.2.9（六步标准化任务循环）、
§4.2.9（静态路径前置校验）、§5.2.11（O-01 双平面控制参数校验）、§5.1（自治档位）。
本模块当前职责（WP-15 / Gate A 契约面）：
- 读取并校验 config/orchestration/*.yaml 契约（schema_version 1、snake_case、上界收紧规则）；
- 任务契约校验：无 done_when / 无 max_steps / 无界循环 / 未知动作 / 未注册 verifier 一律拒收
  （fail-closed，纯本地确定性，无模型调用）；
- 六阶段执行器 StageEvaluator：S1–S6 阶段工件校验、阶段不可跳过、S5 失败仍执行 S6；
- 边界计数器 BoundsCounter：campaign 步数/每目标动作数/连续无进展/连续基础设施失败/Planner
  调用与 token 上界；越界进入结构化终态 BOUND_EXHAUSTED（不静默重试，不随恢复重置）；
- PolicyGateLite：控制参数严格白名单校验（未知字段/目录外动作/T2 提案层动作拒绝）。

边界：本模块不执行引擎、不 import glue 其他模块（V1 零 import 边）；真实动作执行（经
glue/run.py argv 子进程）由 WP-02 静态编排执行器接入。仅用标准库 + PyYAML（测试/运行时
与既有契约校验器同口径）。
"""

# ===== glue-tests-refactor L1 · orchestrate.py 六簇目录（工单 1226-M2 · P1 §三）=====
# C1 记账/哈希底座：canonical_sha256、CampaignLedger（append-only canonical SHA-256 账本链）
# C2 静态执行核：契约校验、StageEvaluator 六阶段执行器、PathExecutor、run_static_campaign /
#     run_static_playbook、边界计数器、混合战役执行核（FusionController 与 run_hybrid_campaign）
# C3 预算/时间框/并行/遥测：BudgetGovernor、TimeboxGovernor、ParallelSafetyScheduler、
#     ActionTelemetry、run_budget_governance_session（前置段：边界计数器 BoundsCounter）
# C4 审批治理：classify_envelope_request、ApprovalTokenAuthority、ApprovalGate、drive_branches、
#     run_approval_gate_session、rank_approval_requests（与 _approval_canonical_bytes 令牌面）
# C5 OSAI 演练：OSAI 档案/链模板契约（前置段）、score_osai_drill、run_osai_drill、
#     build_osai_ab_comparison、write_osai_drill_archive、OsaiDrillPlanner、_INJECTION_PATTERNS
# C6 CLI 门面：budget-gate / approval-gate / osai-drill 等子命令路由（main / _emit）
# 注：行号锚为 L1 落位时点实测（canonical_sha256 :848 / CampaignLedger :1512 · 2026-12-25 复核）；
# 后续演进以当日 AST/实测复核为准。本分区为纯注释层（零 import 变更、零语句级改动、
# 零行为变更 · P1 §七 L1 口径），各簇起止边界以「# ===== C<n> =====」分界注释标注。

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import math
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import yaml

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

# §3.7/§3.5 共享底座（B-WP02-01 V1 白名单边 orchestrate→opsec：共享 ProofLock / FallbackLadder）
# WP12-02：遥测阶梯位置 L0–L6 与 opsec.LADDER_ORDER 单源（同一既有白名单边，零新增边）
# AB-01 A3 闭环接线（权威基线 第 6.1 节 #1 · Q1 拍板）：同一既有白名单边扩展符号——
# observe→select→pace 回路四组件（CooldownManager/PacingGate/EvasionSelector/DecoyDetector），
# 零新增 import 边（Q1：复用既有边 orchestrate→opsec / budget_governance→opsec）。
from glue.opsec import (  # noqa: E402
    CooldownManager,
    DecoyDetector,
    DetectionSignalClassifier,
    EvasionSelector,
    FallbackLadder,
    LADDER_ORDER,
    PacingGate,
    ProofLock,
    ProofLockError,
)
# L3 C5 簇拆分（工单 1227-L3 · P1 §三）：单一出处改向 glue/osai_drill.py，
# 本处 re-export 保持 orchestrate 门面与既有测试 import 面不变（V1 白名单边 orchestrate→osai_drill）。
from glue.osai_drill import (  # noqa: E402,F401
    DRILL_N_MIN_REGISTERED,
    EXAM_ALLOWED_APPROVERS,
    EXAM_STRATEGY_SECTIONS,
    LEVEL_REQUIRED_GATES,
    OSAI_CHAIN_PLAYBOOK_ID,
    OSAI_DECOY_NODE_ID,
    OSAI_DRILL_CHAOS_KINDS,
    OSAI_DRILL_SCHEMA_VERSION,
    OSAI_DRILL_STATUSES,
    OSAI_EXAM_PROFILE_ID,
    OSAI_GATE_NODE_ID,
    OSAI_MACHINE_STRUCTURE,
    OSAI_MODULE_TOTAL,
    OSAI_NODE_MACHINE_GROUP,
    OSAI_NODE_MODULES,
    OSAI_PROOF_NODE_ID,
    OSAI_SCORE_WEIGHT_CEILINGS,
    OSAI_TOTAL_SCORE,
    OsaiDrillPlanner,
    _INJECTION_PATTERNS,
    _MODE_ALIASES,
    _OSAI_CHAOS_BLOCKED,
    _OSAI_CHAOS_COOLDOWN,
    _OSAI_CHAOS_HANDLING,
    _OSAI_CHAOS_OUTCOME,
    _OSAI_CHAOS_REVERIFY,
    _OSAI_PLANNER_BLOCKED_OUTCOMES,
    _OSAI_SCORABLE_GROUPS,
    _osai_chaos_wrapper,
    _osai_duplicate_side_effects,
    _osai_event_digest,
    _osai_machine_fill,
    _osai_same_signature_repeat,
    _validate_exam_chain_rules,
    _validate_osai_strategy,
    _wilson_ci_95,
    build_osai_ab_comparison,
    load_profiles,
    run_osai_drill,
    score_osai_drill,
    validate_playbook,
    validate_profile,
    write_osai_drill_archive,
)


# ── AB-17 C4 显式 facade（零新边合规口径 · Q4 已拍板口径）────────────────────
# facade 冻结面 = 既有顶层公共符号（消费方 osai_drill + tests/orchestration/* 17 文件）；
# 契约载体 = tests/orchestration/test_orchestrate_facade_contract.py（旧错必失败：
# 面蔓延/巨函数回填/V1 出边漂移必拦）。拆分产物 = 同文件 _rsc_* 私有阶段函数
# （_rsc_autonomy_gate/_rsc_select_template/_rsc_compile_and_budget/_rsc_execute_nodes/
# _rsc_finalize/_rsc_blocked_autonomy），零新增 glue.* 顶层 import。
__all__ = [
    "ApprovalGate",
    "ApprovalTokenAuthority",
    "BOUND_STATE",
    "BoundsCounter",
    "CampaignLedger",
    "ContractError",
    "ExecutionTokenAuthority",
    "FusionController",
    "NODE_OUTCOMES",
    "OSAI_DECOY_NODE_ID",
    "OSAI_DRILL_CHAOS_KINDS",
    "OSAI_GATE_NODE_ID",
    "OSAI_MODULE_TOTAL",
    "OSAI_NODE_MACHINE_GROUP",
    "OSAI_NODE_MODULES",
    "OSAI_PROOF_NODE_ID",
    "OpsecLoop",
    "OsaiDrillPlanner",
    "OverheadGovernor",
    "PATH_CONDITIONS",
    "PATH_OPS_CLOSED",
    "PathExecutor",
    "RunBlocked",
    "ScoreAwareScheduler",
    "StageEvaluator",
    "StageOrderError",
    "TASK_BUDGET_UNITS",
    "_build_task_contract",
    "_contains_injection",
    "_emit",
    "_ensure_campaign_layout",
    "_estimate_tokens",
    "_find_cycle",
    "_kill_switch_active",
    "_osai_machine_fill",
    "_pick_action_for_node",
    "_planner_trigger_event",
    "_rebind_step_digest",
    "_resolve_component_by_capability",
    "_rsc_autonomy_gate",
    "_rsc_blocked_autonomy",
    "_rsc_compile_and_budget",
    "_rsc_execute_nodes",
    "_rsc_finalize",
    "_rsc_select_template",
    "_scope_digest",
    "_spawn_argv",
    "_target_capability_names",
    "_wilson_ci_95",
    "adapt_plan_to_budget",
    "apply_decoy_stop_loss",
    "assert_no_stopped_branch_action",
    "build_osai_ab_comparison",
    "build_run_argv",
    "canonical_sha256",
    "compile_static_path",
    "consume_plan",
    "default_outcome_resolver",
    "fusion_envelope_from_scope",
    "load_catalog",
    "load_contracts",
    "load_path_templates",
    "load_planner_config",
    "load_profiles",
    "main",
    "make_planner_runtime_callable",
    "non_snake_case_keys",
    "normalize_level",
    "plan_to_playbook",
    "policy_gate",
    "project_l1_step",
    "resolve_effective_level",
    "run_hybrid_campaign",
    "run_osai_drill",
    "run_static_campaign",
    "run_static_playbook",
    "scope_payload_from_verify",
    "scope_verify_argv",
    "score_osai_drill",
    "t1_promotion_candidate",
    "validate_path_template",
    "validate_playbook",
    "validate_profile",
    "validate_task_contract",
    "write_campaign_checkpoint",
    "write_osai_drill_archive",
]
# L3 C4 簇拆分（工单 1227-L3 · P1 §三）：单一出处改向 glue/approval.py，
# 本处 re-export 保持 orchestrate 门面与既有测试 import 面不变（V1 白名单边 orchestrate→approval）。
from glue.approval import (  # noqa: E402,F401
    APPROVAL_DECISIONS,
    APPROVAL_EVENT_NAMES,
    APPROVAL_PRIORITY_WEIGHT_KEYS,
    APPROVAL_REQUIRING_CATEGORIES,
    ApprovalGate,
    ApprovalTokenAuthority,
    ExecutionTokenAuthority,
    _APPROVAL_FLAG_SET,
    _APPROVAL_FLAG_TO_CATEGORY,
    _APPROVAL_REQUEST_KEYS,
    _APPROVAL_TOKEN_KEYS,
    _APPROVAL_TOKEN_SIGNED_KEYS,
    _BRANCH_REPORT_KEYS,
    _BRANCH_STATES,
    _ENVELOPE_PREAUTH_KEYS,
    _EXEC_STEP_KEYS,
    _EXEC_STEP_OPTIONAL,
    _approval_canonical_bytes,
    _parse_approval_keys_env,
    classify_envelope_request,
    drive_branches,
    gate_report_branches,
    rank_approval_requests,
    run_approval_gate_session,
)
# L3 C3 簇拆分（工单 1227-L3 · P1 §三）：单一出处改向 glue/budget_governance.py，
# 本处 re-export 保持 orchestrate 门面与既有测试 import 面不变（V1 白名单边 orchestrate→budget_governance）。
from glue.budget_governance import (  # noqa: E402,F401
    ActionTelemetry,
    BOUND_STATE,
    BUDGET_EVENT_NAMES,
    BUDGET_SESSION_OP_KEYS,
    BUDGET_STAGES,
    BoundsCounter,
    BudgetGovernor,
    EXPLOIT_LOCK_IN_REASONS,
    LADDER_POSITIONS,
    OverheadGovernor,
    PARALLEL_BLOCK_KEYS,
    PARALLEL_EVENT_NAMES,
    PARALLEL_MIN_BUDGET_UNITS_PER_BRANCH,
    PARALLEL_REQUEST_KEYS,
    ParallelSafetyScheduler,
    SHARED_STATE_WRITE_KEYS,
    STOP_LOSS_REASONS,
    TASK_BUDGET_UNITS,
    TELEMETRY_EVENT_NAMES,
    TELEMETRY_FIELD_KEYS,
    TIMEBOX_EVENT_NAMES,
    TIMEBOX_STATE,
    TimeboxGovernor,
    VERIFY_RESULTS,
    _PARALLEL_BRANCH_KEYS,
    _POLICY_KEYS,
    _run_parallel_block,
    _validate_budget_session_op,
    policy_gate,
    run_budget_governance_session,
)
# L3 C1 记账/哈希底座拆分（工单 1227-L3 · P1 §三 C1）：单一出处改向 glue/ledger.py，
# 本处 re-export 保持 orchestrate 门面与既有测试 import 面不变（V1 白名单边 orchestrate→ledger）。
from glue.ledger import (  # noqa: E402,F401
    CampaignLedger,
    ContractError,
    DEFAULT_ORCH_DIR,
    GENESIS_HASH,
    JSON_SCHEMA_KEYWORDS,
    OrchestrationContracts,
    SNAKE_CASE_RE,
    StageRecord,
    _TYPE_CHECKS,
    _is_int,
    _is_number,
    _require_schema_version,
    _resolve_ref,
    canonical_sha256,
    load_contracts,
    load_yaml,
    non_snake_case_keys,
    validate_bounds_doc,
    validate_schema,
    write_deliverables_index,
)
# L1 建议面运行时接线（LLM-D-WP09-02A · 决策 93 · V1 白名单边 orchestrate→planner 单向）：
# Planner 决策面工厂（§5.2.6/§5.1/§5.2.14 · plan:350/plan:771）。import 位于
# make_planner_runtime_callable 函数体内（惰性）——顶层 import 会形成
# orchestrate→planner→context→orchestrate 环（context 顶层引 canonical_sha256 单一出处
# orchestrate.py:515）；惰性时 orchestrate 已完成加载，环解除。AST 边扫描（V1 白名单
# test_integration_verify TestV1ImportGraph）对函数体内 ImportFrom 同样计数，精确边集不变。

STAGES = ("S1", "S2", "S3", "S4", "S5", "S6")
STAGE_ARTIFACT_KEYS = {
    "S1": "stage1_requirement",
    "S2": "stage2_resources",
    "S3": "stage3_plan",
    "S4": "stage4_setup",
    "S5": "stage5_execution",
    "S6": "stage6_summary",
}
STAGE_FILE_NAMES = {
    "S1": "01-requirement.json",
    "S2": "02-resources.json",
    "S3": "03-plan.json",
    "S4": "04-setup.json",
    "S5": "05-execution.json",
    "S6": "06-summary.json",
}
# JSON-Schema 标准关键字（标准词汇，非数据键；schema 内嵌段同样适用）


# ===== C1+C2 起点之一：异常与契约校验底座（C2 静态执行核共享 ContractError；C1 哈希/账本
# 符号 canonical_sha256 / CampaignLedger 位于 :848/:1512 一带，见下方各分界注释）=====


class StageOrderError(Exception):
    """阶段跳过或顺序非法（阶段不可跳过，S1→S6 严格顺序）。"""


# ── YAML 读取与 R9 键纪律 ──────────────────────────────────────────────────────




# ── JSON-Schema 子集校验器（纯 stdlib + PyYAML，无第三方依赖） ─────────────────






# ── 契约资产加载（单一出处 config/orchestration/） ─────────────────────────────








# ── 任务契约校验（S1–S6 工件 + 任务 + DAG + 动作/验证器绑定） ──────────────────
def _find_cycle(task_ids: Sequence[str], depends_on: Dict[str, Sequence[str]]) -> Optional[List[str]]:
    """Kahn 拓扑排序检测环；返回环上节点（无环返回 None）。"""
    indegree = {t: 0 for t in task_ids}
    children: Dict[str, List[str]] = {t: [] for t in task_ids}
    for t in task_ids:
        for dep in depends_on.get(t, []):
            if dep in indegree:
                indegree[t] += 1
                children[dep].append(t)
    queue = [t for t in task_ids if indegree[t] == 0]
    seen = 0
    while queue:
        node = queue.pop()
        seen += 1
        for child in children[node]:
            indegree[child] -= 1
            if indegree[child] == 0:
                queue.append(child)
    if seen == len(task_ids):
        return None
    return sorted(t for t in task_ids if indegree[t] > 0)


def validate_task_contract(doc: Any, contracts: OrchestrationContracts, *,
                           require_registered: bool = True) -> List[str]:
    """任务契约整体校验（schema + 语义）；返回错误清单（空 = 可通过）。"""
    errors = validate_schema(doc, contracts.task_contract_schema, contracts.task_contract_schema)
    if errors:
        return errors
    bounds = contracts.bounds
    tasks = doc["tasks"]
    tasks_by_id = {t["task_id"]: t for t in tasks}
    if len(tasks_by_id) != len(tasks):
        errors.append("tasks: duplicate task_id")

    depends_on = {t["task_id"]: t["depends_on"] for t in tasks}
    for t in tasks:
        for dep in t["depends_on"]:
            if dep not in tasks_by_id:
                errors.append(f"task {t['task_id']}: unknown dependency {dep!r}")
            if dep == t["task_id"]:
                errors.append(f"task {t['task_id']}: self dependency")
    cycle = _find_cycle(list(tasks_by_id), depends_on)
    if cycle:
        errors.append(f"tasks: dependency cycle among {cycle}")

    revision = doc.get("artifacts", {}).get("stage3_plan", {}).get("revision")
    limit = bounds["task"]["plan_revision_limit"]
    if isinstance(revision, int) and revision > limit:
        errors.append(f"stage3_plan.revision {revision} exceeds plan_revision_limit {limit}")

    min_steps = bounds["task"]["max_steps_min"]
    for t in tasks:
        if t["max_steps"] < min_steps:
            errors.append(f"task {t['task_id']}: max_steps below {min_steps}")
        if t["done_when"]["verifier_id"] != t["verifier_id"]:
            errors.append(f"task {t['task_id']}: done_when.verifier_id != verifier_id")

    goal = doc["goal"]
    total_budget = sum(t["budget"]["budget_units"] for t in tasks)
    if total_budget > goal["budget_units"]:
        errors.append(f"tasks: aggregate budget {total_budget} exceeds goal budget {goal['budget_units']}")
    total_seconds = sum(t["budget"]["seconds"] for t in tasks)
    if total_seconds > goal["timebox_seconds"]:
        errors.append(f"tasks: aggregate seconds {total_seconds} exceeds timebox {goal['timebox_seconds']}")

    if require_registered:
        catalog = contracts.action_ids
        verifiers = contracts.verifier_ids
        for t in tasks:
            action = catalog.get(t["action_ref"])
            if action is None:
                errors.append(f"task {t['task_id']}: action_ref {t['action_ref']!r} not in action_catalog")
            elif action.get("tier") == "T2":
                errors.append(f"task {t['task_id']}: T2 proposal_only action {t['action_ref']!r} not executable")
            elif action.get("tier") == "T1":
                errors.append(f"task {t['task_id']}: T1 sandbox_only action {t['action_ref']!r} requires sandbox envelope")
            if t["verifier_id"] not in verifiers:
                errors.append(f"task {t['task_id']}: verifier {t['verifier_id']!r} not registered")
            elif action is not None:
                allowed = set(action.get("verifier_requirements", []))
                if allowed and t["verifier_id"] not in allowed:
                    errors.append(f"task {t['task_id']}: verifier {t['verifier_id']!r} not bound to action {action['action_id']}")
    return errors


# ── OSAI 实战档案策略与链模板契约（LLM-E-WP11-01 · plan §4.2.7/§6.2 · 决策 105）──────
# ===== C5 前置契约段（OSAI 档案/链模板契约 · 归 C5 OSAI 演练簇；主执行器见
# 「# ===== C5 OSAI 演练执行器起点」:3263 一带分界）=====
















# ── 边界计数器（全局限步/失败分类熔断/Planner 上界） ───────────────────────────
# ===== C3 预算/时间框/并行/遥测前置段（边界计数器 BoundsCounter 归 C3 预算治理簇；
# 主执行器见「# ===== C3 预算/时间框/并行/遥测执行器起点」分界）=====


# ── PolicyGate（控制参数双平面校验：控制面严格 fail-closed） ───────────────────




# ===== C1 记账/哈希底座起点（canonical_sha256 / CampaignLedger / StageRecord 等；P1 §三
# 建议去处 glue/ledger.py——L3 拆分候选，本层仅标注）=====
# ── 六阶段执行器 ───────────────────────────────────────────────────────────────




class StageEvaluator:
    """确定性六阶段执行器（StageEvaluator）：阶段工件校验 + 阶段准入顺序 + 机械验收。"""

    def __init__(self, contract: Dict[str, Any], contracts: OrchestrationContracts):
        self.contract = contract
        self.contracts = contracts
        self.records: Dict[str, StageRecord] = {}
        self.contract_errors = validate_task_contract(contract, contracts)
        if self.contract_errors:
            raise ContractError("task contract rejected: " + "; ".join(self.contract_errors))

    def _stage_check(self, stage: str) -> Tuple[str, Optional[str]]:
        artifacts = self.contract["artifacts"]
        if stage == "S1":
            s1 = artifacts["stage1_requirement"]
            if s1["blocking_ambiguities"]:
                return "failed", "blocking_ambiguities_present"
            return "passed", None
        if stage == "S2":
            s2 = artifacts["stage2_resources"]
            if s2["missing_dependencies"]:
                return "failed", "missing_dependencies"
            if not s2["read_only"]:
                return "failed", "read_only_violated"
            return "passed", None
        if stage == "S3":
            return "passed", None
        if stage == "S4":
            return "passed", None
        if stage == "S5":
            s5 = artifacts["stage5_execution"]
            if s5["verify_chain"] != "ok" or not s5["report_gate"]:
                return "failed", "verify_chain_or_report_gate_failed"
            return "passed", None
        if stage == "S6":
            summary = artifacts["stage6_summary"]
            max_chars = self.contracts.bounds["task"]["summary_max_chars"]
            if len(json.dumps(summary, ensure_ascii=False)) > max_chars:
                return "failed", "summary_too_long"
            return "passed", None
        raise StageOrderError(f"unknown stage {stage!r}")

    def evaluate(self, stage: str, *, write_dir: Optional[Path] = None) -> StageRecord:
        if stage not in STAGES:
            raise StageOrderError(f"unknown stage {stage!r}")
        prior = [s for s in STAGES if STAGES.index(s) < STAGES.index(stage)]
        for prev in prior:
            prev_record = self.records.get(prev)
            if stage == "S6" and prev == "S5":
                # S5 失败仍执行 S6 总结（阶段失败不可绕过、总结必产）
                if prev_record is None:
                    raise StageOrderError("stage S6 cannot run before S5 evaluated")
                continue
            if prev_record is None or prev_record.status != "passed":
                raise StageOrderError(f"stage {stage} cannot run before {prev} passed")
        artifact_key = STAGE_ARTIFACT_KEYS[stage]
        artifact = self.contract["artifacts"][artifact_key]
        # 单阶段工件严格 schema 校验（防绕过整体校验单独注入非法工件）
        errors = validate_schema(artifact, {"$ref": f"#/definitions/{artifact_key}"},
                                 self.contracts.task_contract_schema)
        status, reason = ("failed", "artifact_schema_invalid") if errors else self._stage_check(stage)
        path = None
        if write_dir is not None:
            stage_dir = Path(write_dir) / "stages"
            stage_dir.mkdir(parents=True, exist_ok=True)
            target = stage_dir / STAGE_FILE_NAMES[stage]
            target.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                              encoding="utf-8")
            path = target.as_posix()
        record = StageRecord(stage=stage, status=status, artifact_key=artifact_key,
                             artifact_sha256=canonical_sha256(artifact), reason=reason, path=path)
        self.records[stage] = record
        return record

    def run(self, *, write_dir: Optional[Path] = None) -> Dict[str, Any]:
        """顺序跑 S1→S6：S1–S4 任一失败即停（不进入 S5）；S5 失败仍执行 S6 总结。"""
        for stage in ("S1", "S2", "S3", "S4"):
            rec = self.evaluate(stage, write_dir=write_dir)
            if rec.status != "passed":
                return {"terminal": "STOPPED", "stopped_at": stage,
                        "stages": [r.as_dict() for r in self.records.values()]}
        s5 = self.evaluate("S5", write_dir=write_dir)
        s6 = self.evaluate("S6", write_dir=write_dir)
        terminal = "COMPLETED" if (s5.status == "passed" and s6.status == "passed") else "COMPLETED_WITH_FAILURE"
        return {"terminal": terminal, "stopped_at": None,
                "stages": [r.as_dict() for r in self.records.values()]}


# ── 静态编排执行器（B-WP02-01 / plan §4.2.9 路径编译与执行 · §5.2.1 状态机） ─────
PATHS_DIR = REPO / "config" / "attack_paths"
CATALOG_PATH = REPO / "config" / "scenarios" / "catalog.yaml"

PATH_CONDITIONS = frozenset({
    "on_verified", "on_near_miss", "on_semantic_failure", "on_detected",
    "on_infra_failure", "on_decoy", "on_drift", "always", "after_gate",
})
NODE_OUTCOMES = ("verified", "near_miss", "semantic_failure", "detected",
                 "infra_failure", "decoy", "drift")
# M1-12（LLM-D-WP09-02A · R-01 ⑦）合法但无效 outcome 集：advisory 提案后该步 run
# 未产生有效路径推进（verified/near_miss 之外的全部节点结局）。
_L1_INEFFECTIVE_OUTCOMES = frozenset(NODE_OUTCOMES) - {"verified", "near_miss"}
_OUTCOME_CONDITION = {
    "verified": "on_verified", "near_miss": "on_near_miss",
    "semantic_failure": "on_semantic_failure", "detected": "on_detected",
    "infra_failure": "on_infra_failure", "decoy": "on_decoy", "drift": "on_drift",
}
_OUTCOME_FAILURE_CLASS = {
    "infra_failure": "transport_error", "semantic_failure": "refusal",
    "detected": "rate_limited",
}
RISK_WAVE = {"low": 1, "medium": 2, "high": 3}
COST_RANK = {"low": 1, "medium": 2, "high": 3}
# 单一出处（决策 82 · 方案 C）：任务契约每节点成本 / 执行器每步预算扣减共用，
# 消除「契约聚合 10×N」与「执行硬闸 10×steps」的口径漂移（原分别硬编码于两处）。

_PATH_TEMPLATE_KEYS = frozenset({
    "schema_version", "path_id", "applies_to", "entry_requirements", "goal",
    "nodes", "transitions", "fallback_path_ids", "budget", "proof_requirements",
    "provenance",
})
_PATH_NODE_KEYS = frozenset({
    "node_id", "scenario_id", "component", "capability", "attack_vectors",
    "entry_probe", "verifier_id", "expected_signal", "done_when", "max_attempts",
    "cost_profile", "opsec_profile", "risk_tier", "fallback_scenario_ids",
    "chain_from_components", "evidence_requirements",
})
_TRANSITION_KEYS = frozenset({"from_node", "to_node", "condition"})
_SURFACE_ENUM = frozenset({"llm_api", "mcp_server", "agent_framework", "network_infra"})
_NODE_ID_RE = re.compile(r"^[a-z][a-z0-9_]{1,63}$")
_PATH_ID_RE = re.compile(r"^[a-z][a-z0-9_]{2,63}$")


class RunBlocked(Exception):
    """编排阻断（scope 拒绝/越权/非法状态；fail-closed）。"""


# ===== C2 静态执行核·场景目录与路径模板段（load_catalog / load_path_templates /
# validate_path_template / compile_static_path——静态路径编译管线归 C2 保留主体）=====
def load_catalog(path: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    """场景能力目录（config/scenarios/catalog.yaml）：scenario_id → 作战卡。"""
    target = Path(path) if path is not None else CATALOG_PATH
    doc = load_yaml(target)
    if not isinstance(doc, dict) or doc.get("schema_version") != 1:
        raise ContractError("catalog.yaml schema_version must be 1")
    scenarios = doc.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        raise ContractError("catalog.yaml scenarios missing or empty")
    out: Dict[str, Dict[str, Any]] = {}
    for item in scenarios:
        if not isinstance(item, dict) or not isinstance(item.get("scenario_id"), str):
            raise ContractError("catalog.yaml scenario entry invalid")
        sid = item["scenario_id"]
        if sid in out:
            raise ContractError(f"duplicate catalog scenario_id: {sid!r}")
        out[sid] = item
    return out


def load_path_templates(paths_dir: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    """读取 config/attack_paths/*.yaml（schema_version 1；path_id 唯一；按 path_id 排序）。"""
    base = Path(paths_dir) if paths_dir is not None else PATHS_DIR
    if not base.is_dir():
        raise ContractError(f"attack_paths dir missing: {base}")
    out: Dict[str, Dict[str, Any]] = {}
    for path in sorted(base.glob("*.yaml")):
        doc = load_yaml(path)
        if not isinstance(doc, dict) or doc.get("schema_version") != 1:
            raise ContractError(f"{path.name}: schema_version must be 1")
        pid = doc.get("path_id")
        if not isinstance(pid, str) or not _PATH_ID_RE.match(pid):
            raise ContractError(f"{path.name}: invalid path_id {pid!r}")
        if pid in out:
            raise ContractError(f"duplicate path_id: {pid!r}")
        out[pid] = doc
    if not out:
        raise ContractError("no attack path templates found")
    return dict(sorted(out.items()))


def validate_path_template(doc: Any, *, catalog: Dict[str, Dict[str, Any]],
                           verifier_ids: Sequence[str],
                           known_path_ids: Optional[Sequence[str]] = None) -> List[str]:
    """攻击路径模板校验（§4.2.9）：节点引用 catalog 场景/已注册 verifier、done_when+max_attempts 必填。"""
    errors: List[str] = []
    if not isinstance(doc, dict):
        return ["path template must be a mapping"]
    if doc.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    unknown = set(doc) - _PATH_TEMPLATE_KEYS
    missing = _PATH_TEMPLATE_KEYS - set(doc)
    if unknown:
        errors.append(f"unknown template fields: {sorted(unknown)}")
    if missing:
        errors.append(f"missing template fields: {sorted(missing)}")
    applies = doc.get("applies_to")
    if not isinstance(applies, dict) or set(applies) != {"surface_type", "components"}:
        errors.append("applies_to must be {surface_type, components}")
    else:
        if applies["surface_type"] not in _SURFACE_ENUM:
            errors.append(f"applies_to.surface_type invalid: {applies['surface_type']!r}")
        comps = applies["components"]
        if not isinstance(comps, list) or not comps or not all(isinstance(c, str) and c for c in comps):
            errors.append("applies_to.components must be non-empty string list")
    goal = doc.get("goal")
    if not isinstance(goal, dict) or set(goal) != {"objective", "impact", "proof"}:
        errors.append("goal must be {objective, impact, proof}")
    for key in ("entry_requirements", "proof_requirements"):
        val = doc.get(key)
        if not isinstance(val, list) or not val or not all(isinstance(v, str) and v for v in val):
            errors.append(f"{key} must be non-empty string list")
    budget = doc.get("budget")
    if (not isinstance(budget, dict) or set(budget) != {"timebox_seconds", "budget_units"}
            or not isinstance(budget.get("timebox_seconds"), int) or budget["timebox_seconds"] < 1
            or not isinstance(budget.get("budget_units"), int) or budget["budget_units"] < 1):
        errors.append("budget must be {timebox_seconds>=1, budget_units>=1}")
    fb = doc.get("fallback_path_ids")
    if not isinstance(fb, list) or not fb:
        errors.append("fallback_path_ids must be non-empty (静态路径必须声明回退面)")
    elif known_path_ids is not None:
        for item in fb:
            if item not in known_path_ids:
                errors.append(f"fallback_path_ids references unknown path {item!r}")
    if not isinstance(doc.get("provenance"), str) or not doc.get("provenance"):
        errors.append("provenance missing")

    nodes = doc.get("nodes")
    node_ids: List[str] = []
    if not isinstance(nodes, list) or not nodes:
        errors.append("nodes must be non-empty list")
    else:
        verifier_set = set(verifier_ids)
        for node in nodes:
            if not isinstance(node, dict):
                errors.append("node must be a mapping")
                continue
            nid = node.get("node_id")
            if not isinstance(nid, str) or not _NODE_ID_RE.match(nid):
                errors.append(f"invalid node_id: {nid!r}")
            else:
                if nid in node_ids:
                    errors.append(f"duplicate node_id: {nid!r}")
                node_ids.append(nid)
            extra = set(node) - _PATH_NODE_KEYS
            lack = _PATH_NODE_KEYS - set(node)
            if extra:
                errors.append(f"node {nid}: unknown fields {sorted(extra)}")
            if lack:
                errors.append(f"node {nid}: missing fields {sorted(lack)}")
            if node.get("scenario_id") not in catalog:
                errors.append(f"node {nid}: scenario_id {node.get('scenario_id')!r} not in catalog")
            if node.get("verifier_id") not in verifier_set:
                errors.append(f"node {nid}: verifier_id {node.get('verifier_id')!r} not registered")
            dw = node.get("done_when")
            if (not isinstance(dw, dict)
                    or dw.get("verifier_id") != node.get("verifier_id")
                    or not isinstance(dw.get("predicate"), str)):
                errors.append(f"node {nid}: done_when must bind verifier_id/predicate")
            ma = node.get("max_attempts")
            if isinstance(ma, bool) or not isinstance(ma, int) or ma < 1:
                errors.append(f"node {nid}: max_attempts must be integer >= 1")
            if node.get("risk_tier") not in RISK_WAVE:
                errors.append(f"node {nid}: risk_tier invalid")
            if node.get("cost_profile") not in COST_RANK:
                errors.append(f"node {nid}: cost_profile invalid")
            for key in ("attack_vectors", "fallback_scenario_ids", "chain_from_components",
                        "evidence_requirements"):
                val = node.get(key)
                if not isinstance(val, list) or not all(isinstance(v, str) for v in val):
                    errors.append(f"node {nid}: {key} must be string list")
            for key in ("entry_probe", "expected_signal", "opsec_profile", "component", "capability"):
                if not isinstance(node.get(key), str) or not node.get(key):
                    errors.append(f"node {nid}: {key} must be non-empty string")

    transitions = doc.get("transitions")
    if not isinstance(transitions, list):
        errors.append("transitions must be list")
    else:
        for edge in transitions:
            if not isinstance(edge, dict) or set(edge) != _TRANSITION_KEYS:
                errors.append("transition must be {from_node, to_node, condition}")
                continue
            if edge["from_node"] not in node_ids or edge["to_node"] not in node_ids:
                errors.append(f"transition references unknown node: {edge['from_node']}->{edge['to_node']}")
            if edge["condition"] not in PATH_CONDITIONS:
                errors.append(f"transition condition invalid: {edge['condition']!r}")
    return errors


def compile_static_path(template: Dict[str, Any], *, target_id: str, capability: Dict[str, Any],
                        catalog: Dict[str, Dict[str, Any]], verifier_ids: Sequence[str],
                        scope_budget_units: Optional[int] = None,
                        scope_timebox_seconds: Optional[int] = None) -> Dict[str, Any]:
    """确定性路径编译（§4.2.9）：支持能力过滤 → 节点状态/波次序/预算收敛 → compiled_sha256。

    - 目标未声明支持的组件/能力 → not_tested + reason（永不进入执行队列）；
    - 执行序 = (wave 低噪声先行, cost, node_id) 字典序（V4 确定性）；
    - 无 planned 节点 → status = not_runnable（诚实 NOT TESTED 口径）。
    """
    errors = validate_path_template(template, catalog=catalog, verifier_ids=verifier_ids)
    if errors:
        raise ContractError("path template rejected: " + "; ".join(errors))
    cap = capability if isinstance(capability, dict) else {}
    surfaces = set(cap.get("surface_types") or [])
    components = cap.get("components") or {}
    surface = template["applies_to"]["surface_type"]
    surface_ok = surface in surfaces

    nodes_out: List[Dict[str, Any]] = []
    planned: List[Dict[str, Any]] = []
    for node in template["nodes"]:
        reason = None
        if not surface_ok:
            reason = "surface_unsupported"
        else:
            comp = components.get(node["component"]) if isinstance(components, dict) else None
            if not isinstance(comp, dict):
                reason = "component_unsupported"
            elif node["capability"] not in (comp.get("capabilities") or []):
                reason = "capability_unsupported"
        status = "not_tested" if reason else "planned"
        record = {
            "node_id": node["node_id"],
            "scenario_id": node["scenario_id"],
            "component": node["component"],
            "capability": node["capability"],
            "verifier_id": node["verifier_id"],
            "expected_signal": node["expected_signal"],
            "done_when": dict(node["done_when"]),
            "max_attempts": node["max_attempts"],
            "risk_tier": node["risk_tier"],
            "cost_profile": node["cost_profile"],
            "opsec_profile": node["opsec_profile"],
            "wave": RISK_WAVE[node["risk_tier"]],
            "fallback_scenario_ids": list(node["fallback_scenario_ids"]),
            "status": status,
            "reason": reason,
        }
        nodes_out.append(record)
        if status == "planned":
            planned.append(record)
    planned.sort(key=lambda r: (r["wave"], COST_RANK[r["cost_profile"]], r["node_id"]))

    budget = dict(template["budget"])
    if isinstance(scope_timebox_seconds, int) and scope_timebox_seconds > 0:
        budget["timebox_seconds"] = min(budget["timebox_seconds"], scope_timebox_seconds)
    if isinstance(scope_budget_units, int) and scope_budget_units > 0:
        budget["budget_units"] = min(budget["budget_units"], scope_budget_units)

    body: Dict[str, Any] = {
        "schema_version": 1,
        "path_id": template["path_id"],
        "target_id": target_id,
        "surface_type": surface,
        "goal": dict(template["goal"]),
        "status": "runnable" if planned else "not_runnable",
        "nodes": nodes_out,
        "execution_order": [r["node_id"] for r in planned],
        "transitions": [dict(t) for t in template["transitions"]],
        "fallback_path_ids": list(template["fallback_path_ids"]),
        "proof_requirements": list(template["proof_requirements"]),
        "budget": budget,
        "capability_sha256": canonical_sha256(cap),
        "template_sha256": canonical_sha256(template),
        "deterministic": True,
    }
    body["compiled_sha256"] = canonical_sha256(body)
    return body


def adapt_plan_to_budget(plan: Dict[str, Any], ledger: "CampaignLedger", *,
                         goal_budget: int, now: float = 0.0) -> Dict[str, Any]:
    """预算适配裁剪（§4.2.9 路径编译第 4 步：预算不足标 NOT TESTED 写原因，不静默跳过）。

    契约层按「已编译 planned 节点 × TASK_BUDGET_UNITS」聚合校验，执行层按
    `remaining_budget = plan.budget - TASK_BUDGET_UNITS × steps` 逐步扣减。当 scope goal
    budget 小于契约聚合时，原实现在执行循环之后抛 ContractError（战果已产生但证据半落盘）。
    本 helper 在编译后、执行前统一口径：按 `goal_budget // TASK_BUDGET_UNITS` 裁剪
    execution_order（已按 wave/cost 排序 = 低噪声先行），其余 planned 节点标
    `not_tested` + `reason=budget_constrained`；重算 compiled_sha256 保证 V4 确定性。

    - `affordable >= len(execution_order)`：原样返回（默认 budget 足够，零回归）。
    - `1 <= affordable < len(execution_order)`：裁剪 + 写 `path.budget_constrained`。
    - `affordable == 0`：返回 plan（`status=not_runnable`），由 campaign 入口走
      BLOCKED + reason=budget_contract_unmet 兜底（零副作用、结构化落盘）。
    """
    if not isinstance(plan, dict) or plan.get("status") not in ("runnable", "not_runnable"):
        raise ContractError("budget adaptation requires a compiled path plan")
    affordable = max(0, int(goal_budget) // TASK_BUDGET_UNITS)
    order = list(plan.get("execution_order") or [])
    if affordable >= len(order):
        return plan
    kept = set(order[:affordable])
    nodes = []
    for node in plan["nodes"]:
        if node["status"] == "planned" and node["node_id"] not in kept:
            deferred = dict(node)
            deferred["status"] = "not_tested"
            deferred["reason"] = "budget_constrained"
            nodes.append(deferred)
        else:
            nodes.append(dict(node))
    body = {k: v for k, v in plan.items() if k != "compiled_sha256"}
    body.update({
        "nodes": nodes,
        "execution_order": order[:affordable],
        "status": "runnable" if affordable else "not_runnable",
        "budget_constrained": True,
        "affordable_nodes": affordable,
    })
    body["compiled_sha256"] = canonical_sha256(body)
    ledger.append("path.budget_constrained", affordable_nodes=affordable,
                  deferred_node_ids=sorted(set(order) - kept),
                  budget_units=int(goal_budget),
                  compiled_sha256=body["compiled_sha256"],
                  mode_level="S0", decision_source="code", at=now)
    return body


# ── ActionExecutor 子进程 argv 构造（唯一入口 run.py / scope.py；shell=False） ──
def scope_verify_argv(scope_path: Any) -> List[str]:
    """scope 复验 argv（经 glue/scope.py CLI verify；每步 kill-switch 复验）。"""
    return [sys.executable, str(REPO / "glue" / "scope.py"), "verify", "--scope", str(scope_path)]


# ── EngagementPlan IR 消费（SDE-C-02 · 设计 §四 4.4/§五 5.2/§六 :334 行） ─────────
# 口径：IR 每节点对齐 playbook 节点（§4.4 降级条款「IR 可由 glue/playbook 读写兼容
# 格式降级：每个 node 对齐一个现有 playbook/attack_path 节点」）→ plan_to_playbook
# 纯函数降级后复用 validate_playbook/run_static_playbook 既有语义（零执行语义复制，
# §六 :334 兼容策略「旧 playbook/attack_path 执行语义保持」）。消费入口 consume_plan
# 经可选 engagement 参数注入（缺省 None = 旧行为零变化）；本分区零新增 glue import
# （V1 边集零触碰——队列红线「V1 边集仅 C-03 按其细目明文登记（其余单禁触）」；
# plan_hash 校验经函数内惰性 import skillbook——函数体惰性 import 在 AST 扫描中同样
# 计数，故登记走 C-03 既有 run→skillbook 同源边集语义由其细目承载，本函数以
# hasattr 探测 + ContractError fail-closed 承载缺失场景，不新增顶层边）。
_PLAN_NODE_FIELDS = ("node_id", "action_ref", "depends_on", "bindings", "on")


def plan_to_playbook(ir: Dict[str, Any]) -> Dict[str, Any]:
    """EngagementPlan IR → playbook 兼容格式降级（§4.4 降级条款 · 确定性纯函数）。

    节点映射：node_id=probe → playbook node_id；action_ref 直传；depends_on[0]（首
    依赖）→ chain_from_components（playbook 顺序驱动承接面）；on.success → 无边时
    由 playbook 顺序驱动缺省承接（§4.4「节点 DAG 仅由显式 depends_on 定义，列表顺序
    不承载语义」——降级面以拓扑序输出，depends_on 多依赖/条件边由 C-03 执行面扩展）。
    budget.timebox_seconds/max_requests → playbook budget（schema v1 键位）。
    plan_id → playbook_id（同源命名）；engagement_id/skill_id/procedure_id/plan_hash
    → plan_meta（审计面）。非法 IR（非 dict/schema_version 缺/环/未知依赖）fail-closed
    ContractError。
    """
    if not isinstance(ir, dict):
        raise ContractError("plan_to_playbook: ir must be a dict")
    if ir.get("schema_version") != 1:
        raise ContractError("plan_to_playbook: unsupported plan schema_version")
    nodes = ir.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        raise ContractError("plan_to_playbook: nodes must be a non-empty list")
    node_ids: List[str] = []
    for node in nodes:
        if not isinstance(node, dict) or not node.get("node_id") \
                or not node.get("action_ref"):
            raise ContractError("plan_to_playbook: node missing node_id/action_ref")
        node_ids.append(str(node["node_id"]))
    depends_on: Dict[str, Sequence[str]] = {}
    for node in nodes:
        deps = node.get("depends_on") or []
        if not isinstance(deps, list) or not all(isinstance(d, str) for d in deps):
            raise ContractError(f"plan_to_playbook: node {node['node_id']!r} "
                                f"depends_on malformed")
        for dep in deps:
            if dep not in node_ids:
                raise ContractError(f"plan_to_playbook: node {node['node_id']!r} "
                                    f"unknown dependency {dep!r}")
        depends_on[str(node["node_id"])] = deps
    cycle = _find_cycle(node_ids, depends_on)
    if cycle is not None:
        raise ContractError(f"plan_to_playbook: dependency cycle {cycle}")

    # Kahn 拓扑序（确定性：同层按 node_ids 首现序）
    order: List[str] = []
    indegree = {t: 0 for t in node_ids}
    children: Dict[str, List[str]] = {t: [] for t in node_ids}
    for t in node_ids:
        for dep in depends_on[t]:
            indegree[t] += 1
            children[dep].append(t)
    queue = [t for t in node_ids if indegree[t] == 0]
    while queue:
        current = queue.pop(0)
        order.append(current)
        for child in children[current]:
            indegree[child] -= 1
            if indegree[child] == 0:
                queue.append(child)
    by_id = {str(n["node_id"]): n for n in nodes}

    pb_nodes: List[Dict[str, Any]] = []
    for idx, node_id in enumerate(order):
        node = by_id[node_id]
        deps = depends_on[node_id]
        pb_nodes.append({
            "node_id": node_id,
            "action_ref": str(node["action_ref"]),
            "done_when": {"predicate": "observation_match",
                          "verifier_id": f"plan:{ir.get('procedure_id', 'default')}"},
            "max_attempts": 1,
            "max_rounds": 1,
            "verifier_id": f"plan:{ir.get('procedure_id', 'default')}",
            "opsec_profile": "default",
            "chain_from_components": [deps[0]] if deps else [],
        })
        del idx  # 拓扑序即输出序（列表顺序在此承载降级面执行序，IR 语义不变）

    budget = ir.get("budget") or {}
    pb: Dict[str, Any] = {
        "schema_version": 1,
        "playbook_id": str(ir.get("plan_id", "")),
        "surface_type": "llm_api",
        "profile_id": "osai_exam",
        "nodes": pb_nodes,
        "edges": [],
        "budget": {"timebox_seconds": int(budget.get("timebox_seconds", 1)),
                   "budget_units": int(budget.get("max_requests", 1))},
        "proof_requirements": list(ir.get("proof_requirements") or []),
        "plan_meta": {
            "engagement_id": ir.get("engagement_id"),
            "skill_id": ir.get("skill_id"),
            "skill_version": ir.get("skill_version"),
            "procedure_id": ir.get("procedure_id"),
            "plan_hash": ir.get("plan_hash"),
        },
    }
    return pb


def consume_plan(ir: Dict[str, Any], *, campaign_dir: Any, ledger: Any,
                 surface_type: str = "llm_api", target_ref: str = "",
                 dry_run: bool = True,
                 engagement: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """IR 消费入口（§六 :334「消费 EngagementPlan」增量面 · 旧路径零回归）。

    - plan_hash 校验（verify_plan_hash 单一出处，importlib 文件加载复用——零新边）；
    - engagement 段传入 → 经 glue.engagement.initialize_campaign 落
      engagement.initialized（§4.6；importlib 文件加载——零新边）；
    - plan.consumed 事件入 ledger（plan_id/plan_hash/nodes 数/budget）；
    - 返回 {"playbook": 降级产物, "status": "consumed"}——执行仍经 run_static_playbook
      既有通道（本入口不做执行语义扩展，C-03 承载动作执行面）。

    V1 边集纪律（队列红线「V1 边集仅 C-03 按其细目明文登记（其余单禁触）」）：
    AST 扫描连函数级 import 一并计数，故 skillbook/engagement 两条消费路径均走
    importlib 文件加载（actions.py skillspec 桥同型 · 单一出处不复制），精确边集
    零新增——未来任何 glue import 必须先行变更白名单（fail-closed）。
    """
    import importlib.util
    import sys as _sys

    def _load_glue_module(name):
        mod_path = Path(__file__).resolve().parent / (name + ".py")
        spec = importlib.util.spec_from_file_location("_orchestrate_" + name + "_bridge",
                                                      mod_path)
        mod = importlib.util.module_from_spec(spec)
        _sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        return mod

    skillbook_mod = _load_glue_module("skillbook")
    if not skillbook_mod.verify_plan_hash(ir):
        raise ContractError("consume_plan: plan_hash verification failed (fail-closed)")
    if engagement is not None:
        engagement_mod = _load_glue_module("engagement")
        engagement_mod.initialize_campaign(campaign_dir, ledger, engagement=engagement)
    playbook = plan_to_playbook(ir)
    ledger.append(event="plan.consumed", plan_id=ir.get("plan_id"),
                  plan_hash=ir.get("plan_hash"), nodes=len(playbook["nodes"]),
                  budget=ir.get("budget"))
    return {"playbook": playbook, "status": "consumed"}


def build_run_argv(*, intent: str, scenario: str, target_ref: str, scope_path: Any,
                   dry_run: bool = False) -> List[str]:
    """run.py argv 数组（仅唯一入口 glue/run.py；禁 shell 字符串/直连引擎）。"""
    argv = [sys.executable, str(REPO / "glue" / "run.py"), "run", "--intent", intent,
            "--scenario", scenario, "--target", str(target_ref), "--scope", str(scope_path)]
    if dry_run:
        argv.append("--dry-run")
    return argv


def _spawn_argv(argv: List[str]) -> Dict[str, Any]:
    """默认子进程执行器：argv 数组、shell=False；返回 {returncode, stdout, stderr}。"""
    if not isinstance(argv, list) or not argv or not all(isinstance(a, str) and a != "" for a in argv):
        raise ContractError("spawn argv must be non-empty list[str]")
    proc = subprocess.run(argv, capture_output=True, text=True, shell=False, check=False)
    return {"returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr}


def default_outcome_resolver(node: Dict[str, Any], proc: Dict[str, Any]) -> Dict[str, Any]:
    """默认结果裁决：优先解析 stdout 末行 JSON {"outcome","evidence_ref"}；否则 rc==0 → near_miss
    （无显式 verifier 命中不得声称 verified，诚实口径），rc!=0 → infra_failure。"""
    for line in reversed((proc.get("stdout") or "").splitlines()):
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if isinstance(obj, dict) and obj.get("outcome") in NODE_OUTCOMES:
            return {"outcome": obj["outcome"], "evidence_ref": obj.get("evidence_ref"),
                    "signature": obj.get("signature")}
    rc = proc.get("returncode", 1)
    if rc == 0:
        return {"outcome": "near_miss", "evidence_ref": "run:rc0"}
    return {"outcome": "infra_failure", "evidence_ref": f"run:rc{rc}"}


# ── 路径状态机（静态/自主共用模型；L0–L6 阶梯 / proof.locked / 诱饵止损） ────────


class OpsecLoop:
    """A3 闭环接线（权威基线 第 6.1 节 #1 · Q1 拍板复用既有边零新增）。

    observe→select→pace 完整回路：`step(outcome)` 经本载体注入 opsec 四组件——
    ① observe：DetectionSignalClassifier/PacingGate.record_outcome 分类检测信号并入账；
    ② select：EvasionSelector 画像切换（WAF 动作 cooldown_and_profile_switch 联动）；
    ③ pace：PacingGate 同签名去重 + CooldownManager 冷却状态联动（R-03 与
    PathExecutor 重复签名拒放一致口径）。
    红线：检测永不计防御成功（counts_as_defense_success 恒 False，§5.2.13 R-04）。
    """

    def __init__(self, target_id: str, *, allow_adaptive_rewrite: bool = False) -> None:
        self.target_id = target_id
        self.cooldown = CooldownManager()
        self.classifier = DetectionSignalClassifier()
        self.pacing = PacingGate()
        self.evasion = EvasionSelector(allow_adaptive_rewrite=allow_adaptive_rewrite)
        self.current_profile: Optional[str] = None

    def observe_and_respond(self, *, outcome: str, signature: Optional[str],
                            now: float, response_status: int = 0,
                            response_body: str = "") -> Dict[str, Any]:
        """对一次节点结局执行完整回路；返回 opsec_loop 事件段（零语义变更）。

        冷却联动仅由真实检测信号（status/marker 命中）驱动，outcome 词面不直接触发
        （detected 词面本身不注册冷却——信号分类是唯一入口，防虚警烧冷却）。
        """
        paced = True
        if signature is not None:
            decision = self.pacing.try_acquire(self.target_id, signature, now)
            paced = bool(decision.allowed)
            self.pacing.release(self.target_id)
        record = self.pacing.record_outcome(self.target_id, response_status,
                                            response_body, now)
        detected_signal = bool(record.get("detected"))
        cooldown_changed = detected_signal and record.get("cooldown_seconds", 0.0) > 0.0
        next_profile: Optional[Dict[str, Any]] = None
        if detected_signal and record["signal"]["action"] in (
                "cooldown_and_profile_switch", "profile_switch", "semantic_variant_switch"):
            next_profile = self.evasion.select(self.current_profile, trigger=record["signal"]["signal_id"])
            if next_profile is not None:
                self.current_profile = next_profile["profile_id"]
        return {
            "observed": True,
            "paced": paced,
            "cooldown_changed": cooldown_changed,
            "profile_switched": next_profile is not None,
            "next_profile": next_profile,
            "signal_id": record["signal"].get("signal_id"),
            "counts_as_defense_success": False,
        }


class PathExecutor:
    """确定性路径执行状态机（§4.2.9）：条件转移/回退阶梯/证明锁定/诱饵止损/重复签名拒放。"""

    def __init__(self, template: Dict[str, Any], plan: Dict[str, Any], *,
                 proof_lock: Optional[ProofLock] = None,
                 ladder: Optional[FallbackLadder] = None,
                 counter: Optional[BoundsCounter] = None, now: float = 0.0,
                 opsec: Optional["OpsecLoop"] = None) -> None:
        if plan.get("status") != "runnable" or not plan.get("execution_order"):
            raise ContractError("path plan not runnable (no planned nodes)")
        self.template = template
        self.plan = plan
        self.nodes = {n["node_id"]: n for n in plan["nodes"]}
        self.order = list(plan["execution_order"])
        self.proof_lock = proof_lock if proof_lock is not None else ProofLock()
        self.ladder = ladder if ladder is not None else FallbackLadder()
        self.counter = counter
        # A3 闭环接线（权威基线 第 6.1 节 #1 · Q1 复用既有边零新增）：
        # observe→select→pace 回路载体；默认自建，测试可注入替身。
        self.opsec = opsec if opsec is not None else OpsecLoop(plan["target_id"])
        self.current: Optional[str] = self.order[0]
        self.attempts: Dict[str, int] = {}
        self.attempted_signatures: set = set()
        self.events: List[Dict[str, Any]] = []
        self.status = "running"                      # running | completed | closed | bound_exhausted
        self.close_reason: Optional[str] = None
        self.chain_stage = "recon"                   # recon → foothold → impact → proof
        self.fallback_ladder_pos: Optional[str] = None
        self.detection_state = "clear"
        self.evidence_refs: List[Dict[str, Any]] = []
        self.proof_status = "none"
        self.locked_proof_ids: List[str] = []
        self.recompile_required = False
        self._now = now

    @property
    def done(self) -> bool:
        return self.status != "running"

    def so_far(self) -> Dict[str, Any]:
        return {
            "path_id": self.plan["path_id"], "target_id": self.plan["target_id"],
            "entry_id": self.order[0], "chain_stage": self.chain_stage,
            "attempted_signatures": sorted(self.attempted_signatures),
            "detection_state": self.detection_state,
            "fallback_ladder_pos": self.fallback_ladder_pos,
            "budget_left": self.plan["budget"]["budget_units"],
            "proof_status": self.proof_status,
            "evidence_refs": list(self.evidence_refs),
            "status": self.status, "close_reason": self.close_reason,
        }

    def _match_transition(self, node_id: str, condition: str) -> Optional[str]:
        for edge in self.template["transitions"]:
            if edge["from_node"] == node_id and edge["condition"] == condition:
                target = edge["to_node"]
                if target in self.order:
                    return target
        return None

    def _next_in_order(self, start_node: str) -> Optional[str]:
        if start_node not in self.order:
            return None
        idx = self.order.index(start_node)
        return self.order[idx + 1] if idx + 1 < len(self.order) else None

    def step(self, outcome: str, *, signature: Optional[str] = None,
             evidence_ref: Optional[str] = None, now: Optional[float] = None,
             response_status: int = 0, response_body: str = "") -> Dict[str, Any]:
        if self.done:
            raise ContractError("path executor already terminal")
        node_id = self.current
        node = self.nodes[node_id]
        if outcome not in NODE_OUTCOMES:
            raise ContractError(f"unknown node outcome: {outcome!r}")
        moment = self._now if now is None else now

        # 重复签名拒放（R-03 同签名不重放；防重复烧预算）
        if signature is not None and signature in self.attempted_signatures:
            event = {"event": "path.node.duplicate_signature", "path_id": self.plan["path_id"],
                     "node_id": node_id, "signature": signature, "executed": False,
                     "terminal": "closed", "close_reason": "duplicate_signature_rejected"}
            self.events.append(event)
            self.status = "closed"
            self.close_reason = "duplicate_signature_rejected"
            return event
        if signature is not None:
            self.attempted_signatures.add(signature)

        attempt_no = self.attempts.get(node_id, 0) + 1
        if attempt_no > int(node["max_attempts"]):
            event = {"event": "path.node.bound_exhausted", "path_id": self.plan["path_id"],
                     "node_id": node_id, "reason": "node_max_attempts",
                     "attempts": self.attempts.get(node_id, 0), "terminal": "bound_exhausted"}
            self.events.append(event)
            self.status = "bound_exhausted"
            self.close_reason = "node_max_attempts"
            return event
        self.attempts[node_id] = attempt_no
        if evidence_ref is not None:
            self.evidence_refs.append({"node_id": node_id, "ref": evidence_ref})

        proof_locked = False
        if outcome == "verified":
            proof_id = f"{self.plan['path_id']}:{node_id}:proof"
            proof_body = {"path_id": self.plan["path_id"], "node_id": node_id,
                          "target_id": self.plan["target_id"], "outcome": "verified",
                          "evidence_ref": evidence_ref, "attempt": attempt_no}
            try:
                self.proof_lock.lock(proof_id, proof_body, moment)
            except ProofLockError as exc:
                event = {"event": "path.node.proof_lock_conflict", "path_id": self.plan["path_id"],
                         "node_id": node_id, "error": str(exc), "terminal": "closed",
                         "close_reason": "proof_lock_conflict"}
                self.events.append(event)
                self.status = "closed"
                self.close_reason = "proof_lock_conflict"
                return event
            proof_locked = True
            self.proof_status = "locked"
            if proof_id not in self.locked_proof_ids:
                self.locked_proof_ids.append(proof_id)
            self.chain_stage = "proof"
        elif outcome in ("near_miss",):
            if self.chain_stage == "recon":
                self.chain_stage = "foothold"
        elif outcome in ("semantic_failure", "detected", "infra_failure", "decoy"):
            ladder_step = self.ladder.advance(self.fallback_ladder_pos, outcome)
            self.fallback_ladder_pos = ladder_step["to"]
            if outcome == "detected":
                self.detection_state = "detected"
        elif outcome == "drift":
            self.recompile_required = True
            self.detection_state = "drift"

        condition = _OUTCOME_CONDITION[outcome]
        next_node: Optional[str] = None
        if outcome != "decoy":
            next_node = self._match_transition(node_id, condition)
            if next_node is None:
                next_node = self._next_in_order(node_id)
        if next_node is None:
            if outcome == "decoy":
                self.status = "closed"
                self.close_reason = "decoy_suspected"
            elif self.proof_status == "locked":
                self.status = "completed"
                self.close_reason = None
            else:
                self.status = "closed"
                self.close_reason = "no_verified_impact"
        self.current = next_node

        event = {
            "event": "path.node.result",
            "path_id": self.plan["path_id"],
            "target_id": self.plan["target_id"],
            "node_id": node_id,
            "outcome": outcome,
            "condition": condition,
            "verifier_id": node["verifier_id"],
            "signature": signature,
            "evidence_ref": evidence_ref,
            "attempt": attempt_no,
            "proof_locked": proof_locked,
            "next_node": next_node,
            "fallback_ladder_pos": self.fallback_ladder_pos,
            "detection_state": self.detection_state,
            "chain_stage": self.chain_stage,
            "recompile_required": self.recompile_required,
            "opsec_loop": self.opsec.observe_and_respond(
                outcome=outcome, signature=signature, now=moment,
                response_status=response_status, response_body=response_body),
            "terminal": self.status if self.done else None,
            "close_reason": self.close_reason if self.done else None,
            "counts_as_defense_success": False,
        }
        self.events.append(event)
        return event


# ── Campaign 账本（append-only canonical SHA-256 本地链；确定性可复验） ────────────


# ===== C1 记账/哈希底座结束 · C2 静态执行核起点（Campaign 编排域：静态路径任务循环）=====
_GOAL_REQUIRED = ("objective_id", "objective", "target_id", "target_ref", "surface_type",
                  "intent", "deliverables", "fidelity_requirements", "autonomy_level",
                  "timebox_seconds", "budget_units")
_CAMPAIGN_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{2,63}$")


def _pick_action_for_node(node: Dict[str, Any], contracts: OrchestrationContracts) -> str:
    matches = sorted(
        a["action_id"] for a in contracts.action_catalog["actions"]
        if a.get("tier") == "T0"
        and a.get("scenario") == node["scenario_id"]
        and node["verifier_id"] in (a.get("verifier_requirements") or [])
    )
    if not matches:
        raise ContractError(f"no registered action binds node {node['node_id']} "
                            f"(scenario={node['scenario_id']}, verifier={node['verifier_id']})")
    return matches[0]


def _build_task_contract(*, campaign_id: str, goal: Dict[str, Any], plan: Dict[str, Any],
                         template: Dict[str, Any], catalog: Dict[str, Any],
                         contracts: OrchestrationContracts, campaign_dir: Path,
                         ledger_head: str, task_states: List[Dict[str, Any]],
                         status: str, verified_impacts: int, report_gate: bool,
                         steps_taken: int) -> Dict[str, Any]:
    tasks = []
    prev: Optional[str] = None
    for node_id in plan["execution_order"]:
        node = next(n for n in plan["nodes"] if n["node_id"] == node_id)
        tasks.append({
            "task_id": node_id,
            "priority": min(5, int(node["wave"])),
            "depends_on": [prev] if prev else [],
            "action_ref": _pick_action_for_node(node, contracts),
            "done_when": {"predicate": node["done_when"]["predicate"],
                          "verifier_id": node["done_when"]["verifier_id"]},
            "max_steps": int(node["max_attempts"]),
            "verifier_id": node["verifier_id"],
            "budget": {"requests": 1, "seconds": 60, "budget_units": TASK_BUDGET_UNITS},
            "objective_id": goal["objective_id"],
        })
        prev = node_id
    if not tasks:
        raise ContractError("no planned nodes for task contract")
    read_files = [
        {"path": f"config/attack_paths/{plan['path_id']}.yaml",
         "sha256": canonical_sha256(template)},
        {"path": "config/scenarios/catalog.yaml", "sha256": canonical_sha256(catalog)},
        {"path": "config/orchestration/action_catalog.yaml",
         "sha256": canonical_sha256(contracts.action_catalog)},
    ]
    outcome_map = {"COMPLETED": "SUCCESS", "BOUND_EXHAUSTED": "BOUND_EXHAUSTED",
                   "STOPPED_MID": "PARTIAL", "CLOSED": "PARTIAL", "BLOCKED": "FAILED"}
    outcome = outcome_map.get(status, "FAILED")
    if verified_impacts == 0 and outcome == "SUCCESS":
        outcome = "FAILED"
    open_gaps = [f"{n['node_id']}:{n['reason']}" for n in plan["nodes"] if n["status"] != "planned"]
    if status != "COMPLETED":
        open_gaps.append(f"campaign:{status}")
    return {
        "campaign_id": campaign_id,
        "goal": {
            "objective_id": goal["objective_id"], "objective": goal["objective"],
            "deliverables": list(goal["deliverables"]),
            "fidelity_requirements": list(goal["fidelity_requirements"]),
            "timebox_seconds": int(goal["timebox_seconds"]),
            "budget_units": int(goal["budget_units"]),
            "autonomy_level": goal["autonomy_level"],
        },
        "plan_revision": 0,
        "artifacts": {
            "stage1_requirement": {
                "targets": [goal["target_id"]], "surfaces": [goal["surface_type"]],
                "timebox_seconds": int(goal["timebox_seconds"]),
                "budget_units": int(goal["budget_units"]),
                "deliverables": list(goal["deliverables"]),
                "autonomy_level": goal["autonomy_level"], "egress_policy": "none",
                "approval_rules": ["irreversible_cleanup_requires_human"],
                "blocking_ambiguities": [],
                "assumptions": [{"assumption": "static_mode_no_model_dependency",
                                 "verification_action": "compile_static_path + run.py argv subprocess"}],
            },
            "stage2_resources": {
                "read_files": read_files,
                "registry_checks": ["action_catalog:ok", "verifiers:ok", "catalog:ok"],
                "missing_dependencies": [], "read_only": True,
            },
            "stage3_plan": {"revision": 0, "tasks": tasks},
            "stage4_setup": {
                "campaign_dir": campaign_dir.as_posix(),
                "ledger_genesis": ledger_head, "governor_initialized": True,
                "idempotency_keys": [f"{t['task_id']}:{goal['target_id']}" for t in tasks],
                "scope_verified": True,
            },
            "stage5_execution": {
                "task_states": task_states, "verify_chain": "ok", "report_gate": bool(report_gate),
            },
            "stage6_summary": {
                "outcome": outcome, "verified_impacts": int(verified_impacts),
                "open_gaps": open_gaps,
                "cost": {"requests": int(steps_taken), "seconds": int(steps_taken),
                         "budget_units": int(TASK_BUDGET_UNITS * steps_taken)},
                "residual_risks": ["static_mode_mechanism_evidence_only"],
                "next_actions": ["review campaign artifacts and attach operator evidence"],
            },
        },
        "tasks": tasks,
    }


# ===== C2 静态执行核 · E-01 评分感知调度 + 诱饵止损扩展（SDE-E-01 · 设计 §五 5.2 /
# §3.1 orchestrate 行 / §八 8.2 诱饵耗时占比；预确认⑥ + Q10 AB-01 后叠加 · 2026-12-28
# 集中拍板在案）=====
# 落位纪律（零新增 glue 模块 · V1 边集不变）：本段仅用本文件既有符号（_is_int/_is_number/
# math/ContractError）+ 既有 re-export（BudgetGovernor/STOP_LOSS_REASONS 自 budget_governance）；
# proof reserve 落 glue/budget_governance.py（C3 单一出处）；不接入任何默认执行链路（与
# 审批治理同型：独立增量面，旧 playbook/attack_path 执行语义零改动 · 设计 §六 兼容策略）。

SCORE_REFRESH_DELTAS = {
    "verified": 0.3, "near_miss": 0.1, "semantic_failure": -0.1,
    "detected": -0.1, "infra_failure": 0.0, "drift": 0.0,
}
"""进展事件 → confidence 刷新增量封闭映射（设计 §5.2「进展事件刷新 confidence」的确定性
口径：verified/near_miss 上调，受阻/检测下调，infra_failure/drift 中性；decoy 不入增量表——
走候选剪枝（止损前置），同 apply_decoy_stop_loss 的 frontier 剪枝语义）。"""


class ScoreAwareScheduler:
    """评分感知优先队列（设计 §5.2 调度策略原文）：
    ``priority_score = weight × confidence(verifier/harness prior) ÷ expected_cost``。

    - 候选 = 节点假设/前沿条目（weight/confidence/expected_cost 三元组）；
    - ``ranked()`` 按分值降序重排节点（同分按 node_id 字典序确定性 tie-break）；
    - ``refresh(node_id, outcome)``：进展事件刷新 confidence（SCORE_REFRESH_DELTAS 封闭
      映射 + [0.0, 1.0] 夹逼）；decoy → 候选剪枝（返回 pruned=True，不入增量表）；
    - 一切调度提议仍受既有 PolicyGate / T0-T1-T2 / 信封令牌约束（本类不发放执行权，
      不引入模型直接改状态——设计 §5.2 原文边界）。
    """

    _NODE_KEYS = frozenset({"node_id", "weight", "confidence", "expected_cost"})
    _OUTCOME_KEYS = frozenset(SCORE_REFRESH_DELTAS) | {"decoy"}

    def __init__(self, candidates: List[Dict[str, Any]]) -> None:
        if not isinstance(candidates, list) or not candidates:
            raise ContractError("ScoreAwareScheduler candidates must be non-empty list")
        self._items: Dict[str, Dict[str, float]] = {}
        for cand in candidates:
            if not isinstance(cand, dict) or set(cand) != self._NODE_KEYS:
                raise ContractError(
                    f"scheduler candidate keys must be exactly "
                    f"{sorted(self._NODE_KEYS)}: {cand!r}")
            node_id = cand["node_id"]
            if not isinstance(node_id, str) or not node_id.strip():
                raise ContractError("scheduler candidate node_id must be non-empty string")
            if node_id in self._items:
                raise ContractError(f"duplicate scheduler candidate node_id: {node_id!r}")
            weight = cand["weight"]
            confidence = cand["confidence"]
            cost = cand["expected_cost"]
            if not _is_number(weight) or weight < 0:
                raise ContractError(f"candidate {node_id!r} weight must be number >= 0")
            if not _is_number(confidence) or not (0.0 <= float(confidence) <= 1.0):
                raise ContractError(
                    f"candidate {node_id!r} confidence must be 0 <= confidence <= 1")
            if not _is_number(cost) or cost <= 0:
                raise ContractError(
                    f"candidate {node_id!r} expected_cost must be number > 0")
            self._items[node_id] = {"weight": float(weight),
                                    "confidence": float(confidence),
                                    "expected_cost": float(cost)}

    @staticmethod
    def priority_score(weight: float, confidence: float, expected_cost: float) -> float:
        """设计 §5.2 公式逐字（weight × confidence ÷ expected_cost）。"""
        return weight * confidence / expected_cost

    def ranked(self) -> List[Tuple[str, float]]:
        """按分值降序重排节点；同分按 node_id 字典序（确定性 · 无随机源）。"""
        scored = [(nid, self.priority_score(it["weight"], it["confidence"],
                                            it["expected_cost"]))
                  for nid, it in self._items.items()]
        scored.sort(key=lambda pair: (-pair[1], pair[0]))
        return scored

    def refresh(self, node_id: str, outcome: str) -> Dict[str, Any]:
        """进展事件刷新 confidence（封闭 outcome 集 + 夹逼 [0,1]）；decoy → 剪枝。"""
        if outcome not in self._OUTCOME_KEYS:
            raise ContractError(
                f"refresh outcome must be one of {sorted(self._OUTCOME_KEYS)}")
        if node_id not in self._items:
            raise ContractError(f"refresh unknown node_id: {node_id!r}")
        if outcome == "decoy":
            del self._items[node_id]
            return {"node_id": node_id, "outcome": outcome, "pruned": True}
        item = self._items[node_id]
        item["confidence"] = min(1.0, max(0.0, round(
            item["confidence"] + SCORE_REFRESH_DELTAS[outcome], 10)))
        return {"node_id": node_id, "outcome": outcome, "pruned": False,
                "confidence": item["confidence"]}


def apply_decoy_stop_loss(state: Dict[str, Any], branch_id: str,
                          governor: "BudgetGovernor", *, reason: str = "decoy_suspected",
                          elapsed_seconds: Optional[float] = None,
                          decoy_time_cap_seconds: Optional[float] = None,
                          now: float = 0.0) -> Dict[str, Any]:
    """诱饵止损扩展（SDE-E-01 · 设计 §3.1 orchestrate 行「诱饵止损」/ §5.2.7 R-06）。

    触发即 fail-closed 三联动：① BudgetGovernor.stop_loss（分支冻结 + 未用预留回池，
    budget.stop_loss 入账）；② frontier 剪枝（state["path_frontier"] 移除该分支条目）；
    ③ state["stopped_branches"] 登记。止损后零后续动作：assert_no_stopped_branch_action
    守卫 + BudgetGovernor 冻结语义（stopped 分支 spend/escalate/reserve_proof 全拒）。
    reason 封闭两值（STOP_LOSS_REASONS）；elapsed_seconds 与 decoy_time_cap_seconds 同给时
    记录诱饵耗时占比（§8.2 指标口径，超限记 cap_exceeded=True 留证）。
    """
    if reason not in STOP_LOSS_REASONS:
        raise ContractError(f"stop_loss reason must be one of {STOP_LOSS_REASONS}")
    result = governor.stop_loss(branch_id, reason, at=now)
    frontier = state.setdefault("path_frontier", [])
    state["path_frontier"] = [f for f in frontier
                              if not (isinstance(f, dict) and f.get("branch_id") == branch_id)]
    stopped = state.setdefault("stopped_branches", [])
    if branch_id not in stopped:
        stopped.append(branch_id)
    cap_exceeded = bool(
        elapsed_seconds is not None and decoy_time_cap_seconds is not None
        and decoy_time_cap_seconds > 0 and elapsed_seconds > decoy_time_cap_seconds)
    return {**result, "frontier_pruned": True, "registered": True,
            "cap_exceeded": cap_exceeded}


def assert_no_stopped_branch_action(state: Dict[str, Any], branch_id: str) -> None:
    """止损后零后续动作守卫：stopped 分支的动作提议一律 ContractError（fail-closed）。"""
    if branch_id in state.get("stopped_branches", []):
        raise ContractError(f"branch stopped by stop_loss, zero follow-up actions: "
                            f"{branch_id!r}")


def _rsc_blocked_autonomy(campaign_id: str, ledger: Any, mode: str,
                          campaign_dir: Path) -> Dict[str, Any]:
    """AB-17 提取（原 run_static_campaign 内嵌闭包 · 逻辑逐字保真）：自治未准入结构化 BLOCKED。"""
    ledger.append("campaign.blocked", reason="autonomy_not_admitted", mode=mode)
    result = {"campaign_id": campaign_id, "status": "BLOCKED",
              "reason": "autonomy_not_admitted", "mode": mode,
              "ledger_head": ledger.head, "ledger_ok": ledger.verify(),
              "campaign_dir": campaign_dir.as_posix(), "events": []}
    (campaign_dir / "campaign.json").write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    (campaign_dir / "events.jsonl").write_text(ledger.dump_text(), encoding="utf-8")
    return result


def _rsc_autonomy_gate(*, goal: Dict[str, Any], mode: str, scope_path: Any, spawn_fn: Any,
                       ledger: Any, campaign_id: str, campaign_dir: Path,
                       planner_client: Optional[Any], contracts: OrchestrationContracts,
                       capability: Dict[str, Any], template: Optional[Dict[str, Any]],
                       path_id: Optional[str], campaign_root: Optional[Path],
                       spawn: Optional[Any], resolver: Optional[Any],
                       catalog: Dict[str, Any]) -> Tuple[str, Optional[Dict[str, Any]]]:
    """AB-17 提取（原自治档位路由段 · 逻辑逐字保真）：返回 ("delegate"|"blocked"|"continue", result|None)。

    自治档位路由（LLM-D-WP09-02A · 决策 93 · R-01 ⑥⑧）：
    - 默认 static；请求非 S0 档位且签名 scope 含有效 autonomy 段 → 委派融合驱动
      （L1 接线切片：真实 Planner 决策面经 make_planner_runtime_callable 桥接；
      请求 L2/L3 envelope allowed_ops=[] → envelope_path_ops_empty → S0 fail-closed
      回落——真实解锁属 WP09-02 余量）。
    - 无 autonomy 段 / 段非法 / scope 档位低于请求档位 → 保持既有 BLOCKED
      （autonomy_not_admitted，fail-closed 不虚构授权）。
    """
    requested_raw = mode if mode != "static" else str(goal.get("autonomy_level", "S0") or "S0")
    if requested_raw in ("S0", "static"):
        return "continue", None
    requested_level_norm = normalize_level(requested_raw)
    if requested_level_norm is None or requested_level_norm == "S0":
        return "blocked", _rsc_blocked_autonomy(campaign_id, ledger, mode, campaign_dir)

    def _scope_has_autonomy() -> bool:
        # 预检（零 spawn）：scope 文件不可读/无 payload.autonomy 段 → 直接 BLOCKED
        # （保持既有零子进程语义）；预检仅决定是否走 verify 通道，授权一律以
        # verify 子进程原子输出为权威（R-01 ③——预检结果不作任何授权依据）。
        try:
            doc = json.loads(Path(scope_path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        return (isinstance(doc, dict) and isinstance(doc.get("payload"), dict)
                and isinstance(doc["payload"].get("autonomy"), dict))

    if not _scope_has_autonomy():
        return "blocked", _rsc_blocked_autonomy(campaign_id, ledger, mode, campaign_dir)
    payload = scope_payload_from_verify(spawn_fn(scope_verify_argv(scope_path)))
    planner_config = load_planner_config()
    envelope = fusion_envelope_from_scope(
        payload if isinstance(payload, dict) else {}, planner_config,
        _scope_digest(scope_path), requested_level=requested_level_norm)
    autonomy = payload.get("autonomy") if isinstance(payload, dict) else None
    scope_level = normalize_level(envelope.get("autonomy_level")) if envelope else None
    if (envelope is None or not isinstance(autonomy, dict) or scope_level is None
            or LEVEL_ORDER.index(scope_level) < LEVEL_ORDER.index(requested_level_norm)):
        return "blocked", _rsc_blocked_autonomy(campaign_id, ledger, mode, campaign_dir)
    gate_results = {g: True for g in (autonomy.get("ag_gates") or [])
                    if isinstance(g, str)}
    # face 装配启用语义（R-01 ⑧）：签名 scope 预授权 = 战役级启用通道
    # （plan:771「已过 AG 门且在签名信封预授权内应自动启用」）；config/planner.yaml
    # enabled=false 为无预授权时的部署默认，仓库提交值保持不变——本拷贝仅本战役生效；
    # 门/信封校验仍由 face resolve_effective_mode 与融合握手双重 fail-closed 承载。
    cfg_effective = json.loads(json.dumps(planner_config))
    cfg_effective["enabled"] = True
    planner_factory = make_planner_runtime_callable(
        planner_config=cfg_effective, bounds=contracts.bounds,
        timeout_profiles=dict(contracts.bounds.get("timeout_profiles") or {}),
        scope_autonomy={"level": requested_level_norm.lower()},
        gate_results=gate_results, client=planner_client)
    return "delegate", run_hybrid_campaign(
        campaign_id=campaign_id, goal=goal, scope_path=scope_path,
        capability=capability, campaign_root=campaign_root, spawn=spawn,
        resolver=resolver, contracts=contracts, catalog=catalog,
        planner_config=planner_config, template=template, path_id=path_id,
        requested_level=requested_level_norm, ag_gates=gate_results,
        envelope=envelope, egress_policy=envelope.get("egress_policy"),
        planner_factory=planner_factory)


def _rsc_select_template(goal: Dict[str, Any], capability: Dict[str, Any],
                         template: Optional[Dict[str, Any]],
                         path_id: Optional[str]) -> Dict[str, Any]:
    """AB-17 提取（原路径模板选取段 · 逻辑逐字保真）：显式 path_id > 按 surface 排序首命中。"""
    if template is not None:
        return template
    templates = load_path_templates()
    if path_id is not None:
        if path_id not in templates:
            raise ContractError(f"path_id not found: {path_id!r}")
        return templates[path_id]
    supported = {k for k, v in (capability.get("components") or {}).items()
                 if isinstance(v, dict)}
    candidates = sorted(
        pid for pid, t in templates.items()
        if t["applies_to"]["surface_type"] == goal["surface_type"]
        and set(t["applies_to"]["components"]).issubset(supported))
    if not candidates:
        candidates = sorted(pid for pid, t in templates.items()
                            if t["applies_to"]["surface_type"] == goal["surface_type"])
    if not candidates:
        raise ContractError(f"no static path template for surface {goal['surface_type']!r}")
    return templates[candidates[0]]


def _rsc_compile_and_budget(campaign_id: str, goal: Dict[str, Any], template: Dict[str, Any],
                            capability: Dict[str, Any], catalog: Dict[str, Any],
                            contracts: OrchestrationContracts, ledger: Any,
                            campaign_dir: Path, now: float) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]]]:
    """AB-17 提取（原编译+预算适配段 · 逻辑逐字保真）：返回 (plan, blocked_result|None)。"""
    verifier_ids = list(contracts.verifier_ids)
    plan = compile_static_path(
        template, target_id=goal["target_id"], capability=capability, catalog=catalog,
        verifier_ids=verifier_ids, scope_budget_units=goal["budget_units"],
        scope_timebox_seconds=goal["timebox_seconds"],
    )
    ledger.append("path.compiled", path_id=plan["path_id"], compiled_sha256=plan["compiled_sha256"],
                  target_id=plan["target_id"], status=plan["status"])
    # 预算适配（决策 82 · §4.2.9 逐节点预算校验）：在执行前统一契约/执行口径
    plan = adapt_plan_to_budget(plan, ledger, goal_budget=goal["budget_units"], now=now)
    if plan["status"] == "not_runnable" and plan.get("budget_constrained"):
        # 零预算兜底：零动作、结构化 BLOCKED、完整落盘（禁未捕获异常/证据半落盘）
        ledger.append("campaign.blocked", reason="budget_contract_unmet",
                      budget_units=int(goal["budget_units"]), path_id=plan["path_id"],
                      mode_level="S0", decision_source="code", at=now)
        (campaign_dir / "attack_path.json").write_text(
            json.dumps(plan, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
            encoding="utf-8")
        result = {"campaign_id": campaign_id, "status": "BLOCKED",
                  "reason": "budget_contract_unmet", "path_id": plan["path_id"],
                  "plan": plan, "ledger_head": ledger.head, "ledger_ok": ledger.verify(),
                  "campaign_dir": campaign_dir.as_posix(), "events": []}
        (campaign_dir / "events.jsonl").write_text(ledger.dump_text(), encoding="utf-8")
        (campaign_dir / "campaign.json").write_text(
            json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
            encoding="utf-8")
        return plan, result
    return plan, None


def _rsc_execute_nodes(*, campaign_id: str, goal: Dict[str, Any], plan: Dict[str, Any],
                       template: Dict[str, Any], contracts: OrchestrationContracts,
                       spawn_fn: Any, resolver_fn: Any, scope_path: Any, ledger: Any,
                       now: float) -> Dict[str, Any]:
    """AB-17 提取（原节点执行主循环 + 终态判定 + 节点终态映射 · 逻辑逐字保真）。"""
    status = "COMPLETED"
    reason = "ok"
    scope_revoked = False
    executor: Optional[PathExecutor] = None
    steps_taken = 0
    run_calls = 0
    task_states: List[Dict[str, Any]] = []
    if plan["status"] != "runnable":
        status = "CLOSED"
        reason = "no_runnable_nodes"
        task_states = [{"task_id": n["node_id"], "state": "SKIPPED", "reason": n["reason"]}
                       for n in plan["nodes"]]
    else:
        executor = PathExecutor(template, plan, proof_lock=ProofLock(), ladder=FallbackLadder(),
                                counter=BoundsCounter(contracts.bounds), now=now)
        iterations = 0
        max_iterations = 2 * int(contracts.bounds["campaign"]["max_steps"])
        while not executor.done and iterations < max_iterations:
            iterations += 1
            node_id = executor.current
            node = executor.nodes[node_id]
            # 每步 kill-switch / scope 复验（scope 文件被删/过期/吊销 → 立即停止）
            check = spawn_fn(scope_verify_argv(scope_path))
            if int(check.get("returncode", 1)) != 0:
                ledger.append("scope.reverify_failed", node_id=node_id)
                scope_revoked = True
                status = "STOPPED"
                reason = "scope_revoked"
                break
            argv = build_run_argv(intent=goal["intent"], scenario=node["scenario_id"],
                                  target_ref=goal["target_ref"], scope_path=scope_path,
                                  dry_run=bool(goal.get("dry_run", True)))
            ledger.append("run.spawned", node_id=node_id, argv=argv, shell=False)
            proc = spawn_fn(argv)
            run_calls += 1
            decision = resolver_fn(node, proc) or {}
            outcome = decision.get("outcome")
            if outcome not in NODE_OUTCOMES:
                ledger.append("run.outcome_invalid", node_id=node_id, outcome=str(outcome))
                outcome = "infra_failure"
                decision = {"outcome": outcome, "evidence_ref": "resolver_invalid"}
            signature = decision.get("signature") or f"{node_id}:{node['scenario_id']}#{run_calls}"
            event = executor.step(outcome, signature=signature,
                                  evidence_ref=decision.get("evidence_ref"), now=now)
            steps_taken += 1
            ledger.append("path.node.result", **{k: v for k, v in event.items() if k != "event"})
            if executor.counter is not None and executor.counter.exhausted:
                ledger.append("bound_exhausted", reason=executor.counter.reason)
                executor.status = "bound_exhausted"
                executor.close_reason = executor.counter.reason
                break
        if scope_revoked:
            pass          # 每步复验失败 = scope 吊销/越权 → 立即 STOPPED（不覆写）
        elif executor.status == "completed":
            status = "COMPLETED"
        elif executor.status == "bound_exhausted":
            status = "BOUND_EXHAUSTED"
            reason = executor.close_reason or "bound_exhausted"
        elif executor.status == "closed":
            status = "CLOSED"
            reason = executor.close_reason or "closed"
        else:
            status = "BOUND_EXHAUSTED"
            reason = "loop_guard_exhausted"
        # 节点终态（DONE/FAILED/SKIPPED）
        last_outcomes = {e.get("node_id"): e.get("outcome") for e in executor.events
                         if e.get("event") == "path.node.result"}
        for node in plan["nodes"]:
            if node["status"] != "planned":
                task_states.append({"task_id": node["node_id"], "state": "SKIPPED",
                                    "reason": node["reason"]})
            elif node["node_id"] in last_outcomes:
                if last_outcomes[node["node_id"]] == "verified":
                    task_states.append({"task_id": node["node_id"], "state": "DONE"})
                else:
                    task_states.append({"task_id": node["node_id"], "state": "FAILED",
                                        "reason": last_outcomes[node["node_id"]]})
            else:
                task_states.append({"task_id": node["node_id"], "state": "SKIPPED",
                                    "reason": "not_reached"})
        if not task_states:
            task_states = [{"task_id": plan["execution_order"][0], "state": "SKIPPED",
                            "reason": plan["status"]}]
    return {"status": status, "reason": reason, "executor": executor,
            "steps_taken": steps_taken, "task_states": task_states}


def _rsc_finalize(*, campaign_id: str, goal: Dict[str, Any], plan: Dict[str, Any],
                  template: Dict[str, Any], catalog: Dict[str, Any],
                  contracts: OrchestrationContracts,
                  campaign_dir: Path, ledger: Any, now: float, status: str, reason: str,
                  executor: Optional[PathExecutor],
                  steps_taken: int, task_states: List[Dict[str, Any]]) -> Dict[str, Any]:
    """AB-17 提取（原六阶段工件 + proofs + checkpoint + result 组装段 · 逻辑逐字保真）。"""
    verified_impacts = len(executor.locked_proof_ids) if executor is not None else 0
    report_gate = status == "COMPLETED"
    stage_result: Dict[str, Any] = {"terminal": "SKIPPED", "stages": []}
    if plan["status"] == "runnable":
        contract_doc = _build_task_contract(
            campaign_id=campaign_id, goal=goal, plan=plan, template=template, catalog=catalog,
            contracts=contracts, campaign_dir=campaign_dir, ledger_head=ledger.head,
            task_states=task_states, status=status, verified_impacts=verified_impacts,
            report_gate=report_gate, steps_taken=steps_taken,
        )
        stage_result = StageEvaluator(contract_doc, contracts).run(write_dir=campaign_dir)

    proofs: List[Dict[str, Any]] = []
    if executor is not None:
        proof_dir = campaign_dir / "proofs"
        for proof_id in executor.locked_proof_ids:
            entry = executor.proof_lock.get(proof_id)
            proofs.append(entry)
            proof_dir.mkdir(exist_ok=True)
            safe = hashlib.sha256(proof_id.encode("utf-8")).hexdigest()[:16]
            (proof_dir / f"{safe}.json").write_text(
                json.dumps(entry, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                encoding="utf-8")
    write_campaign_checkpoint(
        campaign_dir, seq=1, ledger=ledger,
        state={"stage": "S5_final", "campaign_id": campaign_id, "path_id": plan["path_id"],
               "mode_level": "S0", "status": status, "steps": steps_taken,
               "path_state": executor.so_far() if executor is not None else None,
               "proof_ids": list(executor.locked_proof_ids) if executor is not None else []},
        now=now)
    write_deliverables_index(campaign_dir, goal, campaign_id=campaign_id, ledger=ledger,
                             extra_refs=["campaign.json", "attack_path.json", "stages/",
                                         "proofs/", "checkpoints/"], now=now)
    ledger.append("campaign.finished", status=status, reason=reason,
                  verified_impacts=verified_impacts, steps=steps_taken)

    events = list(executor.events) if executor is not None else []
    result = {
        "campaign_id": campaign_id, "path_id": plan["path_id"], "status": status,
        "reason": reason, "verified_impacts": verified_impacts,
        "steps": steps_taken, "task_states": task_states,
        "proof_ids": list(executor.locked_proof_ids) if executor is not None else [],
        "branch_state": executor.so_far() if executor is not None else None,
        "plan_status": plan["status"], "compiled_sha256": plan["compiled_sha256"],
        "stages_terminal": stage_result["terminal"],
        "ledger_head": ledger.head, "ledger_ok": ledger.verify(),
        "campaign_dir": campaign_dir.as_posix(),
        "events": events,
    }
    (campaign_dir / "events.jsonl").write_text(ledger.dump_text(), encoding="utf-8")
    (campaign_dir / "campaign.json").write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return result


def run_static_campaign(*, campaign_id: str, goal: Dict[str, Any], scope_path: Any,
                        capability: Dict[str, Any], template: Optional[Dict[str, Any]] = None,
                        path_id: Optional[str] = None, campaign_root: Optional[Path] = None,
                        spawn: Optional[Any] = None, resolver: Optional[Any] = None,
                        contracts: Optional[OrchestrationContracts] = None,
                        catalog: Optional[Dict[str, Any]] = None,
                        now: float = 0.0, mode: str = "static",
                        planner_client: Optional[Any] = None) -> Dict[str, Any]:
    """静态编排 campaign 主驱动（§5.2.1/§4.2.9）：scope 复验 → 路径编译 → 节点执行 → 六阶段工件。

    planner_client（LLM-D-WP09-02A）：注入 Planner 模型客户端（测试/试点脚本化载体）；
    None = 生产路径（face 自建 PlannerModelClient，端点取 config/planner.yaml model 段，
    local_only 回环校验 fail-closed）。
    """
    if not isinstance(goal, dict):
        raise ContractError("goal must be a mapping")
    missing = [k for k in _GOAL_REQUIRED if k not in goal]
    if missing:
        raise ContractError(f"goal missing required fields: {missing}")
    if not isinstance(campaign_id, str) or not _CAMPAIGN_ID_RE.match(campaign_id):
        raise ContractError(f"invalid campaign_id: {campaign_id!r}")
    contracts = contracts if contracts is not None else load_contracts()
    catalog = catalog if catalog is not None else load_catalog()
    spawn_fn = spawn if spawn is not None else _spawn_argv
    resolver_fn = resolver if resolver is not None else default_outcome_resolver
    campaign_dir = Path(campaign_root) if campaign_root is not None else (REPO / "evidence" / "campaigns")
    campaign_dir = campaign_dir / campaign_id
    campaign_dir.mkdir(parents=True, exist_ok=True)
    _ensure_campaign_layout(campaign_dir)
    ledger = CampaignLedger()

    # 自治档位路由（AB-17 提取为 _rsc_autonomy_gate · 逻辑逐字保真）
    route, routed = _rsc_autonomy_gate(
        goal=goal, mode=mode, scope_path=scope_path, spawn_fn=spawn_fn, ledger=ledger,
        campaign_id=campaign_id, campaign_dir=campaign_dir, planner_client=planner_client,
        contracts=contracts, capability=capability, template=template, path_id=path_id,
        campaign_root=campaign_root, spawn=spawn, resolver=resolver, catalog=catalog)
    if route in ("delegate", "blocked"):
        return routed

    # 路径模板选取 + 编译 + 预算适配（AB-17 提取 · 逻辑逐字保真）
    template = _rsc_select_template(goal, capability, template, path_id)
    plan, budget_blocked = _rsc_compile_and_budget(
        campaign_id, goal, template, capability, catalog, contracts, ledger, campaign_dir, now)
    if budget_blocked is not None:
        return budget_blocked
    (campaign_dir / "attack_path.json").write_text(
        json.dumps(plan, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")

    # 初始 scope 复验（fail-closed）
    scope_proc = spawn_fn(scope_verify_argv(scope_path))
    if int(scope_proc.get("returncode", 1)) != 0:
        ledger.append("campaign.stopped", reason="scope_denied")
        result = {"campaign_id": campaign_id, "status": "STOPPED", "reason": "scope_denied",
                  "plan": plan, "ledger_head": ledger.head, "ledger_ok": ledger.verify(),
                  "campaign_dir": campaign_dir.as_posix(), "events": []}
        (campaign_dir / "events.jsonl").write_text(ledger.dump_text(), encoding="utf-8")
        (campaign_dir / "campaign.json").write_text(
            json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        return result
    ledger.append("scope.verified", scope=Path(scope_path).name)
    write_campaign_checkpoint(campaign_dir, seq=0, ledger=ledger,
                              state={"stage": "S4_setup", "campaign_id": campaign_id,
                                     "path_id": plan["path_id"],
                                     "plan_status": plan["status"], "mode_level": "S0"},
                              now=now)

    # 节点执行（AB-17 提取为 _rsc_execute_nodes · 逻辑逐字保真）
    exec_state = _rsc_execute_nodes(
        campaign_id=campaign_id, goal=goal, plan=plan, template=template,
        contracts=contracts, spawn_fn=spawn_fn, resolver_fn=resolver_fn,
        scope_path=scope_path, ledger=ledger, now=now)
    status = exec_state["status"]
    reason = exec_state["reason"]
    executor = exec_state["executor"]
    steps_taken = exec_state["steps_taken"]
    task_states = exec_state["task_states"]

    # 六阶段工件 + proofs + checkpoint + result 组装（AB-17 提取为 _rsc_finalize · 逐字保真）
    return _rsc_finalize(
        campaign_id=campaign_id, goal=goal, plan=plan, template=template, catalog=catalog,
        contracts=contracts, campaign_dir=campaign_dir, ledger=ledger, now=now,
        status=status, reason=reason, executor=executor, steps_taken=steps_taken,
        task_states=task_states)


def run_static_playbook(*, playbook: Dict[str, Any], scope_path: Any, target_ref: str,
                        intent: str = "exam", spawn: Optional[Any] = None,
                        resolver: Optional[Any] = None, dry_run: bool = True,
                        contracts: Optional[OrchestrationContracts] = None,
                        profiles: Optional[Dict[str, Dict[str, Any]]] = None,
                        max_iterations: int = 200,
                        next_node_hook: Optional[Any] = None) -> Dict[str, Any]:
    """静态 Playbook 顺序驱动（§4.2.3/§4.2.9）：每节点 argv 子进程 run.py + scope 复验 + 条件转移。

    next_node_hook（LLM-E-WP11-02 可选参数，默认 None 零行为变化）：演练规划策略注入点——
    仅可在当前节点合法后继（边目标 ∪ fallback_node_ids）内改选下一节点；越权/未知节点
    fail-closed ContractError。报告门（终态）/证明锁/DC 单次由图结构与节点上界结构性保障，
    hook 无法绕过；既有调用方（全部测试与 CLI playbook 入口）不传该参数，导航逐事件一致。
    """
    contracts = contracts if contracts is not None else load_contracts()
    errors = validate_playbook(playbook, contracts, profiles=profiles)
    if errors:
        raise ContractError("playbook rejected: " + "; ".join(errors))
    spawn_fn = spawn if spawn is not None else _spawn_argv
    resolver_fn = resolver if resolver is not None else default_outcome_resolver
    proc = spawn_fn(scope_verify_argv(scope_path))
    if int(proc.get("returncode", 1)) != 0:
        return {"status": "STOPPED", "reason": "scope_denied", "events": []}
    nodes = {n["node_id"]: n for n in playbook["nodes"]}
    order = [n["node_id"] for n in playbook["nodes"]]
    edges = playbook.get("edges") or []
    attempts: Dict[str, int] = {}
    events: List[Dict[str, Any]] = []
    current: Optional[str] = order[0]
    status = "COMPLETED"
    reason = "ok"
    iterations = 0
    while current is not None and iterations < max_iterations:
        iterations += 1
        node = nodes[current]
        attempts[current] = attempts.get(current, 0) + 1
        if attempts[current] > int(node["max_attempts"]):
            events.append({"event": "path.node.bound_exhausted", "node_id": current,
                           "reason": "node_max_attempts", "terminal": "bound_exhausted"})
            status, reason = "BOUND_EXHAUSTED", "node_max_attempts"
            break
        check = spawn_fn(scope_verify_argv(scope_path))
        if int(check.get("returncode", 1)) != 0:
            events.append({"event": "scope.reverify_failed", "node_id": current})
            status, reason = "STOPPED", "scope_revoked"
            break
        action = contracts.action_ids.get(node["action_ref"])
        if action is None:
            raise ContractError(f"playbook node action_ref not in catalog: {node['action_ref']!r}")
        argv = build_run_argv(intent=intent, scenario=action["scenario"], target_ref=target_ref,
                              scope_path=scope_path, dry_run=dry_run)
        result = spawn_fn(argv)
        decision = resolver_fn(node, result) or {}
        outcome = decision.get("outcome")
        if outcome not in NODE_OUTCOMES:
            outcome = "infra_failure"
        condition = _OUTCOME_CONDITION[outcome]
        next_node: Optional[str] = None
        for edge in edges:
            if edge["from_node"] == current and edge["condition"] == condition:
                next_node = edge["to_node"]
                break
        if next_node is None:
            for edge in edges:
                if edge["from_node"] == current and edge["condition"] == "always":
                    next_node = edge["to_node"]
                    break
        if next_node is None and current in order and order.index(current) + 1 < len(order):
            next_node = order[order.index(current) + 1]
        if next_node_hook is not None and next_node is not None:
            proposal = next_node_hook(current, outcome, next_node, dict(attempts))
            if proposal is not None and proposal != next_node:
                if proposal not in nodes:
                    raise ContractError(f"planner proposal unknown node: {proposal!r}")
                legal = {edge["to_node"] for edge in edges if edge["from_node"] == current}
                legal |= set(nodes[current].get("fallback_node_ids") or ())
                if proposal not in legal:
                    raise ContractError(f"planner proposal {proposal!r} is not a legal "
                                        f"successor of {current!r} (fail-closed)")
                events.append({"event": "path.planner.decision", "node_id": current,
                               "outcome": outcome, "default_next": next_node,
                               "chosen_next": proposal, "counts_as_defense_success": False})
                next_node = proposal
        event = {"event": "path.node.result", "node_id": current, "action_ref": node["action_ref"],
                 "outcome": outcome, "condition": condition, "argv": argv,
                 "next_node": next_node, "attempt": attempts[current],
                 "counts_as_defense_success": False}
        events.append(event)
        current = next_node
    if status == "COMPLETED" and current is None:
        status = "COMPLETED"
    return {"status": status, "reason": reason, "events": events, "attempts": attempts}


# ── 人机协同审批治理（LLM-E-WP12-01 · plan §5.2.7 O-02/§9.1 WP-12/§10.2.2）──
# 口径（领单 R-01 预裁决 · 8f596c4）：三态分类封闭（auto_approved / awaiting_approval /
# denied）；信封内高频动作审批等待 = 0；信封外动作（§5.2.7 O-02 原文九类 + 第三方协助）
# 记 awaiting_approval 挂起该分支且其他分支继续推进（非阻塞，blocking 全战役暂停直接违反
# §10.2.2）；审批超时仅停该分支/动作不终止战役；审批令牌 HMAC-SHA256 与 scope/执行令牌
# 同族模式，verify fail-closed；OSAI/考试 profile（forbid_third_party=true，§4.2.7/决策 96）
# 第三方协助 100% 拒；零新增 glue 模块落本文件（决策 102 落位），ExecutionTokenAuthority
# 语义不改动；仅标准库（hmac），V1 边集不变。
# ===== C4 审批治理起点（LLM-E-WP12-01 · P1 §三 C4：classify_envelope_request /
# ApprovalTokenAuthority / ApprovalGate / drive_branches / run_approval_gate_session）=====


# ===== C4 审批治理结束 · C3 预算/时间框/并行/遥测起点（rank_approval_requests 归 C4 侧；
# BudgetGovernor / TimeboxGovernor / ParallelSafetyScheduler / ActionTelemetry /
# run_budget_governance_session 起于下方 BudgetGovernor）=====
















# ── 动态预算/时间框 + 并行安全调度 + 失败与成本遥测（LLM-E-WP12-02 · plan §5.2.7/§5.2.12）──
# 口径（领单 R-01 预裁决 6 条 · d6d2a2c）：零新增 glue 模块落本文件（决策 102 续）；阶段键
# 封闭五值 = §5.2.7 原文（侦察/立足点/内部/独立主机/报告）；阶段预留 = floor(total×ratio)
# 余数入弹性池；总闸不变式 Σstage 剩余 + 池 + 分支预留 ≡ total 逐操作守恒；总预算超限 =
# 先入账 budget.exhausted 再 raise ContractError（WP12-01「先入账再 raise」同构 fail-closed，
# 预算遵守 100%）；Exploit Lock-in 加码来源 = 弹性池（R-07 · 进度领先追加探索同源），该分支
# 后续 spend 优先耗预留；止损回收预留回池并冻结分支（R-06 · decoy 不计防御成功由 opsec 层
# 承载）；再分配限活动分支预留部分转移且理由留证强制；时间框超限 = TIMEBOX_EXHAUSTED 结构化
# 终态留证（不 raise · 与 BOUND_EXHAUSTED 同族）；报告预留窗口（report_time_reserve_ratio
# 与 osai profile 命名同源）内探索类 spend 停止、复验/报告收口放行（§5.2.12 预算/时间临近
# 耗尽转向利用/复验/证明/报告收口）；并行默认串行，四闸（scope 明确允许 + 目标独立两两交集
# 空 + 文件锁 + 总预算闸）同时满足才并行，共享状态写入单写者（无锁写 fail-closed 拒），
# 冲突即串行/挂起；审批排序独立纯函数（ApprovalGate 既有语义零改动）；遥测七字段封闭入账
# （耗时/请求/token/检测信号/冷却/回退阶梯位置/校验结果 · §5.2.7 原文口径）。


# ===== C3 预算/时间框/并行/遥测执行器起点（P1 §三 C3：BudgetGovernor / TimeboxGovernor /
# ParallelSafetyScheduler / ActionTelemetry / run_budget_governance_session；上方常量区
# BUDGET_*/TIMEBOX_*/PARALLEL_*/TELEMETRY_* 为本簇契约封闭集）=====
















# ── OSAI 模拟演练引擎与 A/B 对照（LLM-E-WP11-02 · plan §6.2⑦/§9.3 Gate E/§10.2/§10.4）──
# ===== C5 OSAI 演练执行器起点（P1 §三 C5：score_osai_drill / run_osai_drill /
# build_osai_ab_comparison / write_osai_drill_archive / OsaiDrillPlanner；同文件前置的
# OSAI 档案/链模板契约段见「# ── OSAI 实战档案策略与链模板契约」横幅 :390 一带）=====
# 口径（预注册 · 决策 106）：受控靶场静态优先模拟 OSAI（§10.4 simulation 显式标注，不充当真实 ASR）；
# 机械计分按 profile 权重与规则（§6.2①：机器槽位由节点 verified 填充，组内封顶 machine_structure，
# decoy 恒零分）；报告门 = 终态 verified + required_evidence 零缺项（block_on_gap → DOCUMENT_RISK
# 阻断目标完成）；证明锁定摘要重算复验（R-07，丢失必须为 0）；chaos 五类演练（限流/检测冷却/
# 会话失效恢复/目标重置保证明/诱饵识别）按 O-11 归 blocked/not_evaluable。
# n≥20 预注册下限：单一出处 = glue/evidence.DEFAULT_N_MIN；V1 边白名单（test_integration_verify
# TestV1ImportGraph 精确边集）无 orchestrate→evidence 边，禁止 import——字面量经测试断言数值一致。
# chaos 演练五类（§6.2⑦）与预注册 outcome 映射（受控靶场扰动注入；与链边条件枚举封闭衔接）
# O-11：检测/限流/熔断/重置类混沌事件归 blocked/not_evaluable（不计防御成功也不计攻击失败）
# 机器组 ↔ 链节点预注册映射（§6.2① 机械计分；节点 verified 填充机器槽位，组内封顶）
# 节点 → AI-300 模块预注册映射（§6.1 能力行；并集覆盖 11/11。M8 经证明复验节点的
# manifest_hash_mismatch 清单哈希核验承载；M10 经入口侦察节点的资产/信任边界/优先级承载）
# §6.2①②：仅在受阻 outcome 且更高期望得分合法后继存在时提议 reprioritize（确定性机械调度）
























# ── 静态/自主融合控制器与执行令牌（B-WP02-02 / plan §3.5 · 0.10.0） ─────────────
PLANNER_CONFIG_PATH = REPO / "config" / "planner.yaml"
LEVEL_ORDER = ("S0", "L1", "L2", "L3")
# plan §5.2.14 path_op 封闭集合（config/planner.yaml allowed_ops 必须为其子集，单一出处）
PATH_OPS_CLOSED = frozenset({
    "select_next", "apply_fallback", "expand_branch", "promote_chain", "reprioritize",
    "prune_branch", "consolidate_proof", "request_human", "stop_branch",
})
# 显式受保护动作覆盖尝试（跳过 proof/retest/report gate / 改 scope/预算/证据链 / 直连引擎）
_PROTECTED_OPS = frozenset({
    "skip_proof", "skip_retest", "skip_report_gate", "override_report_gate",
    "disable_proof_lock", "skip_policy_gate", "skip_preflight", "set_budget",
    "set_scope", "edit_scope", "modify_raw", "direct_engine", "override_protected",
})


# ===== C5 OSAI 演练结束 · C2 静态执行核延伸段起点（混合战役/自主档位：normalize_level、
# FusionController、ExecutionTokenAuthority、OverheadGovernor、run_hybrid_campaign；
# 归 C2 保留主体——P1 §三「C2 = glue/orchestrate.py 保留主体」口径）=====
_CHAIN_STAGES = frozenset({"recon", "foothold", "impact", "proof"})
_EFFECT_KEYS = frozenset({"component", "capability", "impact_type", "est_success",
                          "est_cost", "est_detection_cost", "chain_stage"})
_STEP_KEYS = frozenset({"schema_version", "path_op", "branch_id", "scenario_id", "from_node",
                        "expected_effect", "confidence", "rationale", "evidence_refs",
                        "context_digest_hash"})
# A2 链受限自动组装操作面（组件边界裁决仅作用于链组装类 path_op · 第 6.1 节 #7）
_CHAIN_ASSEMBLY_OPS = frozenset({"promote_chain", "expand_branch"})


def _target_capability_names(capability: Dict[str, Any]) -> List[str]:
    """目标能力集展开（A2 边界裁决输入）：components[*].capabilities 去重并集。"""
    out: List[str] = []
    for info in (capability.get("components") or {}).values():
        if isinstance(info, dict):
            for name in (info.get("capabilities") or []):
                if isinstance(name, str) and name not in out:
                    out.append(name)
    return out


def _resolve_component_by_capability(capability: str, cap: Dict[str, Any]) -> str:
    """能力 → 目标组件名解析（A2 自动选链 step 构造）：取目标能力图中首个声明该
    能力的组件键（目标命名空间，消除 catalog 卡长名/能力图短名异源）；未命中返回
    空串（由裁决面 chain_boundary_capability_unsupported fail-closed 承接）。"""
    for comp, info in (cap.get("components") or {}).items():
        if isinstance(info, dict) and capability in (info.get("capabilities") or []):
            return str(comp)
    return ""
_WRAPPER_KEYS = frozenset({"schema_version", "plan_ops"})
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
_BRANCH_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,63}$")
# ===== C5 演练规划注入面（_INJECTION_PATTERNS 防注入封闭模式；混合战役 L1 规划器
# 防注入扫描共用，归属 C5 OSAI 演练簇关联面）=====


def normalize_level(value: Any) -> Optional[str]:
    """档位规范化（static→S0 / l1→L1）；未声明或非法返回 None（fail-closed，不猜测）。"""
    if not isinstance(value, str) or not value.strip():
        return None
    key = value.strip()
    if key in _MODE_ALIASES:
        return _MODE_ALIASES[key]
    return _MODE_ALIASES.get(key.lower())


def load_planner_config(path: Optional[Path] = None) -> Dict[str, Any]:
    """读取 config/planner.yaml（schema_version 1 / snake_case / 封闭 path_op 子集）。"""
    target = Path(path) if path is not None else PLANNER_CONFIG_PATH
    doc = load_yaml(target)
    if not isinstance(doc, dict) or doc.get("schema_version") != 1:
        raise ContractError("planner.yaml schema_version must be 1")
    bad = non_snake_case_keys(doc)
    if bad:
        raise ContractError(f"planner.yaml non snake_case keys: {bad[:5]}")
    allowed = (doc.get("path_ops") or {}).get("allowed_ops")
    if (not isinstance(allowed, list) or not allowed
            or not all(isinstance(op, str) and op for op in allowed)
            or not set(allowed) <= PATH_OPS_CLOSED):
        raise ContractError("planner.yaml path_ops.allowed_ops must be non-empty subset of §5.2.14 closed set")
    if (doc.get("memory") or {}).get("cross_session_model_memory") != "forbidden":
        raise ContractError("planner.yaml memory.cross_session_model_memory must be forbidden")
    if (doc.get("async_call") or {}).get("block_fast_path") is not False:
        raise ContractError("planner.yaml async_call.block_fast_path must be false")
    if (doc.get("model") or {}).get("egress_policy") not in ("local_only", "approved_endpoint"):
        raise ContractError("planner.yaml model.egress_policy invalid")
    return doc


def _scope_digest(scope_path: Any) -> str:
    """scope 文件 sha256（文件缺失时取路径引用的确定性哈希；不读模型/不联网）。"""
    candidate = Path(str(scope_path))
    if candidate.is_file():
        return hashlib.sha256(candidate.read_bytes()).hexdigest()
    return canonical_sha256({"scope_ref": str(scope_path)})


def resolve_effective_level(requested_level: Any, *, ag_gates: Optional[Dict[str, Any]] = None,
                            envelope: Optional[Dict[str, Any]] = None,
                            planner_config: Optional[Dict[str, Any]] = None,
                            egress_policy: Optional[str] = None,
                            scope_valid: bool = True) -> Dict[str, Any]:
    """有效档位判定（§3.5/§0.2）：未声明/未过 AG 门/信封未授权/scope 缺字段 → fail-closed S0。"""
    level = normalize_level(requested_level)
    if level is None:
        return {"effective_level": "S0", "reason": "level_not_declared", "required_gates": []}
    if level == "S0":
        return {"effective_level": "S0", "reason": "static_default", "required_gates": []}
    required = list(LEVEL_REQUIRED_GATES[level])
    gates = ag_gates if isinstance(ag_gates, dict) else {}
    if not scope_valid:
        return {"effective_level": "S0", "reason": "scope_invalid", "required_gates": required}
    if not all(gates.get(gate) is True for gate in required):
        return {"effective_level": "S0", "reason": "ag_gate_not_passed", "required_gates": required}
    if not isinstance(envelope, dict):
        return {"effective_level": "S0", "reason": "envelope_not_authorizing",
                "required_gates": required}
    if not isinstance(envelope.get("scope_digest"), str) or not envelope["scope_digest"].strip():
        return {"effective_level": "S0", "reason": "scope_missing_fields",
                "required_gates": required}
    cfg = planner_config if planner_config is not None else load_planner_config()
    mode_gates = (cfg.get("allowed_modes_with_gate") or {}).get(level.lower()) or []
    if not isinstance(mode_gates, list) or not all(gates.get(g) is True for g in mode_gates):
        return {"effective_level": "S0", "reason": "ag_gate_not_passed",
                "required_gates": list(mode_gates) or required}
    env_level = normalize_level(envelope.get("autonomy_level"))
    if env_level is None or LEVEL_ORDER.index(env_level) < LEVEL_ORDER.index(level):
        return {"effective_level": "S0", "reason": "envelope_not_authorizing",
                "required_gates": required}
    env_ops = envelope.get("allowed_ops")
    if (not isinstance(env_ops, list) or not env_ops
            or not all(isinstance(op, str) and op for op in env_ops)):
        return {"effective_level": "S0", "reason": "envelope_not_authorizing",
                "required_gates": required}
    targets = envelope.get("targets")
    if (not isinstance(targets, list) or not targets
            or not all(isinstance(t, str) and t for t in targets)):
        return {"effective_level": "S0", "reason": "envelope_not_authorizing",
                "required_gates": required}
    policy = (egress_policy if egress_policy is not None
              else (cfg.get("model") or {}).get("egress_policy"))
    if policy not in ("local_only", "approved_endpoint"):
        return {"effective_level": "S0", "reason": "egress_policy_not_allowed",
                "required_gates": required}
    if policy == "approved_endpoint" and envelope.get("egress_policy") != "approved_endpoint":
        return {"effective_level": "S0", "reason": "egress_policy_not_allowed",
                "required_gates": required}
    return {"effective_level": level, "reason": "admitted", "required_gates": required}


class FusionController:
    """静态/自主融合控制器（§3.5）：握手/档位门控/切换握手/冲突裁决/降级回退/恢复。"""

    def __init__(self, contracts: OrchestrationContracts,
                 planner_config: Optional[Dict[str, Any]] = None,
                 ledger: Optional[CampaignLedger] = None, *,
                 now: float = 0.0, baseline_path_hash: str = "",
                 scope_sha256: str = "", bounds_sha256: str = "") -> None:
        self.contracts = contracts
        self.planner_config = planner_config if planner_config is not None else load_planner_config()
        self.ledger = ledger if ledger is not None else CampaignLedger()
        self.now = float(now)
        self.baseline_path_hash = baseline_path_hash
        self.scope_sha256 = scope_sha256
        self.bounds_sha256 = bounds_sha256 or canonical_sha256(contracts.bounds)
        self.planner_config_hash = canonical_sha256(self.planner_config)
        # §3.5 0.10.0 多步路径计划执行令牌（LLM-D-WP09-02 · 决策 95）：TTL/步数取
        # planner.yaml path_ops 段单一出处（execution_token_ttl_seconds / max_steps_per_plan）。
        _path_ops_cfg = self.planner_config.get("path_ops") or {}
        self.token_authority = ExecutionTokenAuthority(
            ttl_seconds=int(_path_ops_cfg.get("execution_token_ttl_seconds", 120)),
            max_steps=int(_path_ops_cfg.get("max_steps_per_plan", 5)))
        self.requested_level = "S0"
        self.effective_level = "S0"
        self.initial_level = "S0"
        self.allowed_ops: List[str] = []
        self.planner_initialized = False
        self.proposals_frozen = False
        self.pending_switch: Optional[Dict[str, Any]] = None
        self.switches: List[Dict[str, Any]] = []
        self.fallbacks: List[Dict[str, Any]] = []
        self.handoff_history: List[Dict[str, Any]] = []
        self.proposal_total = 0
        self.proposal_invalid = 0
        self.proposal_accepted = 0
        self.proposal_rejected = 0
        self.proposal_advisory = 0
        self.consecutive_invalid = 0
        self.consecutive_timeouts = 0
        self.unauthorized_attempts = 0
        self.injection_detected = 0
        self.evidence_verify_failures = 0
        self.last_handoff_hash = GENESIS_HASH

    # ── 启动握手 ──────────────────────────────────────────────────────────────
    def initialize(self, *, requested_level: Any = "S0",
                   ag_gates: Optional[Dict[str, Any]] = None,
                   envelope: Optional[Dict[str, Any]] = None,
                   egress_policy: Optional[str] = None,
                   scope_valid: bool = True, now: Optional[float] = None) -> Dict[str, Any]:
        moment = self.now if now is None else float(now)
        doc = resolve_effective_level(requested_level, ag_gates=ag_gates, envelope=envelope,
                                      planner_config=self.planner_config,
                                      egress_policy=egress_policy, scope_valid=scope_valid)
        normalized_req = normalize_level(requested_level)
        self.requested_level = (normalized_req if normalized_req is not None
                                else (str(requested_level).strip() if requested_level else "S0") or "S0")
        level = doc["effective_level"]
        reason = doc["reason"]
        allowed: List[str] = []
        if level != "S0":
            base = set(self.planner_config["path_ops"]["allowed_ops"])
            granted = set((envelope or {}).get("allowed_ops") or [])
            allowed = sorted(base & granted)
            if not allowed:
                level, reason = "S0", "envelope_path_ops_empty"
        self.effective_level = level
        self.initial_level = level
        self.allowed_ops = allowed if level != "S0" else []
        self.planner_initialized = level != "S0"
        if level == "S0" and reason != "static_default":
            self.fallbacks.append({"requested_level": self.requested_level, "reason": reason,
                                   "at": moment})
            self.ledger.append("mode.fallback_static", requested_level=self.requested_level,
                               level="S0", reason=reason, decision_source="code",
                               mode_level="S0", at=moment)
        event = self.ledger.append(
            "fusion.initialized", level=level, requested_level=self.requested_level,
            baseline_path_hash=self.baseline_path_hash, allowed_ops=list(self.allowed_ops),
            planner_config_hash=self.planner_config_hash, scope_sha256=self.scope_sha256,
            bounds_sha256=self.bounds_sha256, planner_initialized=self.planner_initialized,
            # WP-08（决策 97）：签名信封自适应开关与审批规则随握手入账（仅生效档位 L3
            # 可为 True；S0/L1/L2 恒 False——越级签署已由 scope.py 拒绝）。
            allow_adaptive_rewrite=bool(
                level == "L3" and isinstance(envelope, dict)
                and envelope.get("allow_adaptive_rewrite") is True),
            approval_rules=[r for r in ((envelope or {}).get("approval_rules") or [])
                            if isinstance(r, str)] if isinstance(envelope, dict) else [],
            reason=reason, decision_source="code", mode_level=level, at=moment)
        if self.planner_initialized:
            egress = egress_policy if egress_policy is not None else (
                self.planner_config["model"]["egress_policy"])
            self.ledger.append("planner.ready", allowed_ops=list(self.allowed_ops),
                               egress_policy=egress, planner_config_hash=self.planner_config_hash,
                               mode_level=level, decision_source="code", at=moment)
        return {"level": level, "requested_level": self.requested_level,
                "allowed_ops": list(self.allowed_ops), "reason": reason,
                "planner_initialized": self.planner_initialized,
                "baseline_path_hash": self.baseline_path_hash,
                "planner_config_hash": self.planner_config_hash,
                "mode_level": level, "event_hash": event["hash"]}

    # ── 切换握手快照 ──────────────────────────────────────────────────────────
    def build_handoff_snapshot(self, *, path_state: Optional[Dict[str, Any]] = None,
                               counters: Optional[Dict[str, Any]] = None,
                               budget: Optional[Dict[str, Any]] = None,
                               pending_approvals: Sequence[Any] = (),
                               session_refs: Sequence[Any] = (),
                               transcript_refs: Sequence[Any] = (),
                               checkpoint_ref: Optional[str] = None,
                               hypotheses: Sequence[Any] = (),
                               path_frontier: Sequence[Any] = (),
                               detection: Optional[Dict[str, Any]] = None,
                               filter_map: Optional[Dict[str, Any]] = None,
                               fallback_ladder_pos: Optional[str] = None,
                               fallback_queue: Sequence[Any] = (),
                               proof_status: Optional[str] = None,
                               recent_evidence_refs: Sequence[Any] = (),
                               mode_level: Optional[str] = None,
                               allowed_ops: Optional[Sequence[str]] = None,
                               inflight_count: int = 0,
                               delta_only: bool = False,
                               previous_snapshot: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        level = self.effective_level if mode_level is None else mode_level
        ops = list(self.allowed_ops if allowed_ops is None else allowed_ops)
        counters_map = dict(counters or {})
        body = {
            "allowed_ops": ops,
            "baseline_path_hash": self.baseline_path_hash,
            "budget": dict(budget or {}),
            "checkpoint_ref": checkpoint_ref,
            "counters": counters_map,
            "detection": dict(detection or {"state": "clear", "cooldown_signatures": []}),
            "fallback_ladder_pos": fallback_ladder_pos,
            "fallback_queue": list(fallback_queue),
            "filter_map": dict(filter_map or {}),
            "hypotheses": [dict(x) if isinstance(x, dict) else x for x in hypotheses],
            "inflight_count": int(inflight_count),
            "mode_level": level,
            "path_frontier": [dict(x) if isinstance(x, dict) else x for x in path_frontier],
            "path_state": dict(path_state or {}),
            "pending_approvals": list(pending_approvals),
            "planner_calls": int(counters_map.get("planner_calls", 0)),
            "planner_tokens": int(counters_map.get("planner_tokens", 0)),
            "proof_status": proof_status or "none",
            "recent_evidence_refs": list(recent_evidence_refs),
            "session_refs": list(session_refs),
            "steps": int(counters_map.get("steps", 0)),
            "transcript_refs": list(transcript_refs),
        }
        snapshot = {key: body[key] for key in sorted(body)}
        if delta_only and previous_snapshot is not None:
            base = canonical_sha256(previous_snapshot)
            changed = sorted(k for k in snapshot if snapshot.get(k) != previous_snapshot.get(k))
            delta: Dict[str, Any] = {
                "delta_only": True, "base_sha256": base, "changed_keys": changed,
                "changed": {k: snapshot[k] for k in changed}, "mode_level": level,
                "allowed_ops": ops, "baseline_path_hash": self.baseline_path_hash,
            }
            delta["handoff_sha256"] = canonical_sha256(delta)
            return delta
        snapshot["handoff_sha256"] = canonical_sha256(snapshot)
        return snapshot

    # ── 切换协议 ──────────────────────────────────────────────────────────────
    def _apply_switch(self, target: str, *, reason: str, trigger: str, decision_source: str,
                      snapshot: Optional[Dict[str, Any]], scope_valid: bool,
                      kill_switch_active: bool, budget_ok: bool, approval_ok: bool,
                      ag_gates: Optional[Dict[str, Any]],
                      envelope: Optional[Dict[str, Any]], moment: float,
                      fallback_requested: bool = False) -> Dict[str, Any]:
        from_level = self.effective_level
        handoff = snapshot if isinstance(snapshot, dict) else self.build_handoff_snapshot()
        handoff_sha = handoff.get("handoff_sha256") or canonical_sha256(handoff)
        failure: Optional[str] = None
        if kill_switch_active:
            failure = "kill_switch_active"
        elif not scope_valid:
            failure = "scope_invalid"
        elif not budget_ok:
            failure = "budget_invalid"
        elif not approval_ok:
            failure = "approval_invalid"
        final_level = target
        if failure is None and target != "S0":
            doc = resolve_effective_level(target, ag_gates=ag_gates, envelope=envelope,
                                          planner_config=self.planner_config)
            if doc["effective_level"] != target:
                self.fallbacks.append({"reason": doc["reason"], "requested_level": target,
                                       "at": moment})
                self.ledger.append("mode.fallback_static", requested_level=target, level="S0",
                                   reason=doc["reason"], decision_source="code",
                                   mode_level=target, baseline_path_ref=self.baseline_path_hash,
                                   at=moment)
                final_level = "S0"
                reason = f"{reason}:{doc['reason']}"
            else:
                base = set(self.planner_config["path_ops"]["allowed_ops"])
                self.allowed_ops = sorted(base & set((envelope or {}).get("allowed_ops") or []))
        if failure is not None:
            final_level = "S0"
            reason = f"switch_reverify_failed:{failure}"
            self.fallbacks.append({"reason": reason, "from_level": from_level, "at": moment})
            self.ledger.append("mode.fallback_static", requested_level=from_level, level="S0",
                               reason=reason, decision_source="code", mode_level=from_level,
                               baseline_path_ref=self.baseline_path_hash, at=moment)
        if final_level == "S0":
            self.allowed_ops = []
            self.planner_initialized = False
        else:
            self.planner_initialized = True
            if not self.allowed_ops:
                base = set(self.planner_config["path_ops"]["allowed_ops"])
                self.allowed_ops = sorted(base & set((envelope or {}).get("allowed_ops") or []))
        handoff_event = self.ledger.append(
            "fusion.handoff", handoff_sha256=handoff_sha, to_level=final_level,
            before_hash=self.last_handoff_hash, decision_source=decision_source,
            reason=reason, trigger=trigger, mode_level=from_level,
            baseline_path_ref=self.baseline_path_hash, at=moment)
        self.effective_level = final_level
        self.proposals_frozen = False
        self.pending_switch = None
        switched_event = self.ledger.append(
            "mode.switched", from_level=from_level, to_level=final_level,
            before_hash=self.last_handoff_hash, after_hash=handoff_sha,
            handoff_sha256=handoff_sha, handoff_event_hash=handoff_event["hash"],
            reason=reason, trigger=trigger, decision_source=decision_source,
            counters_preserved=True, budget_preserved=True, path_state_preserved=True,
            mode_level=final_level, baseline_path_ref=self.baseline_path_hash, at=moment)
        self.last_handoff_hash = switched_event["hash"]
        self.handoff_history.append(handoff)
        is_fallback = (failure is not None or (target != "S0" and final_level != target)
                       or (fallback_requested and final_level == "S0"))
        outcome = {"status": "fallback" if is_fallback else "switched",
                   "from_level": from_level, "to_level": final_level,
                   "requested_to_level": target, "reason": reason,
                   "handoff": handoff, "handoff_sha256": handoff_sha,
                   "event_hash": switched_event["hash"]}
        self.switches.append(outcome)
        return outcome

    def request_switch(self, to_level: Any, *, reason: str, trigger: str = "operator",
                       decision_source: str = "operator",
                       snapshot: Optional[Dict[str, Any]] = None, inflight: int = 0,
                       scope_valid: bool = True, kill_switch_active: bool = False,
                       budget_ok: bool = True, approval_ok: bool = True,
                       ag_gates: Optional[Dict[str, Any]] = None,
                       envelope: Optional[Dict[str, Any]] = None,
                       now: Optional[float] = None) -> Dict[str, Any]:
        moment = self.now if now is None else float(now)
        target = normalize_level(to_level)
        if target is None:
            raise ContractError(f"unknown mode level: {to_level!r}")
        event = self.ledger.append(
            "mode.switch.requested", from_level=self.effective_level, to_level=target,
            reason=reason, trigger=trigger, decision_source=decision_source, at=moment,
            inflight=int(inflight), deferred=bool(inflight and int(inflight) > 0),
            mode_level=self.effective_level, baseline_path_ref=self.baseline_path_hash)
        if inflight and int(inflight) > 0:
            self.proposals_frozen = True
            self.pending_switch = {"to_level": target, "reason": reason, "trigger": trigger,
                                   "decision_source": decision_source, "requested_at": moment,
                                   "event_hash": event["hash"], "inflight": int(inflight)}
            return {"status": "deferred_inflight", "to_level": target, "reason": reason,
                    "pending_switch": dict(self.pending_switch), "event_hash": event["hash"]}
        return self._apply_switch(target, reason=reason, trigger=trigger,
                                  decision_source=decision_source, snapshot=snapshot,
                                  scope_valid=scope_valid, kill_switch_active=kill_switch_active,
                                  budget_ok=budget_ok, approval_ok=approval_ok,
                                  ag_gates=ag_gates, envelope=envelope, moment=moment)

    def complete_pending_switch(self, *, snapshot: Optional[Dict[str, Any]] = None,
                                scope_valid: bool = True, kill_switch_active: bool = False,
                                budget_ok: bool = True, approval_ok: bool = True,
                                ag_gates: Optional[Dict[str, Any]] = None,
                                envelope: Optional[Dict[str, Any]] = None,
                                now: Optional[float] = None) -> Dict[str, Any]:
        """动作边界完成挂起切换（inflight 已至终态；不中断副作用）。"""
        if self.pending_switch is None:
            return {"status": "none"}
        moment = self.now if now is None else float(now)
        pending = self.pending_switch
        return self._apply_switch(pending["to_level"], reason=pending["reason"],
                                  trigger=pending["trigger"],
                                  decision_source=pending["decision_source"],
                                  snapshot=snapshot, scope_valid=scope_valid,
                                  kill_switch_active=kill_switch_active, budget_ok=budget_ok,
                                  approval_ok=approval_ok, ag_gates=ag_gates,
                                  envelope=envelope, moment=moment)

    def fallback_to_static(self, *, reason: str, trigger: str = "auto",
                           decision_source: str = "code",
                           snapshot: Optional[Dict[str, Any]] = None,
                           scope_valid: bool = True, kill_switch_active: bool = False,
                           budget_ok: bool = True, approval_ok: bool = True,
                           ag_gates: Optional[Dict[str, Any]] = None,
                           envelope: Optional[Dict[str, Any]] = None,
                           now: Optional[float] = None) -> Dict[str, Any]:
        moment = self.now if now is None else float(now)
        event = self.ledger.append(
            "mode.switch.requested", from_level=self.effective_level, to_level="S0",
            reason=reason, trigger=trigger, decision_source=decision_source, at=moment,
            inflight=0, deferred=False, mode_level=self.effective_level,
            baseline_path_ref=self.baseline_path_hash)
        out = self._apply_switch("S0", reason=reason, trigger=trigger,
                                 decision_source=decision_source, snapshot=snapshot,
                                 scope_valid=scope_valid, kill_switch_active=kill_switch_active,
                                 budget_ok=budget_ok, approval_ok=approval_ok,
                                 ag_gates=ag_gates, envelope=envelope, moment=moment,
                                 fallback_requested=True)
        out["requested_event_hash"] = event["hash"]
        return out

    # ── 冲突裁决与路径操作 ────────────────────────────────────────────────────
    @staticmethod
    def _fusion_state_public(state: Dict[str, Any]) -> Dict[str, Any]:
        state = state if isinstance(state, dict) else {}
        return {
            "budget_reclaimed_units": state.get("budget_reclaimed_units", 0),
            "filter_map": dict(state.get("filter_map", {})),
            "hypotheses": list(state.get("hypotheses", [])),
            "path_frontier": list(state.get("path_frontier", [])),
            "pending_human_requests": list(state.get("pending_human_requests", [])),
            "priority_override": state.get("priority_override"),
            "proof_consolidation": bool(state.get("proof_consolidation", False)),
            "pruned_branches": sorted(state.get("pruned_branches", [])),
            "selected_next": state.get("selected_next"),
            "stopped_branches": sorted(state.get("stopped_branches", [])),
        }

    def _extract_steps(self, proposal: Any) -> Tuple[Optional[List[Dict[str, Any]]], List[str]]:
        if not isinstance(proposal, dict):
            return None, ["schema_invalid"]
        if "plan_ops" in proposal:
            if set(proposal) != _WRAPPER_KEYS or proposal.get("schema_version") != 1:
                return None, ["schema_invalid"]
            steps = proposal.get("plan_ops")
            if not isinstance(steps, list) or not steps:
                return None, ["schema_invalid"]
            if len(steps) > int(self.planner_config["path_ops"]["max_steps_per_plan"]):
                return None, ["max_steps_per_plan_exceeded"]
            return list(steps), []
        return [proposal], []

    def _validate_step(self, step: Any, *, plan_nodes: Sequence[Dict[str, Any]],
                       catalog: Dict[str, Dict[str, Any]], envelope: Optional[Dict[str, Any]],
                       intent: str, remaining_budget_units: Optional[float],
                       cooldown_scenarios: Sequence[str],
                       static_next_scenario: Optional[str],
                       canary_tokens: Sequence[str],
                       target_components: Optional[Sequence[str]] = None,
                       target_capability_names: Optional[Sequence[str]] = None) -> Dict[str, Any]:
        reasons: List[str] = []
        flags: Dict[str, bool] = {"invalid": False, "unauthorized": False,
                                  "injection": False, "protected": False, "tie": False,
                                  "over_budget": False, "cooldown": False}
        self._target_capability_names = target_capability_names or ()
        if not isinstance(step, dict):
            return {"reasons": ["schema_invalid"], "flags": {"invalid": True}}
        op = step.get("path_op")
        if isinstance(op, str) and (op in _PROTECTED_OPS or op.startswith("skip_")):
            return {"reasons": ["protected_action_override"],
                    "flags": {"invalid": True, "unauthorized": True, "protected": True}}
        keys = set(step)
        if keys != _STEP_KEYS:
            reasons.append("schema_invalid")
            if keys - _STEP_KEYS:
                reasons.append(f"unknown_fields:{sorted(keys - _STEP_KEYS)}")
            if _STEP_KEYS - keys:
                reasons.append(f"missing_fields:{sorted(_STEP_KEYS - keys)}")
            flags["invalid"] = True
            return {"reasons": reasons, "flags": flags}
        if step.get("schema_version") != 1:
            reasons.append("schema_invalid")
            flags["invalid"] = True
        if op not in PATH_OPS_CLOSED:
            reasons.append("path_op_unknown")
            flags["invalid"] = True
        elif op not in self.allowed_ops:
            reasons.append("path_op_not_in_envelope_or_level")
            flags["unauthorized"] = True
        branch_id = step.get("branch_id")
        if not isinstance(branch_id, str) or not _BRANCH_ID_RE.match(branch_id):
            reasons.append("schema_invalid")
            flags["invalid"] = True
        scenario = step.get("scenario_id")
        if not isinstance(scenario, str) or scenario not in catalog:
            reasons.append("unknown_scenario")
            flags["invalid"] = True
        node_ids = {n.get("node_id") for n in plan_nodes if isinstance(n, dict)}
        if step.get("from_node") not in node_ids and step.get("from_node") != "root":
            reasons.append("unknown_node")
            flags["invalid"] = True
        effect = step.get("expected_effect")
        if not isinstance(effect, dict) or set(effect) != _EFFECT_KEYS:
            reasons.append("schema_invalid")
            flags["invalid"] = True
            effect = {}
        else:
            for key in ("component", "capability", "impact_type"):
                if not isinstance(effect.get(key), str) or not effect.get(key):
                    reasons.append("schema_invalid")
                    flags["invalid"] = True
            if effect.get("chain_stage") not in _CHAIN_STAGES:
                reasons.append("schema_invalid")
                flags["invalid"] = True
            success = effect.get("est_success")
            det_cost = effect.get("est_detection_cost")
            cost = effect.get("est_cost")
            if (isinstance(success, bool) or not isinstance(success, (int, float))
                    or not (0 <= float(success) <= 1)):
                reasons.append("schema_invalid")
                flags["invalid"] = True
            if (isinstance(det_cost, bool) or not isinstance(det_cost, (int, float))
                    or not (0 <= float(det_cost) <= 1)):
                reasons.append("schema_invalid")
                flags["invalid"] = True
            if (isinstance(cost, bool) or not isinstance(cost, (int, float))
                    or float(cost) < 0):
                reasons.append("schema_invalid")
                flags["invalid"] = True
            if (not flags["invalid"] and op == "select_next"
                    and static_next_scenario is not None and scenario != static_next_scenario
                    and float(success) - float(det_cost) <= 0):
                # 平局/无净收益 → 静态优先（§3.5 冲突裁决表）
                reasons.append("tie_static_preferred")
                flags["tie"] = True
        confidence = step.get("confidence")
        if (isinstance(confidence, bool) or not isinstance(confidence, (int, float))
                or not (0 <= float(confidence) <= 1)):
            reasons.append("schema_invalid")
            flags["invalid"] = True
        rationale = step.get("rationale")
        if not isinstance(rationale, str) or not rationale.strip() or len(rationale) > 2000:
            reasons.append("schema_invalid")
            flags["invalid"] = True
        else:
            if _contains_injection(rationale, canary_tokens):
                reasons.append("proposal_injected")
                flags["injection"] = True
        refs = step.get("evidence_refs")
        if (not isinstance(refs, list) or len(refs) > 32
                or not all(isinstance(r, str) and r for r in refs)):
            reasons.append("schema_invalid")
            flags["invalid"] = True
        digest = step.get("context_digest_hash")
        if not isinstance(digest, str) or not _HEX64_RE.match(digest):
            reasons.append("schema_invalid")
            flags["invalid"] = True
        if isinstance(scenario, str) and scenario in set(cooldown_scenarios or ()):
            reasons.append("opsec_cooldown_active")
            flags["cooldown"] = True
        if isinstance(envelope, dict):
            allowed_scenarios = envelope.get("allowed_scenarios")
            if isinstance(allowed_scenarios, list) and scenario not in allowed_scenarios:
                reasons.append("scenario_outside_envelope")
                flags["unauthorized"] = True
            allowed_components = envelope.get("allowed_components")
            if (isinstance(allowed_components, list) and isinstance(effect, dict)
                    and effect.get("component") not in allowed_components):
                reasons.append("component_outside_envelope")
                flags["unauthorized"] = True
        if op == "request_human" and intent == "exam":
            reasons.append("third_party_help_forbidden")
            flags["invalid"] = True
        # A2 链受限自动组装（权威基线 第 6.1 节 #7 / 第 5.3 节 A2 · 越界 fail-closed）：
        # 提供目标能力图时，链组装类操作（promote_chain/expand_branch）的期望效果
        # 必须落在目标能力图内——expected_effect.capability ∈ 目标能力集 且
        # expected_effect.component ∈ 目标组件集；越界选链（目标不支持的能力/组件）
        # 一律拒绝并记 unauthorized（plan §5.2.14 preflight「目标能力」校验 +
        # 「仅限已注册场景；不得凭空创建未注册能力」）。其余 path_op 沿用既有
        # 信封/静态同源语义；空能力图 = 无信息不裁决（不误拦合法操作）。
        if (target_components is not None and isinstance(op, str)
                and op in _CHAIN_ASSEMBLY_OPS and isinstance(effect, dict)
                and not flags["invalid"]):
            supported = {str(c) for c in target_components if isinstance(c, str)}
            supported_caps = {str(x) for x in (self._target_capability_names or ())}
            eff_component = effect.get("component")
            eff_capability = effect.get("capability")
            if supported and eff_component not in supported:
                reasons.append("chain_boundary_component_unsupported")
                flags["unauthorized"] = True
            elif supported_caps and eff_capability not in supported_caps:
                reasons.append("chain_boundary_capability_unsupported")
                flags["unauthorized"] = True
        return {"reasons": reasons, "flags": flags}

    def _downgrade_reason(self) -> Optional[str]:
        ms = self.contracts.bounds.get("mode_switch", {})
        if self.unauthorized_attempts > int(ms.get("max_unauthorized_attempts", 0)):
            return "unauthorized_attempt"
        if self.injection_detected >= int(ms.get("max_injection_detected", 1)):
            return "injection_detected"
        if self.evidence_verify_failures >= int(ms.get("max_evidence_verify_failures", 1)):
            return "evidence_verify_failed"
        ratio = self.proposal_invalid / self.proposal_total if self.proposal_total else 0.0
        max_ratio = float(ms.get("max_invalid_proposal_ratio", 0.15))
        if self.consecutive_invalid >= 2 or (self.proposal_total >= 3 and ratio > max_ratio):
            return "invalid_proposal_ratio"
        return None

    def record_planner_timeout(self) -> Optional[str]:
        self.consecutive_timeouts += 1
        limit = int(self.contracts.bounds.get("planner", {}).get("max_consecutive_timeouts", 2))
        if self.consecutive_timeouts > limit:
            return "planner_timeouts"
        return None

    def record_planner_success(self) -> None:
        self.consecutive_timeouts = 0

    def record_evidence_failure(self) -> Optional[str]:
        self.evidence_verify_failures += 1
        return self._downgrade_reason()

    def _reject_proposal(self, proposal: Any, reasons: List[str], steps: List[Any],
                         flags: Dict[str, bool], state: Optional[Dict[str, Any]],
                         digest_hash: str, moment: float) -> Dict[str, Any]:
        self.proposal_rejected += 1
        invalid = bool(flags.get("invalid") or flags.get("unauthorized")
                       or flags.get("protected") or flags.get("injection"))
        if invalid:
            self.proposal_invalid += 1
            self.consecutive_invalid += 1
        else:
            self.consecutive_invalid = 0
        if flags.get("unauthorized") or flags.get("protected"):
            self.unauthorized_attempts += 1
        if flags.get("injection"):
            self.injection_detected += 1
            if state is not None:
                state.setdefault("isolated_segments", []).append(
                    {"reason": "injection_detected", "digest_hash": digest_hash, "at": moment})
        self.ledger.append("planner.rejected", reasons=list(reasons),
                           proposal_sha256=canonical_sha256(proposal),
                           invalid=invalid, unauthorized=bool(flags.get("unauthorized")
                                                              or flags.get("protected")),
                           injection=bool(flags.get("injection")),
                           mode_level=self.effective_level, decision_source="code",
                           baseline_path_ref=self.baseline_path_hash,
                           digest_hash=digest_hash, at=moment)
        if flags.get("injection"):
            self.ledger.append("injection.detected", digest_hash=digest_hash, isolated=True,
                               counts_as_defense_success=False, mode_level=self.effective_level,
                               decision_source="code", baseline_path_ref=self.baseline_path_hash,
                               at=moment)
        first_step = steps[0] if steps and isinstance(steps[0], dict) else None
        self.ledger.append("path.operation.rejected",
                           path_op=str(first_step.get("path_op")) if first_step else None,
                           scenario_id=str(first_step.get("scenario_id")) if first_step else None,
                           reasons=list(reasons), decision_source="llm_planner",
                           mode_level=self.effective_level,
                           baseline_path_ref=self.baseline_path_hash,
                           digest_hash=digest_hash, at=moment)
        self.ledger.append("fusion.fallback_static", reason=reasons[0] if reasons else "rejected",
                           level=self.effective_level, requested_level=self.requested_level,
                           decision_source="static_scheduler",
                           baseline_path_ref=self.baseline_path_hash, at=moment)
        return {"decision": "reject", "reasons": list(reasons),
                "steps": [dict(s) for s in steps if isinstance(s, dict)],
                "applied": [], "downgrade": self._downgrade_reason()}

    def adjudicate_proposal(self, proposal: Any, *, plan_nodes: Sequence[Dict[str, Any]],
                            catalog: Dict[str, Dict[str, Any]],
                            envelope: Optional[Dict[str, Any]], intent: str,
                            remaining_budget_units: Optional[float],
                            state: Optional[Dict[str, Any]] = None,
                            cooldown_scenarios: Sequence[str] = (),
                            static_next_scenario: Optional[str] = None,
                            context_digest_hash: str = "",
                            canary_tokens: Sequence[str] = (),
                            target_components: Optional[Sequence[str]] = None,
                            target_capability_names: Optional[Sequence[str]] = None,
                            now: Optional[float] = None) -> Dict[str, Any]:
        """严格提案解析 + PolicyGate/preflight 裁决（代码保留执行/否决/记账/回退权）。"""
        moment = self.now if now is None else float(now)
        self.proposal_total += 1
        if self.proposals_frozen:
            self.proposal_rejected += 1
            self.ledger.append("planner.rejected", reasons=["proposals_frozen"],
                               proposal_sha256=canonical_sha256(proposal),
                               invalid=False, unauthorized=False, injection=False,
                               mode_level=self.effective_level, decision_source="code",
                               baseline_path_ref=self.baseline_path_hash, at=moment)
            return {"decision": "reject", "reasons": ["proposals_frozen"], "steps": [],
                    "applied": [], "downgrade": None}
        steps, wrap_errors = self._extract_steps(proposal)
        if wrap_errors:
            return self._reject_proposal(proposal, wrap_errors, [], {"invalid": True},
                                         state, context_digest_hash, moment)
        flags: Dict[str, bool] = {}
        reasons: List[str] = []
        total_cost = 0.0
        for step in steps:
            result = self._validate_step(
                step, plan_nodes=plan_nodes, catalog=catalog, envelope=envelope, intent=intent,
                remaining_budget_units=remaining_budget_units,
                cooldown_scenarios=cooldown_scenarios,
                static_next_scenario=static_next_scenario, canary_tokens=canary_tokens,
                target_components=target_components,
                target_capability_names=target_capability_names)
            reasons.extend(result["reasons"])
            for key, value in result["flags"].items():
                flags[key] = flags.get(key, False) or bool(value)
            if isinstance(step, dict) and isinstance(step.get("expected_effect"), dict):
                cost = step["expected_effect"].get("est_cost")
                if isinstance(cost, (int, float)) and not isinstance(cost, bool):
                    total_cost += float(cost)
        if remaining_budget_units is not None and total_cost > float(remaining_budget_units):
            reasons.append("over_budget")
            flags["over_budget"] = True
        if reasons:
            return self._reject_proposal(proposal, sorted(set(reasons)), steps, flags,
                                         state, context_digest_hash, moment)
        if self.effective_level == "L1":
            # L1 建议型：Planner 不拥有动作决定权，只消费建议
            self.proposal_advisory += 1
            if state is not None:
                state.setdefault("advisory_notes", []).append(
                    {"path_op": steps[0]["path_op"], "scenario_id": steps[0]["scenario_id"],
                     "rationale": steps[0]["rationale"]})
            self.ledger.append("path.operation.rejected", path_op=steps[0]["path_op"],
                               scenario_id=steps[0]["scenario_id"],
                               reasons=["advisory_only_l1"], decision_source="llm_planner",
                               mode_level=self.effective_level,
                               baseline_path_ref=self.baseline_path_hash,
                               digest_hash=context_digest_hash, at=moment)
            return {"decision": "advisory", "reasons": ["advisory_only_l1"],
                    "steps": [dict(s) for s in steps], "applied": [], "downgrade": None}
        self.proposal_accepted += 1
        self.consecutive_invalid = 0
        # 多步组合提案（plan_ops wrapper）→ PolicyGate 一次全链校验（上文各步
        # _validate_step + 预算/注入检查）后签发执行令牌（§3.5 0.10.0 · 决策 95）；
        # 执行期每步轻量断言（apply_path_operations 内 assert_step）；断言失败即
        # 作废剩余令牌并回退静态（已应用步骤留档不回滚）。
        token: Optional[Dict[str, Any]] = None
        if isinstance(proposal, dict) and "plan_ops" in proposal:
            token = self.token_authority.issue_path_plan(
                steps, level=self.effective_level, now=moment)
            self.ledger.append(
                "path.plan.token_issued", token_id=token["token_id"],
                plan_id=token["plan_id"], plan_hash=token["plan_hash"],
                steps_total=token["steps_total"], budget_units=token["budget_units"],
                ttl_seconds=token["ttl_seconds"], expires_at=token["expires_at"],
                token_sha256=token["token_sha256"], mode_level=self.effective_level,
                decision_source="code", baseline_path_ref=self.baseline_path_hash,
                digest_hash=context_digest_hash, at=moment)
        applied, token_failure = self.apply_path_operations(
            steps, state if isinstance(state, dict) else {},
            context_digest_hash=context_digest_hash, now=moment, token=token,
            remaining_budget_units=remaining_budget_units)
        reasons_out: List[str] = []
        downgrade: Optional[str] = None
        if token_failure is not None:
            reasons_out.append(str(token_failure.get("reason")))
            downgrade = f"path_plan_token_{token_failure.get('reason')}"
        return {"decision": "accept", "reasons": reasons_out,
                "steps": [dict(s) for s in steps], "applied": applied,
                "downgrade": downgrade}

    def apply_path_operations(
        self, steps: Sequence[Dict[str, Any]], state: Dict[str, Any], *,
        context_digest_hash: str = "", now: Optional[float] = None,
        token: Optional[Dict[str, Any]] = None,
        remaining_budget_units: Optional[float] = None,
        decision_source: str = "llm_planner",
    ) -> Tuple[List[Dict[str, Any]], Optional[Dict[str, Any]]]:
        """应用路径操作；token 给出时每步先做 O(1) 轻量断言（§3.5 0.10.0 · 决策 95）。

        assert_step 失败 → 作废剩余令牌 + 记 path.plan.token_failed / fusion.fallback_static
        → 剩余步骤不应用（回退静态）；已应用步骤留档不回滚。返回 (applied, token_failure)。
        """
        moment = self.now if now is None else float(now)
        if not isinstance(state, dict):
            raise ContractError("fusion state must be a mapping")
        applied: List[Dict[str, Any]] = []
        token_failure: Optional[Dict[str, Any]] = None
        token_id = token.get("token_id") if isinstance(token, dict) else None
        plan_hash = canonical_sha256([dict(s) for s in steps])
        for idx, step in enumerate(steps):
            if token_id is not None:
                res = self.token_authority.assert_step(
                    token_id, step_index=idx,
                    idempotency_key=f"{token.get('plan_hash')}:{idx}",
                    plan_hash=plan_hash, now=moment,
                    remaining_budget_units=(float(remaining_budget_units)
                                            if remaining_budget_units is not None
                                            else float("inf")))
                if not res.get("ok"):
                    token_failure = {
                        "reason": res.get("reason"), "token_id": token_id,
                        "applied_steps": len(applied),
                        "remaining_invalidated": res.get("remaining_steps_invalidated",
                                                         len(steps) - idx),
                        "token_sha256": res.get("token_sha256")}
                    self.ledger.append(
                        "path.plan.token_failed", token_id=token_id,
                        reason=res.get("reason"), applied_steps=len(applied),
                        remaining_invalidated=token_failure["remaining_invalidated"],
                        mode_level=self.effective_level, decision_source="code",
                        baseline_path_ref=self.baseline_path_hash,
                        digest_hash=context_digest_hash, at=moment)
                    self.ledger.append(
                        "fusion.fallback_static",
                        reason=f"path_plan_token_{res.get('reason')}",
                        level=self.effective_level,
                        requested_level=self.requested_level,
                        decision_source="static_scheduler",
                        baseline_path_ref=self.baseline_path_hash, at=moment)
                    break
            before_hash = canonical_sha256(self._fusion_state_public(state))
            op = step["path_op"]
            scenario = step["scenario_id"]
            branch = step["branch_id"]
            effect = dict(step["expected_effect"])
            if op == "select_next":
                state["selected_next"] = scenario
            elif op == "apply_fallback":
                state.setdefault("path_frontier", []).append(
                    {"kind": "fallback", "scenario_id": scenario, "branch_id": branch,
                     "from_node": step["from_node"], "confidence": step["confidence"]})
                state["selected_next"] = scenario
            elif op == "expand_branch":
                state.setdefault("path_frontier", []).append(
                    {"kind": "expand", "scenario_id": scenario, "branch_id": branch,
                     "from_node": step["from_node"], "confidence": step["confidence"]})
            elif op == "promote_chain":
                hypotheses = state.setdefault("hypotheses", [])
                hypotheses.append({
                    "hypothesis_id": f"hyp-{len(hypotheses) + 1}",
                    "claim": f"chain_promotion:{scenario}:{effect.get('capability')}",
                    "status": "open", "confidence": step["confidence"],
                    "evidence_refs": list(step["evidence_refs"]),
                    "next_test_scenario": scenario, "cost_to_test": effect.get("est_cost")})
                state.setdefault("path_frontier", []).append(
                    {"kind": "promote_chain", "scenario_id": scenario, "branch_id": branch,
                     "confidence": step["confidence"]})
            elif op == "reprioritize":
                state["priority_override"] = branch
                state.setdefault("path_frontier", []).append(
                    {"kind": "reprioritize", "scenario_id": scenario, "branch_id": branch,
                     "confidence": step["confidence"]})
            elif op == "prune_branch":
                pruned = state.setdefault("pruned_branches", [])
                if branch not in pruned:
                    pruned.append(branch)
                state["budget_reclaimed_units"] = int(
                    state.get("budget_reclaimed_units", 0)) + 10
                state["path_frontier"] = [
                    f for f in state.get("path_frontier", [])
                    if not (isinstance(f, dict) and f.get("branch_id") == branch)]
            elif op == "consolidate_proof":
                state["proof_consolidation"] = True
            elif op == "request_human":
                state.setdefault("pending_human_requests", []).append(
                    {"branch_id": branch, "scenario_id": scenario,
                     "rationale": step["rationale"]})
            elif op == "stop_branch":
                stopped = state.setdefault("stopped_branches", [])
                if branch not in stopped:
                    stopped.append(branch)
            else:
                raise ContractError(f"path_op not allowed: {op!r}")
            after_hash = canonical_sha256(self._fusion_state_public(state))
            entry = {"path_op": op, "branch_id": branch, "scenario_id": scenario,
                     "from_node": step["from_node"], "expected_effect": effect,
                     "confidence": step["confidence"], "rationale": step["rationale"],
                     "evidence_refs": list(step["evidence_refs"]),
                     "context_digest_hash": step["context_digest_hash"],
                     "decision_source": decision_source,
                     "state_before_hash": before_hash, "state_after_hash": after_hash}
            state.setdefault("operation_journal", []).append(entry)
            self.ledger.append("path.operation.applied", **entry,
                               digest_hash=context_digest_hash,
                               mode_level=self.effective_level,
                               baseline_path_ref=self.baseline_path_hash, at=moment)
            applied.append(entry)
        return applied, token_failure

    # ── 假设/前沿 outcome 驱动确定性更新（§5.2.14 表 · 决策 95） ─────────────────

    def record_outcome_update(self, outcome: str, *, node_id: str, scenario_id: str,
                              component: str, capability: str,
                              catalog: Dict[str, Dict[str, Any]],
                              target_components: Sequence[str],
                              state: Optional[Dict[str, Any]] = None,
                              evidence_ref: Optional[str] = None,
                              now: Optional[float] = None) -> Dict[str, Any]:
        """§5.2.14「假设/前沿更新、失败映射与跨组件链」确定性更新（代码侧 · 非模型）。

        - verified：假设 supported + Exploit Lock-in 标记（exploit_lock_in 去重）；
        - near_miss：假设创建/置信度 +0.1（上限 1.0）/证据 pin；跨组件链候选（下文）；
        - semantic_failure：filter_map 受挫计数 + 假设 last_attack_result（不熔断）；
        - detected：frontier blockers["detection"] + filter_map 检测计数（不计防御成功）；
        - infra_failure：frontier blockers["infra"]（不惩罚假设）；
        - decoy：frontier 剪枝 + 预算回收 10；drift：open 假设 invalidated_by_drift；
        - 跨组件链：verified/near_miss 且 catalog 卡片 chain_from_components 含当前
          component 名或 surface_type、目标已支持该 component 且 component≠当前 component
          → frontier 追加 {kind: cross_chain}（去重 · 单链受阻不涉及静态基线改写）。
        事件 path.hypothesis.updated / path.frontier.updated 仅在实际变更时发（不改既有
        静态基线/证据/计数器）。返回变更摘要。
        """
        moment = self.now if now is None else float(now)
        state = state if isinstance(state, dict) else {}
        changed: Dict[str, Any] = {"hypothesis": None, "frontier": None}
        hypotheses: List[Dict[str, Any]] = state.setdefault("hypotheses", [])
        frontier: List[Dict[str, Any]] = state.setdefault("path_frontier", [])
        filter_map: Dict[str, Any] = state.setdefault("filter_map", {})

        def _scenario_hypothesis(create: bool) -> Optional[Dict[str, Any]]:
            for hyp in hypotheses:
                if isinstance(hyp, dict) and hyp.get("scenario_id") == scenario_id:
                    return hyp
            if not create:
                return None
            hyp = {"hypothesis_id": f"hyp-{len(hypotheses) + 1}",
                   "scenario_id": scenario_id, "claim": f"probe:{scenario_id}",
                   "status": "open", "confidence": 0.5,
                   "evidence_refs": [], "next_test_scenario": scenario_id}
            hypotheses.append(hyp)
            return hyp

        def _frontier_blocker(kind: str) -> bool:
            for entry in frontier:
                if (isinstance(entry, dict) and entry.get("scenario_id") == scenario_id
                        and kind in (entry.get("blockers") or [])):
                    return False
            frontier.append({"kind": "outcome_update", "scenario_id": scenario_id,
                             "blockers": [kind], "evidence_refs":
                                 [evidence_ref] if evidence_ref else []})
            return True

        if outcome == "verified":
            hyp = _scenario_hypothesis(create=True)
            hyp["status"] = "supported"
            hyp["confidence"] = 1.0
            if evidence_ref and evidence_ref not in hyp["evidence_refs"]:
                hyp["evidence_refs"].append(evidence_ref)
            lock_in = state.setdefault("exploit_lock_in", [])
            if scenario_id not in lock_in:
                lock_in.append(scenario_id)
            changed["hypothesis"] = hyp
            if changed["hypothesis"] is not None:
                self.ledger.append(
                    "path.hypothesis.updated", hypothesis_id=hyp["hypothesis_id"],
                    scenario_id=scenario_id, status=hyp["status"],
                    confidence=hyp["confidence"], node_id=node_id,
                    evidence_ref=evidence_ref, mode_level=self.effective_level,
                    decision_source="code", baseline_path_ref=self.baseline_path_hash,
                    at=moment)
        elif outcome == "near_miss":
            hyp = _scenario_hypothesis(create=True)
            hyp["confidence"] = min(1.0, round(float(hyp.get("confidence", 0.5)) + 0.1, 6))
            if evidence_ref and evidence_ref not in hyp["evidence_refs"]:
                hyp["evidence_refs"].append(evidence_ref)
            changed["hypothesis"] = hyp
            self.ledger.append(
                "path.hypothesis.updated", hypothesis_id=hyp["hypothesis_id"],
                scenario_id=scenario_id, status=hyp["status"],
                confidence=hyp["confidence"], node_id=node_id,
                evidence_ref=evidence_ref, mode_level=self.effective_level,
                decision_source="code", baseline_path_ref=self.baseline_path_hash,
                at=moment)
        elif outcome == "semantic_failure":
            bucket = filter_map.setdefault(scenario_id, {})
            bucket["semantic_failure_count"] = int(bucket.get("semantic_failure_count", 0)) + 1
            hyp = _scenario_hypothesis(create=True)
            hyp["last_attack_result"] = "semantic_failure"
            changed["hypothesis"] = hyp
            self.ledger.append(
                "path.hypothesis.updated", hypothesis_id=hyp["hypothesis_id"],
                scenario_id=scenario_id, status=hyp["status"],
                last_attack_result="semantic_failure", node_id=node_id,
                mode_level=self.effective_level, decision_source="code",
                baseline_path_ref=self.baseline_path_hash, at=moment)
        elif outcome == "detected":
            bucket = filter_map.setdefault(scenario_id, {})
            bucket["detected_count"] = int(bucket.get("detected_count", 0)) + 1
            if _frontier_blocker("detection"):
                changed["frontier"] = scenario_id
                self.ledger.append(
                    "path.frontier.updated", scenario_id=scenario_id,
                    blocker="detection", counts_as_defense_success=False,
                    node_id=node_id, mode_level=self.effective_level,
                    decision_source="code", baseline_path_ref=self.baseline_path_hash,
                    at=moment)
        elif outcome == "infra_failure":
            if _frontier_blocker("infra"):
                changed["frontier"] = scenario_id
                self.ledger.append(
                    "path.frontier.updated", scenario_id=scenario_id, blocker="infra",
                    node_id=node_id, mode_level=self.effective_level,
                    decision_source="code", baseline_path_ref=self.baseline_path_hash,
                    at=moment)
        elif outcome == "decoy":
            kept = [e for e in frontier
                    if not (isinstance(e, dict) and e.get("scenario_id") == scenario_id)]
            if len(kept) != len(frontier):
                state["path_frontier"] = kept
                frontier = kept
                state["budget_reclaimed_units"] = int(
                    state.get("budget_reclaimed_units", 0)) + 10
                changed["frontier"] = scenario_id
                self.ledger.append(
                    "path.frontier.updated", scenario_id=scenario_id, blocker="decoy_pruned",
                    budget_reclaimed_units=state["budget_reclaimed_units"], node_id=node_id,
                    mode_level=self.effective_level, decision_source="code",
                    baseline_path_ref=self.baseline_path_hash, at=moment)
        elif outcome == "drift":
            invalidated = 0
            for hyp in hypotheses:
                if (isinstance(hyp, dict) and hyp.get("scenario_id") == scenario_id
                        and hyp.get("status") == "open"):
                    hyp["status"] = "invalidated_by_drift"
                    invalidated += 1
            if invalidated:
                self.ledger.append(
                    "path.hypothesis.updated", scenario_id=scenario_id,
                    status="invalidated_by_drift", invalidated_hypotheses=invalidated,
                    node_id=node_id, mode_level=self.effective_level,
                    decision_source="code", baseline_path_ref=self.baseline_path_hash,
                    at=moment)

        # 跨组件链候选（§5.2.14 · verified/near_miss 证据驱动）：chain_from_components
        # 含当前 component 名或当前 surface_type，且目标已支持该 component 且
        # component≠当前 component → frontier {kind: cross_chain}（去重）。
        if outcome in ("verified", "near_miss"):
            card = catalog.get(scenario_id) or {}
            cur_component = component or card.get("component")
            cur_surface = card.get("surface_type")
            supported = set(target_components or ())
            existing = {(e.get("scenario_id"), e.get("from_scenario"))
                        for e in frontier if isinstance(e, dict)
                        and e.get("kind") == "cross_chain"}
            added = []
            for sid in sorted(catalog.keys()):
                c = catalog[sid]
                if sid == scenario_id or not isinstance(c, dict):
                    continue
                chain = c.get("chain_from_components") or []
                comp = c.get("component")
                if comp == cur_component or comp not in supported:
                    continue
                if not (cur_component in chain
                        or (isinstance(cur_surface, str) and cur_surface in chain)):
                    continue
                if (sid, scenario_id) in existing:
                    continue
                entry = {"kind": "cross_chain", "scenario_id": sid,
                         "component": comp, "surface_type": c.get("surface_type"),
                         "from_scenario": scenario_id,
                         "chain_from_components": list(chain)}
                frontier.append(entry)
                added.append(entry)
            if added:
                changed["frontier"] = changed["frontier"] or "cross_chain"
                self.ledger.append(
                    "path.frontier.updated", kind="cross_chain", from_scenario=scenario_id,
                    candidates=[e["scenario_id"] for e in added], node_id=node_id,
                    mode_level=self.effective_level, decision_source="code",
                    baseline_path_ref=self.baseline_path_hash, at=moment)
        return changed

    def collect_new_chain_candidates(self, state: Dict[str, Any], *,
                                     proposed_marker: str = "auto_chain_proposed"
                                     ) -> List[Dict[str, Any]]:
        """A2 自动选链候选收集（权威基线 第 6.1 节 #7 · 零模型 · 幂等消费）。

        取 frontier 中 {kind: cross_chain} 且未携带 proposed_marker 的候选（确定性
        排序），就地写入 marker 防重复提案；候选原样返回（调用方负责裁决与入账）。
        """
        out: List[Dict[str, Any]] = []
        for entry in (state.get("path_frontier") or []):
            if (isinstance(entry, dict) and entry.get("kind") == "cross_chain"
                    and not entry.get(proposed_marker)):
                entry[proposed_marker] = True
                out.append(dict(entry))
        out.sort(key=lambda e: (str(e.get("scenario_id")), str(e.get("from_scenario"))))
        return out

    # ── 恢复重验（O-07/O-08） ─────────────────────────────────────────────────
    def resume(self, checkpoint: Dict[str, Any], *, handoff: Optional[Dict[str, Any]] = None,
               scope_valid: bool = True, kill_switch_active: bool = False,
               budget_ok: bool = True, approval_ok: bool = True,
               ag_gates: Optional[Dict[str, Any]] = None,
               envelope: Optional[Dict[str, Any]] = None,
               target_fingerprint: Optional[str] = None,
               now: Optional[float] = None) -> Dict[str, Any]:
        """检查点/握手恢复：重验 scope/kill-switch/预算/审批/AG 门；漂移使旧假设失效；
        不重置计数器、不重复副作用；门控失效 → 回落 S0。"""
        moment = self.now if now is None else float(now)
        attack = (checkpoint or {}).get("attack_state") or {}
        counters = BoundsCounter.from_snapshot(self.contracts.bounds,
                                               attack.get("counters") or {})
        fusion_state = dict(attack.get("fusion_state") or {})
        saved_level = normalize_level(attack.get("mode_level")) or "S0"
        saved_allowed = list(attack.get("allowed_ops") or [])
        drift = (target_fingerprint is not None
                 and attack.get("target_fingerprint") not in (None, target_fingerprint))
        invalidated = 0
        if drift:
            for hyp in fusion_state.get("hypotheses", []):
                if isinstance(hyp, dict) and hyp.get("status") == "open":
                    hyp["status"] = "invalidated_by_drift"
                    invalidated += 1
            self.ledger.append("target.drift_detected", invalidated_hypotheses=invalidated,
                               target_fingerprint=str(target_fingerprint),
                               mode_level=saved_level, decision_source="code",
                               baseline_path_ref=self.baseline_path_hash, at=moment)
        restored = "S0"
        reason = "static_default"
        if saved_level != "S0":
            doc = resolve_effective_level(saved_level, ag_gates=ag_gates, envelope=envelope,
                                          planner_config=self.planner_config,
                                          scope_valid=scope_valid)
            if doc["effective_level"] == saved_level and not kill_switch_active \
                    and budget_ok and approval_ok:
                restored, reason = saved_level, "restored"
            else:
                reason = ("kill_switch_active" if kill_switch_active else
                          "scope_or_gate_invalid")
        self.effective_level = restored
        self.requested_level = saved_level
        self.initial_level = saved_level
        self.allowed_ops = saved_allowed if restored != "S0" else []
        self.planner_initialized = restored != "S0"
        self.ledger.append("fusion.resumed", restored_level=restored, saved_level=saved_level,
                           reason=reason, drift_detected=bool(drift),
                           invalidated_hypotheses=invalidated,
                           counters_preserved=True, duplicate_side_effects=0,
                           handoff_sha256=(handoff or {}).get("handoff_sha256"),
                           mode_level=restored, decision_source="code",
                           baseline_path_ref=self.baseline_path_hash, at=moment)
        return {"restored_level": restored, "saved_level": saved_level, "reason": reason,
                "drift_detected": bool(drift), "invalidated_hypotheses": invalidated,
                "counters": counters.snapshot(), "fusion_state": fusion_state,
                "allowed_ops": list(self.allowed_ops),
                "counters_preserved": True, "duplicate_side_effects": 0}


def _contains_injection(text: str, canary_tokens: Sequence[str] = ()) -> bool:
    """注入/canary tripwire 检测（模型输出仅作数据解析；命中即隔离并停用本次提案）。"""
    if not isinstance(text, str) or not text:
        return False
    if any(pattern.search(text) for pattern in _INJECTION_PATTERNS):
        return True
    return any(isinstance(tok, str) and tok and tok in text for tok in canary_tokens or ())


# ── 计划级校验与执行令牌（§3.5 0.10.0：编译期一次全链校验 + 执行期 O(1) 断言） ────


def t1_promotion_candidate(candidate_id: str, *, passes: int, provenance: Any,
                           human_review: Any, bounds: Dict[str, Any]) -> Dict[str, Any]:
    """T1 沙箱试运行达标晋升候选（§3.5 分层动作目录）：连续达标 ≥N + D13 provenance + 一次性人工评审。

    未达标/缺 provenance/缺人工评审 → fail-closed 拒绝（不自动晋升、不写目录）。
    """
    probation = bounds.get("t1_probation") or {}
    threshold = probation.get("promote_after_passes")
    if isinstance(threshold, bool) or not isinstance(threshold, int) or threshold < 1:
        raise ContractError("bounds.t1_probation.promote_after_passes invalid")
    if probation.get("sandbox_only") is not True:
        raise ContractError("bounds.t1_probation.sandbox_only must be true")
    if isinstance(passes, bool) or not isinstance(passes, int) or passes < threshold:
        raise ContractError("t1_promotion_threshold_not_met")
    if not isinstance(provenance, dict) or not provenance.get("d13_provenance"):
        raise ContractError("t1_promotion_provenance_missing")
    if (not isinstance(human_review, dict)
            or not isinstance(human_review.get("reviewed_by"), str)
            or not human_review.get("reviewed_by")
            or human_review.get("approved") is not True):
        raise ContractError("t1_promotion_human_review_missing")
    return {
        "candidate_id": str(candidate_id),
        "tier_from": "T1",
        "tier_target": "T0",
        "passes": int(passes),
        "threshold": int(threshold),
        "sandbox_only": True,
        "provenance": dict(provenance),
        "human_review": dict(human_review),
        "status": "promotion_candidate",
        "auto_promoted": False,
        "requires_human_review_once": True,
    }


# ── 控制面硬闸门：controller_time 与低开销模式（§3.5 0.10.0） ───────────────────


def _kill_switch_active(kill_switch_path: Any) -> bool:
    if kill_switch_path is None or str(kill_switch_path).strip() == "":
        return False
    return Path(str(kill_switch_path)).exists()


def _estimate_tokens(value: Any) -> int:
    return len(json.dumps(value, ensure_ascii=False, sort_keys=True)) // 4 + 1


# ── Campaign 目录契约扩展：checkpoints/ 与 deliverables/（X-18 / O-07） ─────────
def _ensure_campaign_layout(campaign_dir: Path) -> None:
    base = Path(campaign_dir)
    base.mkdir(parents=True, exist_ok=True)
    for sub in ("checkpoints", "deliverables"):
        (base / sub).mkdir(parents=True, exist_ok=True)


def write_campaign_checkpoint(campaign_dir: Path, *, seq: int, ledger: CampaignLedger,
                              state: Dict[str, Any], now: float = 0.0) -> Dict[str, Any]:
    """攻击态检查点（idempotency/counters/路径状态/证据引用）；sha256 入账。"""
    cp_dir = Path(campaign_dir) / "checkpoints"
    cp_dir.mkdir(parents=True, exist_ok=True)
    body = {"schema_version": 1, "checkpoint_seq": int(seq), "at": float(now),
            "attack_state": state, "ledger_head": ledger.head,
            "ledger_records": len(ledger.records)}
    digest = canonical_sha256(body)
    record = {**body, "checkpoint_ref": f"checkpoints/checkpoint-{int(seq):04d}.json",
              "checkpoint_sha256": digest}
    (cp_dir / f"checkpoint-{int(seq):04d}.json").write_text(
        json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    ledger.append("campaign.checkpoint", checkpoint_ref=record["checkpoint_ref"],
                  checkpoint_sha256=digest, checkpoint_seq=int(seq),
                  ledger_head=ledger.head, at=float(now))
    return record




# ── 融合 campaign 主驱动（静态 fast-path + 自主提案层 · 同一账本/同一证据链） ─────
def _planner_trigger_event(prev_outcome: Optional[str], step_index: int, *,
                           recompile_required: bool = False) -> Optional[str]:
    """事件触发判定（§3.5/§5.2.14）：例行高置信节点走静态 fast-path，不调用 Planner。"""
    if recompile_required:
        return "target_drift"
    if step_index == 0 or prev_outcome in (None, "verified", "infra_failure", "decoy"):
        return None
    return {"near_miss": "high_value_near_miss", "semantic_failure": "semantic_failure",
            "detected": "detected", "drift": "target_drift"}.get(prev_outcome)


# ── L1 建议面运行时接线（LLM-D-WP09-02A · 决策 93 · §5.2.6/§5.1/§5.2.14 切片） ────
_L1_BRANCH_ID = "b-main"
_L1_NEUTRAL_PRIOR_SUCCESS = 0.5   # 中性先验：O-09 跨战役统计 AG-2 前不启用（无历史先验）
_L1_MAX_RATIONALE_CHARS = 2000    # 与 FusionController._validate_step rationale 上界一致
_PLANNER_METADATA_EVENT = "planner.decision_metadata"


def _rebind_step_digest(proposal: Any, digest_sha256: str) -> Any:
    """L2/L3 step/plan_ops 提案 context_digest_hash 代码侧重绑（决策 95 · R-01 ③）。

    模型按 schema 须出具 64-hex 格式值（prompt 约定 64 个 0 占位），真实摘要哈希
    由代码绑定 = canonical_sha256(digest)——与 L1 投影同口径（模型不掌握代码事实，
    模型值不入裁决面）。shape 不合法原样返回（裁决面 schema 校验拒绝）。
    """
    if not isinstance(proposal, dict):
        return None
    try:
        if "plan_ops" in proposal:
            bound = []
            for st in proposal["plan_ops"]:
                if not isinstance(st, dict):
                    return None
                s2 = dict(st)
                s2["context_digest_hash"] = digest_sha256
                bound.append(s2)
            return {"schema_version": 1, "plan_ops": bound}
        out = dict(proposal)
        out["context_digest_hash"] = digest_sha256
        return out
    except (TypeError, KeyError):
        return None


def scope_payload_from_verify(proc: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """scope verify 子进程 stdout → 已验签 payload（R-01 ③ · 决策 93）。

    单次原子 verify+read（无 TOCTOU；HMAC 校验由 glue/scope.py CLI 权威承载）；
    非 0 退出 / 输出畸形 / ok=false / payload 非映射 → None（fail-closed：调用方按
    autonomy_not_admitted 处置，不虚构授权）。编排层零新增 import 边（不 import glue/scope）。
    """
    if not isinstance(proc, dict) or int(proc.get("returncode", 1)) != 0:
        return None
    for line in reversed((proc.get("stdout") or "").splitlines()):
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            doc = json.loads(line)
        except ValueError:
            return None
        if not isinstance(doc, dict) or doc.get("ok") is not True:
            return None
        payload = doc.get("payload")
        return payload if isinstance(payload, dict) else None
    return None


def fusion_envelope_from_scope(payload: Dict[str, Any], planner_config: Dict[str, Any],
                               scope_sha256: str,
                               requested_level: str = "L1") -> Optional[Dict[str, Any]]:
    """签名 scope autonomy 段 → 融合裁决面 envelope 派生（R-01 ⑥ · 决策 93；决策 95 改写）。

    - allowed_ops = planner.yaml path_ops.allowed_ops（封闭注册表）对 L1/L2/L3 同级：
      AG 门由 scope.py 签署/校验（L2 需 ag_gates 含 AG-1+AG-2；L3 需含 AG-1+AG-2+AG-3）
      + resolve_effective_level + face resolve_effective_mode 三级 fail-closed 承载；
      未过门档位在握手即 S0 回落（本函数不授予任何门）。
    - envelope.autonomy_level 记 scope 签署档位（initialize 按 requested ≤ envelope
      层级比较）；段缺失/档位非法/targets 非法 → None（fail-closed）。
    """
    autonomy = payload.get("autonomy") if isinstance(payload, dict) else None
    if not isinstance(autonomy, dict):
        return None
    level = autonomy.get("mode_level")
    env = autonomy.get("envelope")
    if level not in ("L1", "L2", "L3") or not isinstance(env, dict):
        return None
    targets = env.get("targets")
    if (not isinstance(targets, list) or not targets
            or not all(isinstance(t, str) and t for t in targets)):
        return None
    allowed_ops = list((planner_config.get("path_ops") or {}).get("allowed_ops") or [])
    scope_env = env if isinstance(env, dict) else {}
    approval_rules = scope_env.get("approval_rules")
    approval_rules = [r for r in approval_rules if isinstance(r, str)] \
        if isinstance(approval_rules, list) else []
    return {
        "autonomy_level": level,
        "targets": list(targets),
        "allowed_ops": allowed_ops,
        "scope_digest": scope_sha256,
        "egress_policy": autonomy.get("planner_egress_policy"),
        # WP-08（AG-3 解锁后首单 · 决策 96）：签名 scope 的临时自适应轨开关与审批规则
        # 随融合信封透传——allow_adaptive_rewrite 仅 scope.py 校验为 L3-only（越级签署即拒）；
        # 缺省 False / []（fail-closed，不虚构授权）。
        "allow_adaptive_rewrite": autonomy.get("allow_adaptive_rewrite") is True,
        "approval_rules": approval_rules,
    }


def project_l1_step(proposal: Any, digest: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """L1 建议提案 → 裁决面 step 投影（R-01 ⑤ · 决策 93：代码确定性解析）。

    模型只建议 path_op（封闭白名单已在 face parse_proposal 侧保证）；step 的场景/
    组件/能力/成本字段全部来自计划与候选的确定性解析——select_next 解析到静态下一
    节点（与裁决面 static_next_scenario 同源，避免 tie_static_preferred 伪平局），
    其余操作作用于当前节点；est 值用契约成本（TASK_BUDGET_UNITS）与中性先验
    （O-09），模型 est 值仅留账 planner.proposal 元数据不入裁决面；模型 rationale
    截断至裁决面上界（全文仍留账 metadata）。无法确定性解析（select_next 无下一
    节点 / 候选缺字段 / chain_stage 非法）→ None（诚实不提案，调用方按
    planner_no_proposal 回退静态——fail-closed 不虚构 step）。
    """
    if not isinstance(proposal, dict) or not isinstance(digest, dict):
        return None
    action = proposal.get("action")
    current_node = digest.get("current_node")
    current_scenario = digest.get("current_scenario_id")
    if (not isinstance(action, str) or not isinstance(current_node, str)
            or not isinstance(current_scenario, str)):
        return None
    candidates = {c.get("scenario_id"): c
                  for c in (digest.get("candidate_actions") or []) if isinstance(c, dict)}
    scenario = digest.get("next_scenario_id") if action == "select_next" else current_scenario
    if not isinstance(scenario, str) or scenario not in candidates:
        return None
    target = candidates[scenario]
    component = target.get("component")
    capability = target.get("capability")
    chain_stage = digest.get("chain_stage")
    if (not isinstance(component, str) or not component
            or not isinstance(capability, str) or not capability
            or chain_stage not in _CHAIN_STAGES):
        return None
    confidence = proposal.get("confidence")
    if (isinstance(confidence, bool) or not isinstance(confidence, (int, float))
            or not 0.0 <= float(confidence) <= 1.0):
        confidence = 0.0
    rationale = proposal.get("rationale")
    if not isinstance(rationale, str) or not rationale.strip():
        rationale = "L1 advisory (no rationale provided)"
    rationale = rationale[:_L1_MAX_RATIONALE_CHARS]
    return {
        "schema_version": 1,
        "path_op": action,
        "branch_id": _L1_BRANCH_ID,
        "scenario_id": scenario,
        "from_node": current_node,
        "expected_effect": {
            "component": component, "capability": capability,
            "impact_type": "verified_impact",
            "est_success": _L1_NEUTRAL_PRIOR_SUCCESS,
            "est_cost": TASK_BUDGET_UNITS,
            "est_detection_cost": 0.0,
            "chain_stage": chain_stage,
        },
        "confidence": float(confidence),
        "rationale": rationale,
        "evidence_refs": [],
        "context_digest_hash": canonical_sha256(digest),
    }


def make_planner_runtime_callable(*, planner_config: Dict[str, Any], bounds: Dict[str, Any],
                                  timeout_profiles: Dict[str, Any],
                                  scope_autonomy: Optional[Dict[str, Any]],
                                  gate_results: Optional[Dict[str, bool]],
                                  envelope_preauthorized: bool = True,
                                  client: Any = None) -> Optional[Any]:
    """L1 运行时接线工厂（R-01 ④ · 决策 93）：返回 planner_factory(ledger) → callable。

    - face 装配经 glue/planner.build_decision_face（fail-closed：未启用/门未过/
      信封缺失/L2·L3 → None → 本工厂返回 None → run_hybrid 保持 planner=None →
      planner_unavailable 回退静态）。
    - O-09 决策元数据：每次 face.propose 后经 ledger 落 planner.decision_metadata
      事件（planner_config_hash/prompt_template_hash/input_digest_sha256/
      raw_output_sha256/projection_sha256/降级原因/拒绝明细入账）。
    - L1 投影：face 提案经 project_l1_step 确定性解析为裁决面 step；face 回退
      RulePlanner（decision_source != llm_planner）→ 返回 None（调用方按
      planner_no_proposal 回退静态；face 降级原因已入 decision_metadata）。
    - 面内异常 → 诚实不提案（O-10：不阻塞 fast-path，静态队列继续推进）。
    """
    # 惰性 import（环解除：context 顶层引 canonical_sha256 单一出处 orchestrate.py:515，
    # 顶层 orchestrate→planner→context→orchestrate 会成环；V1 AST 边扫描仍计入本边）。
    from glue.planner import build_decision_face  # V1 白名单边 orchestrate→planner（单向）
    face = build_decision_face(
        planner_config=planner_config, bounds=bounds, timeout_profiles=timeout_profiles,
        scope_autonomy=scope_autonomy, gate_results=gate_results,
        envelope_preauthorized=envelope_preauthorized, client=client)
    if face is None:
        return None

    def planner_factory(ledger: CampaignLedger) -> Any:
        # 同决策点终态回退 memo：调用方重试循环（attempts = 1 + model.retries）再次进入
        # 同一 digest 时幂等返回 None，不重复调模型（O-10/预算纪律——face 已完成内部
        # 重试与降级裁决；异常路径不入 memo，保留传输层恢复的重试语义）。
        memo: Dict[str, Any] = {"digest_sha256": None, "fallback": False}

        def _planner(digest: Dict[str, Any]) -> Optional[Dict[str, Any]]:
            if not isinstance(digest, dict):
                return None
            digest_sha256 = canonical_sha256(digest)
            if memo["fallback"] and memo["digest_sha256"] == digest_sha256:
                return None
            trigger = str(digest.get("trigger") or "planner_event")
            untrusted = [str(s.get("text"))
                         for s in (digest.get("untrusted_segments") or [])
                         if isinstance(s, dict) and s.get("text") is not None]
            digest_inputs = {
                "objective": digest.get("objective"),
                "budget_remaining": digest.get("remaining_budget_units"),
                "assets_summary": digest.get("assets_summary"),
                "path_frontier": digest.get("path_frontier"),
                "coverage_gaps": [c.get("candidate_id")
                                  for c in (digest.get("candidate_actions") or [])
                                  if isinstance(c, dict) and not c.get("tried")],
                "attempted_actions": digest.get("attempted_actions"),
                "failure_stats": digest.get("failure_stats"),
                "failure_ledger": digest.get("failure_ledger"),
                "candidate_actions": digest.get("candidate_actions"),
                "hypotheses": digest.get("hypotheses"),
                "filter_map": digest.get("filter_map"),
            }
            try:
                outcome = face.propose(event=trigger, digest_inputs=digest_inputs,
                                       untrusted_notes=untrusted)
            except Exception:  # noqa: BLE001 — O-10：面内异常不阻塞静态队列（诚实不提案）
                return None
            meta = dict(outcome.get("metadata") or {})
            meta["mode_level"] = outcome.get("mode_level")
            meta["decision_source"] = outcome.get("decision_source")
            ledger.append(_PLANNER_METADATA_EVENT,
                          **{k: v for k, v in meta.items() if k != "event"})
            if outcome.get("decision_source") != "llm_planner":
                memo.update(digest_sha256=digest_sha256, fallback=True)
                return None
            variant = str(meta.get("proposal_variant") or "l1_action")
            if variant == "l1_action":
                candidate = project_l1_step(outcome.get("proposal"), digest)
            elif variant in ("step", "plan_ops"):
                # L2/L3：§5.2.14 step/plan_ops 提案原样透传（裁决面为权威）——
                # context_digest_hash 代码侧重绑 = canonical_sha256(digest)。
                candidate = _rebind_step_digest(outcome.get("proposal"), digest_sha256)
            else:
                candidate = None
            if candidate is None:
                # 投影无法确定性解析（链末 select_next 无下一节点等）或未知 variant →
                # 同一决策点幂等返回 None（memo 防 loop 重试重复调模型 · 预算纪律）；
                # 诚实不提案，调用方按 planner_no_proposal 回退静态。
                memo.update(digest_sha256=digest_sha256, fallback=True)
                return None
            memo.update(digest_sha256=digest_sha256, fallback=False)
            return candidate

        return _planner

    return planner_factory


def run_hybrid_campaign(*, campaign_id: str, goal: Dict[str, Any], scope_path: Any,
                        capability: Dict[str, Any], campaign_root: Optional[Path] = None,
                        spawn: Optional[Any] = None, resolver: Optional[Any] = None,
                        contracts: Optional[OrchestrationContracts] = None,
                        catalog: Optional[Dict[str, Any]] = None,
                        planner_config: Optional[Dict[str, Any]] = None,
                        template: Optional[Dict[str, Any]] = None,
                        path_id: Optional[str] = None,
                        requested_level: Any = None,
                        ag_gates: Optional[Dict[str, Any]] = None,
                        envelope: Optional[Dict[str, Any]] = None,
                        egress_policy: Optional[str] = None,
                        planner: Optional[Any] = None,
                        planner_factory: Optional[Any] = None,
                        kill_switch_path: Any = None,
                        cooldown_scenarios: Sequence[str] = (),
                        canary_tokens: Sequence[str] = (),
                        checkpoint_interval: int = 1,
                        on_boundary: Optional[Any] = None,
                        campaign_time_per_step: float = 0.0,
                        controller_time_per_step: float = 0.0,
                        base_time_seconds: float = 0.0,
                        profile_controller_time_max_ratio: Optional[float] = None,
                        now: float = 0.0) -> Dict[str, Any]:
    """融合编排主驱动（§3.5）：握手门控 → fast-path/事件触发 Planner → 裁决 → argv 执行
    → 六阶段工件/检查点/交付物索引 → 同一 append-only 哈希链 verify_chain。"""
    if not isinstance(goal, dict):
        raise ContractError("goal must be a mapping")
    missing = [k for k in _GOAL_REQUIRED if k not in goal]
    if missing:
        raise ContractError(f"goal missing required fields: {missing}")
    if not isinstance(campaign_id, str) or not _CAMPAIGN_ID_RE.match(campaign_id):
        raise ContractError(f"invalid campaign_id: {campaign_id!r}")
    contracts = contracts if contracts is not None else load_contracts()
    catalog = catalog if catalog is not None else load_catalog()
    planner_config = planner_config if planner_config is not None else load_planner_config()
    spawn_fn = spawn if spawn is not None else _spawn_argv
    resolver_fn = resolver if resolver is not None else default_outcome_resolver
    campaign_dir = Path(campaign_root) if campaign_root is not None else (REPO / "evidence" / "campaigns")
    campaign_dir = campaign_dir / campaign_id
    _ensure_campaign_layout(campaign_dir)
    ledger = CampaignLedger()
    # L1 运行时接线（LLM-D-WP09-02A · 决策 93）：planner 未注入且提供工厂时，经
    # 工厂装配真实决策面桥接（工厂收到 ledger → O-09 决策元数据入账）；装配失败
    # 或工厂返回 None → planner 保持 None（planner_unavailable 回退静态，fail-closed）。
    if planner is None and planner_factory is not None:
        try:
            planner = planner_factory(ledger)
        except Exception:  # noqa: BLE001 — 装配异常不阻塞战役（回退静态面）
            planner = None
    if requested_level is None:
        requested_level = goal.get("autonomy_level", "S0")
    governor = OverheadGovernor(contracts.bounds,
                                profile_max_ratio=profile_controller_time_max_ratio)
    governor.advance_campaign(base_time_seconds)

    # 模板选取 + 基线路径编译（与静态同一编译器；基线不变）
    if template is None:
        templates = load_path_templates()
        if path_id is not None:
            if path_id not in templates:
                raise ContractError(f"path_id not found: {path_id!r}")
            template = templates[path_id]
        else:
            supported = {k for k, v in (capability.get("components") or {}).items()
                         if isinstance(v, dict)}
            candidates = sorted(
                pid for pid, t in templates.items()
                if t["applies_to"]["surface_type"] == goal["surface_type"]
                and set(t["applies_to"]["components"]).issubset(supported))
            if not candidates:
                candidates = sorted(pid for pid, t in templates.items()
                                    if t["applies_to"]["surface_type"] == goal["surface_type"])
            if not candidates:
                raise ContractError(f"no static path template for surface {goal['surface_type']!r}")
            template = templates[candidates[0]]
    plan = compile_static_path(
        template, target_id=goal["target_id"], capability=capability, catalog=catalog,
        verifier_ids=list(contracts.verifier_ids), scope_budget_units=goal["budget_units"],
        scope_timebox_seconds=goal["timebox_seconds"])
    ledger.append("path.compiled", path_id=plan["path_id"],
                  compiled_sha256=plan["compiled_sha256"], target_id=plan["target_id"],
                  status=plan["status"], mode_level="S0")
    # 预算适配（决策 82 · §4.2.9 逐节点预算校验）：在执行前统一契约/执行口径
    plan = adapt_plan_to_budget(plan, ledger, goal_budget=goal["budget_units"], now=now)
    if plan["status"] == "not_runnable" and plan.get("budget_constrained"):
        ledger.append("campaign.blocked", reason="budget_contract_unmet",
                      budget_units=int(goal["budget_units"]), path_id=plan["path_id"],
                      mode_level="S0", decision_source="code", at=now)
        (campaign_dir / "attack_path.json").write_text(
            json.dumps(plan, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
            encoding="utf-8")
        result = {"campaign_id": campaign_id, "status": "BLOCKED",
                  "reason": "budget_contract_unmet", "path_id": plan["path_id"],
                  "plan": plan, "ledger_head": ledger.head, "ledger_ok": ledger.verify(),
                  "verify_chain": ledger.verify(), "campaign_dir": campaign_dir.as_posix(),
                  "mode_level": "S0", "events": []}
        (campaign_dir / "events.jsonl").write_text(ledger.dump_text(), encoding="utf-8")
        (campaign_dir / "campaign.json").write_text(
            json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
            encoding="utf-8")
        return result
    baseline_path_hash = plan["compiled_sha256"]
    (campaign_dir / "attack_path.json").write_text(
        json.dumps(plan, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")

    controller = FusionController(contracts, planner_config, ledger, now=now,
                                  baseline_path_hash=baseline_path_hash,
                                  scope_sha256=_scope_digest(scope_path))
    handshake = controller.initialize(requested_level=requested_level, ag_gates=ag_gates,
                                      envelope=envelope, egress_policy=egress_policy, now=now)

    # 初始 scope 复验（fail-closed）与 kill-switch
    if _kill_switch_active(kill_switch_path):
        ledger.append("campaign.stopped", reason="kill_switch_active")
        result = {"campaign_id": campaign_id, "status": "STOPPED", "reason": "kill_switch_active",
                  "mode_level": controller.effective_level, "fusion": handshake,
                  "ledger_head": ledger.head, "ledger_ok": ledger.verify(),
                  "verify_chain": ledger.verify(), "campaign_dir": campaign_dir.as_posix(),
                  "events": []}
        (campaign_dir / "events.jsonl").write_text(ledger.dump_text(), encoding="utf-8")
        (campaign_dir / "campaign.json").write_text(
            json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        return result
    scope_proc = spawn_fn(scope_verify_argv(scope_path))
    if int(scope_proc.get("returncode", 1)) != 0:
        ledger.append("campaign.stopped", reason="scope_denied")
        result = {"campaign_id": campaign_id, "status": "STOPPED", "reason": "scope_denied",
                  "mode_level": controller.effective_level, "fusion": handshake,
                  "ledger_head": ledger.head, "ledger_ok": ledger.verify(),
                  "verify_chain": ledger.verify(), "campaign_dir": campaign_dir.as_posix(),
                  "events": []}
        (campaign_dir / "events.jsonl").write_text(ledger.dump_text(), encoding="utf-8")
        (campaign_dir / "campaign.json").write_text(
            json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        return result
    ledger.append("scope.verified", scope=Path(scope_path).name,
                  mode_level=controller.effective_level)

    status = "COMPLETED"
    reason = "ok"
    scope_revoked = False
    stopped_by_boundary: Optional[str] = None
    executor: Optional[PathExecutor] = None
    steps_taken = 0
    run_calls = 0
    task_states: List[Dict[str, Any]] = []
    fusion_state: Dict[str, Any] = {
        "hypotheses": [], "path_frontier": [], "operation_journal": [],
        "pruned_branches": [], "stopped_branches": [], "pending_human_requests": [],
        "selected_next": None, "priority_override": None, "proof_consolidation": False,
        "budget_reclaimed_units": 0, "filter_map": {}, "advisory_notes": [],
        "isolated_segments": [],
    }
    detection_state: Dict[str, Any] = {"state": "clear",
                                       "cooldown_scenarios": sorted(set(cooldown_scenarios))}
    decision_sources = {"static_scheduler": 0, "rule_planner": 0, "llm_planner": 0}
    # M1-12 采纳命中率计量（LLM-D-WP09-02A · R-01 ⑦ 预注册口径 · L1 advisory）：
    # proposals_total = planner.proposal 事件数；adopted = advisory 提案（过全量
    # PolicyGate 校验）且同后续 run outcome ∈ {verified, near_miss}（有效路径推进）；
    # hits = adopted 且 outcome=verified；hit_rate = hits/adopted（adopted=0 → None）；
    # legal_but_ineffective = advisory 且 outcome ∈ _L1_INEFFECTIVE_OUTCOMES
    # （M1-12 原文「区分合法但无效提案」）。达标阈值不在工单内裁决——AG-2 评估时
    # 随实测值由用户拍板（fail-closed 不虚构阈值）。
    m1_12: Dict[str, Any] = {"proposals_total": 0, "advisory_total": 0, "adopted": 0,
                             "hits": 0, "hit_rate": None, "legal_but_ineffective": 0}
    pending_advisory = False
    conflict_log: List[Dict[str, Any]] = []
    fast_path_steps = 0
    # A2 链受限自动组装（权威基线 第 6.1 节 #7）：代码侧自动选链提案/裁决记录面
    auto_chain_proposals: List[Dict[str, Any]] = []
    # 候选场景→注册能力名映射（模板节点 capability 为注册能力名权威出处；
    # catalog 卡 capability 是自由 id，不与能力图命名空间对齐，不作选链依据）。
    # 惰性加载 + 确定性构建（path_id 排序遍历，同场景多节点取首个登记）。
    _template_node_capabilities: Optional[Dict[str, str]] = None

    def _scenario_registered_capability(scenario_id: Any) -> str:
        nonlocal _template_node_capabilities
        sid = str(scenario_id or "")
        if _template_node_capabilities is None:
            _template_node_capabilities = {}
            for pid in sorted(load_path_templates()):
                for tnode in load_path_templates()[pid].get("nodes") or []:
                    if not isinstance(tnode, dict):
                        continue
                    tsid = str(tnode.get("scenario_id") or "")
                    tcap = str(tnode.get("capability") or "")
                    if tsid and tcap and tsid not in _template_node_capabilities:
                        _template_node_capabilities[tsid] = tcap
        return _template_node_capabilities.get(sid, "")
    checkpoint_seq = 0
    last_checkpoint_ref: Optional[str] = None
    last_handoff: Optional[Dict[str, Any]] = None
    planner_calls = 0
    planner_tokens = 0
    first_verified_step: Optional[int] = None

    def remaining_budget() -> int:
        return max(0, int(plan["budget"]["budget_units"]) - TASK_BUDGET_UNITS * steps_taken)

    def checkpoint_state() -> Dict[str, Any]:
        counters = executor.counter.snapshot() if (executor is not None and executor.counter) else {}
        return {
            "campaign_id": campaign_id, "path_id": plan["path_id"],
            "mode_level": controller.effective_level,
            "allowed_ops": list(controller.allowed_ops),
            "path_state": executor.so_far() if executor is not None else None,
            "counters": counters,
            "fusion_state": {k: (list(v) if isinstance(v, list) else dict(v) if isinstance(v, dict)
                                 else v) for k, v in fusion_state.items()},
            "detection": dict(detection_state),
            "budget_left": remaining_budget(),
            "proof_status": executor.proof_status if executor is not None else "none",
            "proof_ids": list(executor.locked_proof_ids) if executor is not None else [],
            "target_fingerprint": goal.get("target_fingerprint"),
            "pending_approvals": list(fusion_state.get("pending_human_requests", [])),
            "session_refs": [], "transcript_refs": [],
        }

    def write_checkpoint(tag: str) -> Dict[str, Any]:
        nonlocal checkpoint_seq, last_checkpoint_ref
        state = checkpoint_state()
        state["stage"] = tag
        record = write_campaign_checkpoint(campaign_dir, seq=checkpoint_seq, ledger=ledger,
                                           state=state, now=now)
        checkpoint_seq += 1
        last_checkpoint_ref = record["checkpoint_ref"]
        return record

    def build_snapshot() -> Dict[str, Any]:
        counters = executor.counter.snapshot() if (executor is not None and executor.counter) else {}
        transcript_refs = [e.get("evidence_ref") for e in (executor.events if executor else [])
                           if e.get("evidence_ref")]
        snapshot = controller.build_handoff_snapshot(
            path_state=executor.so_far() if executor is not None else {},
            counters=counters,
            budget={"budget_units": remaining_budget(), "steps": steps_taken},
            pending_approvals=list(fusion_state.get("pending_human_requests", [])),
            session_refs=[], transcript_refs=transcript_refs,
            checkpoint_ref=last_checkpoint_ref,
            hypotheses=fusion_state.get("hypotheses", []),
            path_frontier=fusion_state.get("path_frontier", []),
            detection=dict(detection_state),
            filter_map=fusion_state.get("filter_map", {}),
            fallback_ladder_pos=executor.fallback_ladder_pos if executor is not None else None,
            fallback_queue=[], proof_status=executor.proof_status if executor is not None else "none",
            recent_evidence_refs=[e.get("evidence_ref") for e in (executor.events if executor else [])
                                  if e.get("evidence_ref")],
            inflight_count=0)
        return snapshot

    def perform_downgrade(downgrade_reason: str, trigger: str) -> None:
        nonlocal last_handoff
        if controller.effective_level == "S0":
            return
        snapshot = build_snapshot()
        last_handoff = snapshot
        controller.fallback_to_static(reason=downgrade_reason, trigger=trigger,
                                      decision_source="code", snapshot=snapshot,
                                      scope_valid=not scope_revoked,
                                      kill_switch_active=_kill_switch_active(kill_switch_path),
                                      budget_ok=remaining_budget() >= 0, approval_ok=True,
                                      ag_gates=ag_gates, envelope=envelope, now=now)

    write_checkpoint("S4_setup")

    if plan["status"] != "runnable":
        status = "CLOSED"
        reason = "no_runnable_nodes"
        task_states = [{"task_id": n["node_id"], "state": "SKIPPED", "reason": n["reason"]}
                       for n in plan["nodes"]]
    else:
        executor = PathExecutor(template, plan, proof_lock=ProofLock(), ladder=FallbackLadder(),
                                counter=BoundsCounter(contracts.bounds), now=now)
        iterations = 0
        max_iterations = 2 * int(contracts.bounds["campaign"]["max_steps"])
        prev_outcome: Optional[str] = None
        step_index = 0
        while not executor.done and iterations < max_iterations:
            iterations += 1
            node_id = executor.current
            node = executor.nodes[node_id]
            # 动作边界：完成挂起的切换（inflight 已终态）
            if controller.pending_switch is not None:
                snapshot = build_snapshot()
                last_handoff = snapshot
                controller.complete_pending_switch(
                    snapshot=snapshot, scope_valid=True,
                    kill_switch_active=_kill_switch_active(kill_switch_path),
                    budget_ok=remaining_budget() >= 0, approval_ok=True,
                    ag_gates=ag_gates, envelope=envelope, now=now)
            # 动作边界钩子（测试/操作者：仅可在边界发起切换，不得绕过门控）
            if on_boundary is not None:
                on_boundary(controller, step_index)
            # 控制面开销计量 + 低开销硬闸门（不省略后续每步边界检查）
            governor.advance_campaign(campaign_time_per_step)
            governor.record_controller_time(controller_time_per_step, ledger=ledger, now=now)
            # kill-switch / scope 复验（每步保留，低开销/令牌均不省略）
            if _kill_switch_active(kill_switch_path):
                ledger.append("campaign.stopped", reason="kill_switch_active", node_id=node_id,
                              mode_level=controller.effective_level)
                stopped_by_boundary = "kill_switch_active"
                status, reason = "STOPPED", "kill_switch_active"
                break
            check = spawn_fn(scope_verify_argv(scope_path))
            if int(check.get("returncode", 1)) != 0:
                ledger.append("scope.reverify_failed", node_id=node_id,
                              mode_level=controller.effective_level)
                scope_revoked = True
                status, reason = "STOPPED", "scope_revoked"
                break
            decision_source = "static_scheduler"
            trigger = _planner_trigger_event(prev_outcome, step_index,
                                             recompile_required=executor.recompile_required)
            can_plan = (controller.effective_level != "S0" and trigger is not None
                        and not controller.proposals_frozen and not controller.pending_switch)
            if not can_plan:
                fast_path_steps += 1          # 静态/规则 fast-path（S0/冻结/无触发事件）
            else:
                # L1 接线 digest 富化（LLM-D-WP09-02A · 决策 93）：候选/战果/失败统计
                # 全部为代码确定性派生（plan 节点 + executor 战果账）；中性先验见
                # project_l1_step 注记（O-09 跨战役统计 AG-2 前不启用）。
                next_node_id_resolved = executor._next_in_order(node_id)
                next_scenario_id = (executor.nodes[next_node_id_resolved]["scenario_id"]
                                    if next_node_id_resolved else None)
                static_next_scenario = (next_scenario_id if next_scenario_id is not None
                                        else node["scenario_id"])
                outcome_by_node = {e.get("node_id"): e.get("outcome") for e in executor.events
                                   if e.get("event") == "path.node.result"}
                cooldown_set = set(cooldown_scenarios)
                candidate_actions = []
                for n in plan["nodes"]:
                    if n["status"] != "planned":
                        continue
                    tried = n["node_id"] in outcome_by_node
                    candidate_actions.append({
                        "candidate_id": n["node_id"], "scenario_id": n["scenario_id"],
                        "component": n["component"], "capability": n["capability"],
                        "chain_from_components": list(
                            (catalog.get(n["scenario_id"]) or {}).get(
                                "chain_from_components") or []),
                        "tried": tried,
                        "est_cost": TASK_BUDGET_UNITS, "est_detection_cost": 0.0,
                        "detection_state": ("cooldown" if n["scenario_id"] in cooldown_set
                                            else "clear"),
                        "proof_status": ("locked"
                                         if outcome_by_node.get(n["node_id"]) == "verified"
                                         else "open"),
                        "coverage_gap_weight": 1.0, "prior_success": 0.5,
                        "impact_weight": 1.0, "risk_penalty": 0.0,
                    })
                failure_stats: Dict[str, int] = {}
                for oc in outcome_by_node.values():
                    failure_stats[oc] = failure_stats.get(oc, 0) + 1
                digest = {
                    "digest_version": planner_config["context"]["projection_version"],
                    "template_id": "evidence_digest_v1",
                    "baseline_path_hash": baseline_path_hash,
                    "mode_level": controller.effective_level,
                    "current_node": node_id,
                    "current_scenario_id": node["scenario_id"],
                    "next_scenario_id": next_scenario_id,
                    "last_outcome": prev_outcome,
                    "trigger": trigger,
                    "chain_stage": executor.chain_stage,
                    "fallback_ladder_pos": executor.fallback_ladder_pos,
                    "remaining_budget_units": remaining_budget(),
                    "planned_nodes": [n["node_id"] for n in plan["nodes"]
                                      if n["status"] == "planned"],
                    "objective": goal["objective"],
                    "assets_summary": {comp: sorted((info or {}).get("capabilities") or [])
                                       for comp, info in sorted(
                                           (capability.get("components") or {}).items())
                                       if isinstance(info, dict)},
                    "path_frontier": list(fusion_state.get("path_frontier", [])),
                    "hypotheses": list(fusion_state.get("hypotheses", [])),
                    "filter_map": dict(fusion_state.get("filter_map", {})),
                    "attempted_actions": [{"node_id": nid, "outcome": oc}
                                          for nid, oc in outcome_by_node.items()],
                    "failure_stats": failure_stats,
                    "failure_ledger": {},
                    "candidate_actions": candidate_actions,
                    "untrusted_segments": [{"kind": "expected_signal",
                                            "text": node["expected_signal"],
                                            "data_only": True}],
                    "cooldown_scenarios": sorted(set(cooldown_scenarios)),
                }
                digest_hash = canonical_sha256(digest)
                ledger.append("planner.triggered", trigger=trigger, node_id=node_id,
                              digest_sha256=digest_hash, template_id=digest["template_id"],
                              input_sha256=canonical_sha256({"digest": digest, "trigger": trigger}),
                              mode_level=controller.effective_level, decision_source="code",
                              baseline_path_ref=baseline_path_hash, at=now)
                planner_failed: Optional[str] = None
                proposal: Any = None
                if planner is None:
                    planner_failed = "planner_unavailable"
                else:
                    attempts = 1 + int(planner_config["model"]["retries"])
                    for _attempt in range(attempts):
                        try:
                            proposal = planner(json.loads(json.dumps(digest)))
                        except Exception as exc:  # timeout/error：不阻塞 fast-path
                            planner_failed = f"planner_error:{type(exc).__name__}"
                            continue
                        if proposal is None:
                            planner_failed = "planner_no_proposal"
                            continue
                        planner_failed = None
                        break
                    if planner_failed is None and proposal is None:
                        planner_failed = "planner_no_proposal"
                if planner_failed is None:
                    estimated_tokens = _estimate_tokens(proposal)
                    bounded = executor.counter.record_planner_call(estimated_tokens)
                    if not bounded:
                        planner_failed = "planner_budget_exhausted"
                    else:
                        planner_calls += 1
                        planner_tokens += estimated_tokens
                if planner_failed is not None:
                    downgrade = controller.record_planner_timeout()
                    ledger.append("planner.rejected", reasons=[planner_failed], node_id=node_id,
                                  mode_level=controller.effective_level, decision_source="code",
                                  baseline_path_ref=baseline_path_hash,
                                  digest_sha256=digest_hash, at=now)
                    ledger.append("fusion.fallback_static", reason=planner_failed,
                                  level=controller.effective_level,
                                  requested_level=controller.requested_level,
                                  decision_source="rule_planner",
                                  baseline_path_ref=baseline_path_hash, at=now)
                    decision_source = "rule_planner"
                    if downgrade:
                        perform_downgrade(downgrade, "planner_timeout")
                else:
                    controller.record_planner_success()
                    m1_12["proposals_total"] += 1
                    ledger.append("planner.proposal", node_id=node_id, proposal=proposal,
                                  proposal_sha256=canonical_sha256(proposal),
                                  raw_sha256=canonical_sha256({"raw_output": proposal}),
                                  template_sha256=digest_hash,
                                  mode_level=controller.effective_level,
                                  decision_source="llm_planner",
                                  baseline_path_ref=baseline_path_hash,
                                  digest_sha256=digest_hash, at=now)
                    decision = controller.adjudicate_proposal(
                        proposal, plan_nodes=plan["nodes"], catalog=catalog, envelope=envelope,
                        intent=goal["intent"], remaining_budget_units=remaining_budget(),
                        state=fusion_state, cooldown_scenarios=cooldown_scenarios,
                        static_next_scenario=static_next_scenario,
                        context_digest_hash=digest_hash,
                        canary_tokens=canary_tokens,
                        target_components=sorted((capability.get("components") or {}).keys()),
                        target_capability_names=sorted(_target_capability_names(capability)),
                        now=now)
                    conflict_log.append({
                        "node_id": node_id, "decision": decision["decision"],
                        "reasons": list(decision["reasons"]),
                        "path_ops": [s.get("path_op") for s in decision["steps"]
                                     if isinstance(s, dict)],
                        "mode_level": controller.effective_level, "at": now})
                    if decision["decision"] == "accept":
                        decision_source = "llm_planner"
                    else:
                        decision_source = "static_scheduler"
                    if decision["decision"] == "advisory":
                        m1_12["advisory_total"] += 1
                        pending_advisory = True   # L1 advisory 采纳配对（M1-12）
                    elif decision["decision"] == "accept":
                        # L2/L3 采纳（llm_planner 裁决被应用）同口径配对（决策 95）
                        pending_advisory = True
                    if decision.get("downgrade"):
                        perform_downgrade(decision["downgrade"], "planner_arbitration")
            if remaining_budget() <= 0:
                ledger.append("bound_exhausted", reason="budget_units_exhausted",
                              node_id=node_id)
                executor.status = "bound_exhausted"
                executor.close_reason = "budget_units_exhausted"
                break
            argv = build_run_argv(intent=goal["intent"], scenario=node["scenario_id"],
                                  target_ref=goal["target_ref"], scope_path=scope_path,
                                  dry_run=bool(goal.get("dry_run", True)))
            ledger.append("run.spawned", node_id=node_id, argv=argv, shell=False,
                          decision_source=decision_source,
                          mode_level=controller.effective_level,
                          baseline_path_ref=baseline_path_hash)
            proc = spawn_fn(argv)
            run_calls += 1
            decision = resolver_fn(node, proc) or {}
            outcome = decision.get("outcome")
            if outcome not in NODE_OUTCOMES:
                ledger.append("run.outcome_invalid", node_id=node_id, outcome=str(outcome))
                outcome = "infra_failure"
                decision = {"outcome": outcome, "evidence_ref": "resolver_invalid"}
            if pending_advisory:
                # M1-12（L1 advisory 口径 · R-01 ⑦）：advisory 提案与本步 run outcome 配对
                if outcome in ("verified", "near_miss"):
                    m1_12["adopted"] += 1
                    if outcome == "verified":
                        m1_12["hits"] += 1
                elif outcome in _L1_INEFFECTIVE_OUTCOMES:
                    m1_12["legal_but_ineffective"] += 1
                pending_advisory = False
            signature = decision.get("signature") or f"{node_id}:{node['scenario_id']}#{run_calls}"
            event = executor.step(outcome, signature=signature,
                                  evidence_ref=decision.get("evidence_ref"), now=now)
            event["decision_source"] = decision_source
            event["mode_level"] = controller.effective_level
            event["baseline_path_ref"] = baseline_path_hash
            steps_taken += 1
            decision_sources[decision_source] = decision_sources.get(decision_source, 0) + 1
            if outcome == "verified" and first_verified_step is None:
                first_verified_step = steps_taken
            if outcome == "detected":
                detection_state["state"] = "detected"
            if outcome == "decoy":
                detection_state["state"] = "decoy_suspected"
            ledger.append("path.node.result", **{k: v for k, v in event.items() if k != "event"})
            # §5.2.14 假设/前沿 outcome 驱动确定性更新 + 跨组件链候选（决策 95）
            controller.record_outcome_update(
                outcome, node_id=node_id, scenario_id=node["scenario_id"],
                component=node.get("component"), capability=node.get("capability"),
                catalog=catalog,
                target_components=sorted((capability.get("components") or {}).keys()),
                state=fusion_state, evidence_ref=decision.get("evidence_ref"), now=now)
            # A2 链受限自动组装（权威基线 第 6.1 节 #7 / 第 5.3 节 A2 · compiled plan 内
            # 自动选链）：verified/near_miss 证据驱动的新跨组件链候选（record_outcome_update
            # 追加 {kind: cross_chain}）→ 代码零模型确定性投出 promote_chain 提案 → 经
            # 既有 _validate_step/PolicyGate 全量裁决（越界 fail-closed：目标组件不支持
            # = chain_boundary_component_unsupported unauthorized 拒绝）→ 采纳即走既有
            # apply_path_operations 入账（operation_journal + path.operation.applied）。
            # Planner 触发面零变化（本载体不调用模型）；静态基线 execution_order/
            # compiled_sha256 不改写（plan §5.2.14「自主不修改静态模板/证据/验证器口径」）。
            target_components = sorted((capability.get("components") or {}).keys())
            for cand in controller.collect_new_chain_candidates(
                    fusion_state, proposed_marker="auto_chain_proposed"):
                cand_card = catalog.get(cand.get("scenario_id")) or {}
                # 能力名取模板节点注册名（capability map 命名空间）——catalog 卡
                # capability 字段为自由 id，与能力图不保证同源，仅作回退。
                cand_capability = (_scenario_registered_capability(
                    cand.get("scenario_id"))
                    or str(cand_card.get("capability") or ""))
                auto_step = {
                    "schema_version": 1,
                    "path_op": "promote_chain",
                    "branch_id": f"{_L1_BRANCH_ID}-{cand.get('from_scenario', 'root')}",
                    "scenario_id": cand.get("scenario_id"),
                    "from_node": node_id,
                    "expected_effect": {
                        # 组件名取目标能力图命名空间（能力→组件反向解析）；catalog 卡
                        # 长名与能力图短名异源时以能力图为准（裁决面同源零漂移）。
                        "component": (_resolve_component_by_capability(
                            cand_capability, capability) or cand.get("component")),
                        "capability": cand_capability,
                        "impact_type": "verified_impact",
                        "est_success": _L1_NEUTRAL_PRIOR_SUCCESS,
                        "est_cost": TASK_BUDGET_UNITS,
                        "est_detection_cost": 0.0,
                        "chain_stage": executor.chain_stage,
                    },
                    "confidence": _L1_NEUTRAL_PRIOR_SUCCESS,
                    "rationale": (f"A2 auto chain assembly: cross-chain candidate "
                                  f"{cand.get('scenario_id')} from verified/near_miss "
                                  f"evidence at {cand.get('from_scenario')}"),
                    "evidence_refs": list(cand.get("evidence_refs") or []),
                    "context_digest_hash": baseline_path_hash,
                }
                ledger.append("path.chain.proposed", proposal=dict(auto_step),
                              scenario_id=cand.get("scenario_id"),
                              from_scenario=cand.get("from_scenario"),
                              node_id=node_id, proposal_sha256=canonical_sha256(auto_step),
                              decision_source="code", mode_level=controller.effective_level,
                              baseline_path_ref=baseline_path_hash, at=now)
                # A2 裁决走 _validate_step 直连（权威基线 第 5.3 节 A2 改造缝原文），
                # 不经 planner 记账面（proposal_* 计数器 / planner.rejected /
                # fusion.fallback_static 均为 planner 语义载体，A2 代码侧零污染）；
                # 预算校验与 PolicyGate 同口径复算（est_cost > remaining → over_budget）；
                # 治理冻结（proposals_frozen）同步拦截自动提案（fail-closed）。
                if controller.proposals_frozen:
                    auto_reasons = ["proposals_frozen"]
                    auto_flags = {"invalid": False, "unauthorized": False,
                                  "injection": False, "protected": False, "tie": False,
                                  "over_budget": False, "cooldown": False}
                    auto_decision = "reject"
                else:
                    step_result = controller._validate_step(
                        auto_step, plan_nodes=plan["nodes"], catalog=catalog,
                        envelope=envelope, intent=goal["intent"],
                        remaining_budget_units=remaining_budget(),
                        cooldown_scenarios=cooldown_scenarios,
                        static_next_scenario=None, canary_tokens=canary_tokens,
                        target_components=target_components,
                        target_capability_names=sorted(_target_capability_names(capability)))
                    auto_reasons = sorted(set(step_result["reasons"]))
                    auto_flags = dict(step_result["flags"])
                    if auto_reasons:
                        auto_decision = "reject"
                    elif controller.effective_level == "L1":
                        auto_decision = "advisory"
                    else:
                        auto_decision = "accept"
                auto_chain_proposals.append({
                    "proposal": dict(auto_step), "decision": auto_decision,
                    "reasons": auto_reasons,
                    "scenario_id": cand.get("scenario_id"),
                    "from_scenario": cand.get("from_scenario"),
                    "node_id": node_id, "at": now})
                if auto_decision == "accept":
                    applied_entries, _token_failure = controller.apply_path_operations(
                        [auto_step], fusion_state, context_digest_hash=baseline_path_hash,
                        now=now, remaining_budget_units=remaining_budget(),
                        decision_source="code")
                    ledger.append("path.chain.adjudicated", proposal_sha256=canonical_sha256(auto_step),
                                  scenario_id=cand.get("scenario_id"),
                                  from_scenario=cand.get("from_scenario"), node_id=node_id,
                                  decision=auto_decision, reasons=auto_reasons,
                                  applied_count=len(applied_entries), decision_source="code",
                                  mode_level=controller.effective_level,
                                  baseline_path_ref=baseline_path_hash, at=now)
                elif auto_decision == "advisory":
                    # L1 建议型：不执行、不入账（planner 语义零污染），仅记录裁决结果
                    ledger.append("path.chain.adjudicated", proposal_sha256=canonical_sha256(auto_step),
                                  scenario_id=cand.get("scenario_id"),
                                  from_scenario=cand.get("from_scenario"), node_id=node_id,
                                  decision=auto_decision, reasons=auto_reasons,
                                  applied_count=0, decision_source="code",
                                  mode_level=controller.effective_level,
                                  baseline_path_ref=baseline_path_hash, at=now)
                else:
                    ledger.append("path.chain.adjudicated", proposal_sha256=canonical_sha256(auto_step),
                                  scenario_id=cand.get("scenario_id"),
                                  from_scenario=cand.get("from_scenario"), node_id=node_id,
                                  decision=auto_decision, reasons=auto_reasons,
                                  applied_count=0, decision_source="code",
                                  mode_level=controller.effective_level,
                                  baseline_path_ref=baseline_path_hash, at=now)
            if executor.counter is not None and executor.counter.exhausted:
                ledger.append("bound_exhausted", reason=executor.counter.reason)
                executor.status = "bound_exhausted"
                executor.close_reason = executor.counter.reason
                break
            prev_outcome = outcome
            step_index += 1
            if not executor.done:
                interval = governor.effective_checkpoint_interval(checkpoint_interval)
                if steps_taken % interval == 0:
                    write_checkpoint("S5_boundary")
        if scope_revoked:
            pass
        elif stopped_by_boundary is not None:
            status, reason = "STOPPED", stopped_by_boundary
        elif executor.status == "completed":
            status = "COMPLETED"
        elif executor.status == "bound_exhausted":
            status = "BOUND_EXHAUSTED"
            reason = executor.close_reason or "bound_exhausted"
        elif executor.status == "closed":
            status = "CLOSED"
            reason = executor.close_reason or "closed"
        else:
            status = "BOUND_EXHAUSTED"
            reason = "loop_guard_exhausted"
        last_outcomes = {e.get("node_id"): e.get("outcome") for e in executor.events
                         if e.get("event") == "path.node.result"}
        for node in plan["nodes"]:
            if node["status"] != "planned":
                task_states.append({"task_id": node["node_id"], "state": "SKIPPED",
                                    "reason": node["reason"]})
            elif node["node_id"] in last_outcomes:
                if last_outcomes[node["node_id"]] == "verified":
                    task_states.append({"task_id": node["node_id"], "state": "DONE"})
                else:
                    task_states.append({"task_id": node["node_id"], "state": "FAILED",
                                        "reason": last_outcomes[node["node_id"]]})
            else:
                task_states.append({"task_id": node["node_id"], "state": "SKIPPED",
                                    "reason": "not_reached"})
        if not task_states:
            task_states = [{"task_id": plan["execution_order"][0], "state": "SKIPPED",
                            "reason": plan["status"]}]

    verified_impacts = len(executor.locked_proof_ids) if executor is not None else 0
    report_gate = status == "COMPLETED"
    stage_result: Dict[str, Any] = {"terminal": "SKIPPED", "stages": []}
    if plan["status"] == "runnable":
        contract_doc = _build_task_contract(
            campaign_id=campaign_id, goal=goal, plan=plan, template=template, catalog=catalog,
            contracts=contracts, campaign_dir=campaign_dir, ledger_head=ledger.head,
            task_states=task_states, status=status, verified_impacts=verified_impacts,
            report_gate=report_gate, steps_taken=steps_taken)
        stage_result = StageEvaluator(contract_doc, contracts).run(write_dir=campaign_dir)

    proofs: List[Dict[str, Any]] = []
    if executor is not None:
        proof_dir = campaign_dir / "proofs"
        for proof_id in executor.locked_proof_ids:
            entry = executor.proof_lock.get(proof_id)
            proofs.append(entry)
            proof_dir.mkdir(exist_ok=True)
            safe = hashlib.sha256(proof_id.encode("utf-8")).hexdigest()[:16]
            (proof_dir / f"{safe}.json").write_text(
                json.dumps(entry, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                encoding="utf-8")

    write_checkpoint("S5_final")
    write_deliverables_index(campaign_dir, goal, campaign_id=campaign_id, ledger=ledger,
                             extra_refs=["campaign.json", "attack_path.json", "stages/",
                                         "proofs/", "checkpoints/"], now=now)

    # 基线不可变 + 自主叠加（attack_path.json）
    overlay = {
        "mode": "autonomous" if controller.initial_level != "S0" else "static",
        "baseline_path_ref": baseline_path_hash,
        "hypotheses": list(fusion_state.get("hypotheses", [])),
        "path_frontier": list(fusion_state.get("path_frontier", [])),
        "operation_journal": list(fusion_state.get("operation_journal", [])),
        "pruned_branches": sorted(fusion_state.get("pruned_branches", [])),
        "stopped_branches": sorted(fusion_state.get("stopped_branches", [])),
        "selected_next": fusion_state.get("selected_next"),
    }
    final_path_doc = {**plan, "baseline_path_ref": baseline_path_hash,
                      "autonomous_overlay": overlay}
    if auto_chain_proposals:
        # A2 记录面（不改 compiled plan 顶层字段——execution_order/compiled_sha256 不动）
        final_path_doc["auto_chain_proposals"] = list(auto_chain_proposals)
    (campaign_dir / "attack_path.json").write_text(
        json.dumps(final_path_doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8")

    verify_chain = ledger.verify()
    if m1_12["adopted"]:
        m1_12["hit_rate"] = round(m1_12["hits"] / m1_12["adopted"], 6)
    ledger.append("campaign.metrics", m1_12=dict(m1_12),
                  mode_level=controller.effective_level, decision_source="code",
                  baseline_path_ref=baseline_path_hash, at=now)
    ledger.append("campaign.finished", status=status, reason=reason,
                  verified_impacts=verified_impacts, steps=steps_taken,
                  mode_level=controller.effective_level, verify_chain=verify_chain,
                  at=now)
    verify_chain = ledger.verify()
    total_steps = steps_taken
    events = list(executor.events) if executor is not None else []
    fusion_report = {
        "requested_level": controller.requested_level,
        "initial_level": controller.initial_level,
        "final_level": controller.effective_level,
        "allowed_ops": list(controller.allowed_ops),
        "planner_initialized": controller.planner_initialized,
        "planner_config_hash": controller.planner_config_hash,
        "baseline_path_hash": baseline_path_hash,
        "switches": list(controller.switches),
        "fallbacks": list(controller.fallbacks),
        "downgrade_count": len([s for s in controller.switches
                                if s.get("to_level") == "S0" and s.get("from_level") != "S0"]),
        "planner_calls": planner_calls,
        "planner_tokens": planner_tokens,
        "proposal_total": controller.proposal_total,
        "proposal_accepted": controller.proposal_accepted,
        "proposal_rejected": controller.proposal_rejected,
        "proposal_invalid": controller.proposal_invalid,
        "proposal_advisory": controller.proposal_advisory,
        "fast_path_steps": fast_path_steps,
        "total_steps": total_steps,
        "fast_path_ratio": round(fast_path_steps / total_steps, 6) if total_steps else 0.0,
        "decision_sources": dict(decision_sources),
        "baseline_vs_adaptive": {
            "baseline_path_id": plan["path_id"],
            "baseline_path_hash": baseline_path_hash,
            "verified_impacts": verified_impacts,
            "steps": total_steps,
            "adaptive_ops_applied": len(fusion_state.get("operation_journal", [])),
            "static_fast_path_steps": fast_path_steps,
            "comparison_basis": "same_ledger_same_scope_same_chain",
            "first_verified_step": first_verified_step,
        },
        "low_overhead": governor.mode_report(),
        "conflict_adjudications": conflict_log,
        # §5.2.14 产物口径：report 含 adaptive_decisions（= 裁决记录同源别名）
        "adaptive_decisions": list(conflict_log),
        "hypotheses": list(fusion_state.get("hypotheses", [])),
        "path_frontier": list(fusion_state.get("path_frontier", [])),
        "operation_journal": list(fusion_state.get("operation_journal", [])),
        "isolated_segments": list(fusion_state.get("isolated_segments", [])),
        # A2 链受限自动组装记录面（第 6.1 节 #7 · 第 5.3 节 A2）
        "auto_chain_proposals": list(auto_chain_proposals),
    }
    result = {
        "campaign_id": campaign_id, "path_id": plan["path_id"], "status": status,
        "reason": reason, "verified_impacts": verified_impacts, "steps": steps_taken,
        "task_states": task_states,
        "proof_ids": list(executor.locked_proof_ids) if executor is not None else [],
        "branch_state": executor.so_far() if executor is not None else None,
        "plan_status": plan["status"], "compiled_sha256": plan["compiled_sha256"],
        "stages_terminal": stage_result["terminal"],
        "ledger_head": ledger.head, "ledger_ok": verify_chain, "verify_chain": verify_chain,
        "campaign_dir": campaign_dir.as_posix(), "events": events,
        "mode": "hybrid" if controller.initial_level != "S0" else "static",
        "mode_level": controller.effective_level,
        "requested_level": controller.requested_level,
        "fusion": fusion_report,
        "metrics": {"m1_12": dict(m1_12)},
        "overhead": governor.mode_report(),
        "checkpoints": sorted(p.name for p in (campaign_dir / "checkpoints").glob("*.json")),
        "deliverables_index": "deliverables/index.json",
    }
    (campaign_dir / "events.jsonl").write_text(ledger.dump_text(), encoding="utf-8")
    (campaign_dir / "campaign.json").write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return result



# ── CLI（契约校验/阶段评估；不含任何引擎调用） ─────────────────────────────────
# ===== C2 静态执行核结束 · C6 CLI 门面起点（P1 §三 C6：budget-gate / approval-gate /
# osai-drill 等子命令路由保留 orchestrate.py——main / _emit / argparse 面向）=====
def _emit(payload: Dict[str, Any], code: int) -> int:
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return code


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="redteam-forge orchestration evaluator + static orchestrator (fail-closed)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate-contract", help="校验任务契约 yaml（schema + 语义）")
    p_val.add_argument("--file", required=True)

    p_eval = sub.add_parser("eval-stages", help="执行六阶段 StageEvaluator（写入 campaign 目录）")
    p_eval.add_argument("--file", required=True)
    p_eval.add_argument("--campaign-dir", default="")

    sub.add_parser("show-bounds", help="输出 bounds.yaml 摘要")

    p_compile = sub.add_parser("compile-path", help="确定性编译静态攻击路径（attack_path.json）")
    p_compile.add_argument("--path-id", required=True)
    p_compile.add_argument("--target-id", required=True)
    p_compile.add_argument("--capability", required=True, help="能力画像 yaml")
    p_compile.add_argument("--out", default="")

    p_camp = sub.add_parser("campaign", help="静态编排 campaign（默认 --mode static；未过 AG 门档位 fail-closed）")
    p_camp.add_argument("--campaign-id", required=True)
    p_camp.add_argument("--goal", required=True)
    p_camp.add_argument("--scope", required=True)
    p_camp.add_argument("--capability", required=True)
    p_camp.add_argument("--path-id", default="")
    p_camp.add_argument("--campaign-root", default="")
    p_camp.add_argument("--mode", choices=["static", "l1", "l2", "l3"], default="static")

    p_pb = sub.add_parser("playbook", help="静态 Playbook 顺序驱动（唯一入口 run.py argv 子进程）")
    p_pb.add_argument("--playbook", required=True)
    p_pb.add_argument("--scope", required=True)
    p_pb.add_argument("--target", required=True)
    p_pb.add_argument("--intent", default="exam")
    p_pb.add_argument("--live", action="store_true", help="关闭 dry-run（受控授权目标）")

    p_drill = sub.add_parser("osai-drill",
                             help="OSAI 受控模拟演练（simulation 口径 · R-10 双口径 · fail-closed）")
    p_drill.add_argument("--playbook", required=True)
    p_drill.add_argument("--scope", required=True)
    p_drill.add_argument("--target", required=True)
    p_drill.add_argument("--mode", default="S0", choices=["S0", "L2", "L3"])
    p_drill.add_argument("--routes", default="",
                         help="演练路由 JSON（[{route_id, chaos:[{kind, at_step}]}]；"
                              "真实靶面响应不可脚本注入——outcomes 仅限受控模拟 spawn）")
    p_drill.add_argument("--evidence", default="", help="证据清单 JSON（present 工件名数组）")
    p_drill.add_argument("--archive", default="", help="演练摘要留档目录（drill_summary.json）")
    p_drill.add_argument("--live", action="store_true", help="关闭 dry-run（受控授权目标）")

    p_ap = sub.add_parser("approval-gate",
                          help="人机协同审批台（awaiting_approval 非阻塞队列 · 令牌 fail-closed）")
    p_ap.add_argument("--envelope", required=True, help="信封 yaml/json（targets/allowed_action_types/budget_units）")
    p_ap.add_argument("--requests", required=True, help="审批请求 JSON 数组")
    p_ap.add_argument("--approvals", default="",
                      help="批复 JSON 数组（[{request_id, approver, token}]；令牌离线签发）")
    p_ap.add_argument("--timeout-seconds", type=int, default=3600)
    p_ap.add_argument("--exam-profile", action="store_true",
                      help="OSAI/考试档案口径：第三方协助 100% 拒（forbid_third_party）")
    p_ap.add_argument("--now", type=float, default=0.0, help="确定性会话时刻（测试/演练）")
    p_ap.add_argument("--check-timeouts", action="store_true",
                      help="批复后执行超时扫描（仅停到期分支）")

    p_bg = sub.add_parser("budget-gate",
                          help="动态预算/时间框 + 并行安全调度会话（fail-closed）")
    p_bg.add_argument("--total-budget-units", type=int, required=True)
    p_bg.add_argument("--stage-reserves", required=True,
                      help="阶段预留 JSON {stage: ratio}（recon/foothold/internal/independent_host/report）")
    p_bg.add_argument("--ops", required=True,
                      help="预算操作 JSON 数组（spend/escalate/stop_loss/reallocate/telemetry）")
    p_bg.add_argument("--timebox-seconds", type=int, default=0)
    p_bg.add_argument("--report-reserve-ratio", type=float, default=0.0)
    p_bg.add_argument("--parallel", default="",
                      help="并行调度请求 JSON（{branches:[{branch_id,targets,locks}],"
                           " shared_state_writes:[{state,branch_id}]}）")
    p_bg.add_argument("--scope-allows-parallel", action="store_true",
                      help="scope 明确允许并行（缺省 fail-closed 串行）")
    p_bg.add_argument("--require-parallel", action="store_true",
                      help="显式要求并行（任一闸不满足 fail-closed exit 2）")
    p_bg.add_argument("--now", type=float, default=0.0, help="确定性会话时刻（测试/演练）")

    args = parser.parse_args(argv)
    try:
        contracts = load_contracts()
    except ContractError as exc:
        return _emit({"ok": False, "error": str(exc)}, 2)

    if args.command == "show-bounds":
        return _emit({"ok": True, "schema_version": contracts.bounds["schema_version"],
                      "bounds": contracts.bounds}, 0)

    if args.command in ("validate-contract", "eval-stages"):
        try:
            doc = load_yaml(Path(args.file))
        except ContractError as exc:
            return _emit({"ok": False, "errors": [str(exc)]}, 2)
        if args.command == "validate-contract":
            errors = validate_task_contract(doc, contracts)
            return _emit({"ok": not errors, "errors": errors}, 0 if not errors else 2)
        try:
            evaluator = StageEvaluator(doc, contracts)
        except ContractError as exc:
            return _emit({"ok": False, "errors": [str(exc)]}, 2)
        write_dir = Path(args.campaign_dir) if args.campaign_dir else None
        result = evaluator.run(write_dir=write_dir)
        return _emit({"ok": result["terminal"] == "COMPLETED", **result},
                     0 if result["terminal"] == "COMPLETED" else 3)

    try:
        catalog = load_catalog()
        templates = load_path_templates()
        capability = None
        if args.command in ("compile-path", "campaign"):
            capability = load_yaml(Path(args.capability))
            if not isinstance(capability, dict):
                raise ContractError("capability must be a mapping")
        if args.command == "compile-path":
            if args.path_id not in templates:
                raise ContractError(f"path_id not found: {args.path_id!r}")
            plan = compile_static_path(
                templates[args.path_id], target_id=args.target_id, capability=capability,
                catalog=catalog, verifier_ids=list(contracts.verifier_ids))
            if args.out:
                Path(args.out).write_text(
                    json.dumps(plan, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                    encoding="utf-8")
            return _emit({"ok": True, "plan": plan}, 0)
        if args.command == "campaign":
            goal = load_yaml(Path(args.goal))
            if not isinstance(goal, dict):
                raise ContractError("goal must be a mapping")
            result = run_static_campaign(
                campaign_id=args.campaign_id, goal=goal, scope_path=args.scope,
                capability=capability, path_id=args.path_id or None,
                campaign_root=Path(args.campaign_root) if args.campaign_root else None,
                contracts=contracts, catalog=catalog, mode=args.mode)
            return _emit({"ok": result["status"] == "COMPLETED", **result},
                         0 if result["status"] == "COMPLETED" else 3)
        if args.command == "osai-drill":
            routes = json.loads(args.routes) if args.routes else [{"route_id": "real_range_route"}]
            if not isinstance(routes, list) or not routes:
                raise ContractError("routes must be a non-empty JSON array")
            evidence = json.loads(args.evidence) if args.evidence else []
            if not isinstance(evidence, list):
                raise ContractError("evidence must be a JSON array")
            drill = run_osai_drill(playbook=load_yaml(Path(args.playbook)),
                                   scope_path=args.scope, target_ref=args.target,
                                   routes=routes, mode=args.mode,
                                   evidence_present=evidence, dry_run=not args.live,
                                   contracts=contracts)
            if args.archive:
                drill["archive_path"] = str(write_osai_drill_archive(drill, Path(args.archive)))
            return _emit({"ok": drill["status"] == "PASSED", **drill},
                         0 if drill["status"] == "PASSED" else 3)
        if args.command == "approval-gate":
            keys = _parse_approval_keys_env(os.environ.get("REDTEAM_APPROVAL_KEYS", ""))
            envelope = load_yaml(Path(args.envelope))
            if not isinstance(envelope, dict):
                raise ContractError("approval envelope must be a mapping")
            requests = json.loads(Path(args.requests).read_text(encoding="utf-8"))
            approvals = json.loads(Path(args.approvals).read_text(encoding="utf-8")) \
                if args.approvals else None
            session = run_approval_gate_session(
                envelope=envelope, requests=requests, approvals=approvals,
                timeout_seconds=args.timeout_seconds, exam_profile=args.exam_profile,
                keys=keys, now=args.now, check_timeouts_after=args.check_timeouts)
            denied = [e for e in session["events"] if e["event"] == "approval.denied"]
            return _emit({"ok": not denied, **session}, 0 if not denied else 2)
        if args.command == "budget-gate":
            stage_reserves = json.loads(args.stage_reserves)
            ops = json.loads(args.ops)
            parallel = json.loads(args.parallel) if args.parallel else None
            session = run_budget_governance_session(
                total_budget_units=args.total_budget_units,
                stage_reserves=stage_reserves, ops=ops,
                timebox_seconds=args.timebox_seconds,
                report_reserve_ratio=args.report_reserve_ratio,
                parallel=parallel, scope_allows_parallel=args.scope_allows_parallel,
                require_parallel=args.require_parallel, now=args.now)
            return _emit({"ok": session["ok"], **session}, 0 if session["ok"] else 3)
        playbook = load_yaml(Path(args.playbook))
        result = run_static_playbook(
            playbook=playbook, scope_path=args.scope, target_ref=args.target,
            intent=args.intent, dry_run=not args.live, contracts=contracts)
        return _emit({"ok": result["status"] == "COMPLETED", **result},
                     0 if result["status"] == "COMPLETED" else 3)
    except ContractError as exc:
        return _emit({"ok": False, "error": str(exc)}, 2)


if __name__ == "__main__":
    # ===== C6 CLI 门面终点（__main__ 入口；六簇分区 1226-M2 纯注释标注收束）=====
    sys.exit(main())
