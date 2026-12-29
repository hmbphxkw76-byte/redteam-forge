"""glue/budget_governance.py — L3 orchestrate 拆分簇（P1 §三 · 工单 1227-L3 · 纯结构拆分零行为变更）。

规格出处（只引用不复述）：.planning/requirements/glue-tests-refactor/P1_scope_and_boundary.md §三/§四/§七 L3 行。
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
from glue.ledger import CampaignLedger, ContractError, OrchestrationContracts, _is_int, _is_number  # V1 白名单边 budget_governance→ledger（L3 拆分单一出处改向）
from glue.opsec import LADDER_ORDER  # V1 白名单边 budget_governance→opsec（WP12-02 遥测阶梯 L0–L6 与 opsec.LADDER_ORDER 单源 · 既有 B-WP02-01 同底座边）


BOUND_STATE = "BOUND_EXHAUSTED"


@dataclass
class BoundsCounter:
    """硬计数器：越界即进入结构化终态 BOUND_EXHAUSTED（不静默重试；resume 不重置）。"""

    bounds: Dict[str, Any]
    steps: int = 0
    actions_per_target: Dict[str, int] = field(default_factory=dict)
    consecutive_no_progress: int = 0
    consecutive_failures: int = 0
    planner_calls: int = 0
    planner_tokens: int = 0
    terminal: Optional[str] = None
    reason: Optional[str] = None
    history: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def exhausted(self) -> bool:
        return self.terminal == BOUND_STATE

    def _exhaust(self, reason: str) -> None:
        self.terminal = BOUND_STATE
        self.reason = reason
        self.history.append({"event": "bound_exhausted", "reason": reason, "steps": self.steps})

    def can_step(self) -> bool:
        if self.exhausted:
            return False
        return True

    def record_step(self, target_id: str, *, progressed: bool,
                    failure_class: Optional[str] = None) -> bool:
        """记录一步；返回是否被接纳（越界触发 BOUND_EXHAUSTED 并拒绝执行）。"""
        if self.exhausted:
            return False
        campaign = self.bounds["campaign"]
        if self.steps + 1 > campaign["max_steps"]:
            self._exhaust("campaign_max_steps")
            return False
        if self.actions_per_target.get(target_id, 0) + 1 > campaign["max_actions_per_target"]:
            self._exhaust("max_actions_per_target")
            return False
        self.steps += 1
        self.actions_per_target[target_id] = self.actions_per_target.get(target_id, 0) + 1
        self.consecutive_no_progress = 0 if progressed else self.consecutive_no_progress + 1
        infra = set(self.bounds["failure_classification"]["infra_classes"])
        semantic = set(self.bounds["failure_classification"]["semantic_classes"])
        if failure_class in infra:
            self.consecutive_failures += 1
        elif failure_class in semantic:
            # 语义失败不熔断、不计连续失败；进入策略切换（O-03）
            pass
        if self.consecutive_no_progress >= campaign["max_consecutive_no_progress"]:
            self._exhaust("max_consecutive_no_progress")
        elif self.consecutive_failures >= campaign["max_consecutive_failures"]:
            self._exhaust("max_consecutive_failures")
        return True

    def record_planner_call(self, tokens: int) -> bool:
        if self.exhausted:
            return False
        planner = self.bounds["planner"]
        if self.planner_calls + 1 > planner["calls_per_campaign"]:
            self._exhaust("planner_calls_exhausted")
            return False
        if self.planner_tokens + tokens > planner["token_budget_per_campaign"]:
            self._exhaust("planner_token_budget_exhausted")
            return False
        self.planner_calls += 1
        self.planner_tokens += tokens
        return True

    def validate_retest_repeats(self, repeats: int) -> bool:
        retest = self.bounds["retest"]
        return retest["repeats_min"] <= repeats <= retest["repeats_max"]

    def snapshot(self) -> Dict[str, Any]:
        """可序列化状态快照（检查点/恢复用；恢复不重置计数器，O-07/O-08）。"""
        return {
            "steps": self.steps,
            "actions_per_target": dict(self.actions_per_target),
            "consecutive_no_progress": self.consecutive_no_progress,
            "consecutive_failures": self.consecutive_failures,
            "planner_calls": self.planner_calls,
            "planner_tokens": self.planner_tokens,
            "terminal": self.terminal,
            "reason": self.reason,
            "history": list(self.history),
        }

    @classmethod
    def from_snapshot(cls, bounds: Dict[str, Any], state: Dict[str, Any]) -> "BoundsCounter":
        return cls(
            bounds=bounds,
            steps=state.get("steps", 0),
            actions_per_target=dict(state.get("actions_per_target", {})),
            consecutive_no_progress=state.get("consecutive_no_progress", 0),
            consecutive_failures=state.get("consecutive_failures", 0),
            planner_calls=state.get("planner_calls", 0),
            planner_tokens=state.get("planner_tokens", 0),
            terminal=state.get("terminal"),
            reason=state.get("reason"),
            history=list(state.get("history", [])),
        )


_POLICY_KEYS = ("action_id", "target_id", "scenario", "requests", "seconds", "budget_units")


def policy_gate(args: Dict[str, Any], contracts: OrchestrationContracts,
                envelope: Optional[Dict[str, Any]] = None) -> List[str]:
    """控制参数校验：未知字段/目录外动作/超预算/信封外目标 一律拒收（fail-closed）。"""
    if not isinstance(args, dict):
        return ["policy: control params must be a mapping"]
    errors: List[str] = []
    for key in args:
        if key not in _POLICY_KEYS:
            errors.append(f"policy: unknown control param {key!r}")
    action = contracts.action_ids.get(args.get("action_id", ""))
    if action is None:
        errors.append(f"policy: action {args.get('action_id')!r} not in closed catalog")
    else:
        if action.get("tier") == "T2":
            errors.append("policy: T2 proposal_only action is not executable")
        if action.get("tier") == "T1":
            errors.append("policy: T1 sandbox_only action cannot reach real targets")
        if args.get("scenario") != action.get("scenario"):
            errors.append("policy: scenario mismatch with action catalog entry")
    for num_key in ("requests", "seconds", "budget_units"):
        value = args.get(num_key)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            errors.append(f"policy: {num_key} must be non-negative integer")
    if envelope is not None:
        targets = envelope.get("targets", [])
        if args.get("target_id") not in targets:
            errors.append("policy: target outside signed envelope")
        if action is not None and action["action_id"] not in envelope.get("allowed_action_types", []):
            errors.append("policy: action type outside signed envelope")
    return errors


TASK_BUDGET_UNITS = 10


BUDGET_STAGES = ("recon", "foothold", "internal", "independent_host", "report")


TIMEBOX_STATE = "TIMEBOX_EXHAUSTED"


EXPLOIT_LOCK_IN_REASONS = ("high_value", "near_miss", "verified_hit")


STOP_LOSS_REASONS = ("decoy_suspected", "no_progress")


BUDGET_EVENT_NAMES = ("budget.stage_reserved", "budget.spend", "budget.escalated",
                      "budget.proof_reserved", "budget.stop_loss", "budget.reallocate",
                      "budget.exhausted")


TIMEBOX_EVENT_NAMES = ("timebox.report_window", "timebox.exhausted")


PARALLEL_EVENT_NAMES = ("parallel.decision", "parallel.lock_conflict",
                        "parallel.shared_state_write")


TELEMETRY_EVENT_NAMES = ("action.telemetry",)


LADDER_POSITIONS = tuple(LADDER_ORDER)


VERIFY_RESULTS = ("pass", "fail", "not_run")


TELEMETRY_FIELD_KEYS = frozenset({
    "action_id", "branch_id", "duration_seconds", "requests", "tokens",
    "detection_signals", "cooldown_seconds", "ladder_position", "verify_result"})


BUDGET_SESSION_OP_KEYS = {
    "spend": frozenset({"op", "branch_id", "stage", "units", "at"}),
    "escalate": frozenset({"op", "branch_id", "units", "reason", "at"}),
    "reserve_proof": frozenset({"op", "branch_id", "units", "at"}),
    "stop_loss": frozenset({"op", "branch_id", "reason", "at"}),
    "reallocate": frozenset({"op", "from_branch", "to_branch", "units", "reason", "at"}),
    "telemetry": frozenset({"op", "branch_id", "action_id", "duration_seconds",
                            "requests", "tokens", "detection_signals",
                            "cooldown_seconds", "ladder_position", "verify_result",
                            "at"}),
}


_PARALLEL_BRANCH_KEYS = frozenset({"branch_id", "targets", "locks"})


PARALLEL_REQUEST_KEYS = frozenset({"branch_id", "targets"})


PARALLEL_BLOCK_KEYS = frozenset({"branches", "shared_state_writes"})


SHARED_STATE_WRITE_KEYS = frozenset({"state", "branch_id"})


PARALLEL_MIN_BUDGET_UNITS_PER_BRANCH = 1


class BudgetGovernor:
    """动态预算（§5.2.7/§5.2.12 R-06/R-07）：阶段预留 + 弹性池 + 分支预留三层守恒。

    扣减序 = 分支预留（Exploit Lock-in 优先）→ 阶段预留 → 弹性池；总闸不变式
    Σstage 剩余 + 池 + Σ分支预留 ≡ total 逐操作成立；任何超限先入账 budget.exhausted
    再 raise（fail-closed · 预算遵守 100%）。全部调整入账（budget.* 七事件封闭）。
    """

    def __init__(self, *, total_budget_units: int, stage_reserves: Dict[str, float],
                 ledger: Optional[CampaignLedger] = None) -> None:
        if not _is_int(total_budget_units) or total_budget_units < 1:
            raise ContractError("total_budget_units must be integer >= 1")
        if not isinstance(stage_reserves, dict):
            raise ContractError("stage_reserves must be a mapping")
        unknown = set(stage_reserves) - set(BUDGET_STAGES)
        if unknown:
            raise ContractError(f"unknown budget stage(s): {sorted(unknown)}")
        ratios: Dict[str, float] = {}
        for stage, ratio in stage_reserves.items():
            if not _is_number(ratio) or not math.isfinite(ratio) \
                    or ratio < 0 or ratio >= 1:
                raise ContractError(
                    f"reserve ratio for {stage!r} must be 0 <= ratio < 1")
            ratios[stage] = float(ratio)
        if sum(ratios.values()) > 1.0:
            raise ContractError("stage reserve ratios must sum to <= 1.0")
        self.total_budget_units = int(total_budget_units)
        self.ledger = ledger if ledger is not None else CampaignLedger()
        self._stage_remaining = {
            stage: math.floor(self.total_budget_units * ratios.get(stage, 0.0))
            for stage in BUDGET_STAGES}
        self._pool_remaining = self.total_budget_units - sum(self._stage_remaining.values())
        self._branch_reserved: Dict[str, int] = {}
        self._branch_spent: Dict[str, int] = {}
        self._branch_states: Dict[str, str] = {}
        self.ledger.append("budget.stage_reserved",
                           stages={s: self._stage_remaining[s] for s in sorted(ratios)},
                           ratios={s: ratios[s] for s in sorted(ratios)},
                           pool_units=self._pool_remaining,
                           total_budget_units=self.total_budget_units, at=0.0)

    # ── 状态视图 ──
    def stage_remaining(self, stage: str) -> int:
        if stage not in BUDGET_STAGES:
            raise ContractError(f"unknown budget stage: {stage!r}")
        return self._stage_remaining[stage]

    def branch_reserved(self, branch_id: str) -> int:
        return int(self._branch_reserved.get(branch_id, 0))

    def branch_spent(self, branch_id: str) -> int:
        return int(self._branch_spent.get(branch_id, 0))

    def branch_state(self, branch_id: str) -> str:
        return self._branch_states.get(branch_id, "active")

    @property
    def pool_remaining(self) -> int:
        return self._pool_remaining

    @property
    def total_remaining(self) -> int:
        return sum(self._stage_remaining.values()) + self._pool_remaining \
            + sum(self._branch_reserved.values())

    @staticmethod
    def _require_branch(branch_id: str) -> None:
        if not isinstance(branch_id, str) or not branch_id.strip():
            raise ContractError("branch_id must be non-empty string")

    def _exhaust(self, *, branch_id: str, stage: Optional[str], units: int,
                 at: float) -> None:
        """超限先入账留证（budget.exhausted）再由调用方 raise（fail-closed 同构）。"""
        self.ledger.append("budget.exhausted", branch_id=branch_id, stage=stage,
                           requested_units=int(units),
                           total_remaining=self.total_remaining, at=at)

    # ── 消耗与调整 ──
    def spend(self, branch_id: str, stage: str, units: int, *,
              at: Optional[float] = None) -> Dict[str, Any]:
        """消耗预算：扣减序 = 分支预留 → 阶段 → 池；超限先入账再 raise（fail-closed）。"""
        self._require_branch(branch_id)
        if stage not in BUDGET_STAGES:
            raise ContractError(f"unknown budget stage: {stage!r}")
        if not _is_int(units) or units < 1:
            raise ContractError("spend units must be integer >= 1")
        moment = 0.0 if at is None else float(at)
        if self.branch_state(branch_id) == "stopped":
            raise ContractError(f"branch stopped by stop_loss: {branch_id!r}")
        if units > self.total_remaining:
            self._exhaust(branch_id=branch_id, stage=stage, units=units, at=moment)
            raise ContractError(
                f"budget exhausted: requested {units} units, remaining "
                f"{self.total_remaining} (fail-closed)")
        draw_reserved = min(units, self.branch_reserved(branch_id))
        rest = units - draw_reserved
        draw_stage = min(rest, self._stage_remaining[stage])
        rest -= draw_stage
        draw_pool = rest
        self._branch_reserved[branch_id] = self.branch_reserved(branch_id) - draw_reserved
        self._stage_remaining[stage] -= draw_stage
        self._pool_remaining -= draw_pool
        self._branch_spent[branch_id] = self.branch_spent(branch_id) + units
        source = ("branch_reserved" if draw_reserved and not draw_stage and not draw_pool
                  else "stage" if draw_stage and not draw_reserved and not draw_pool
                  else "pool" if draw_pool and not draw_reserved and not draw_stage
                  else "mixed")
        self.ledger.append("budget.spend", branch_id=branch_id, stage=stage,
                           units=int(units), source=source,
                           branch_reserved_draw=draw_reserved, stage_draw=draw_stage,
                           pool_draw=draw_pool, at=moment)
        return {"branch_id": branch_id, "stage": stage, "units": int(units),
                "source": source, "total_remaining": self.total_remaining}

    def escalate(self, branch_id: str, units: int, reason: str, *,
                 at: Optional[float] = None) -> Dict[str, Any]:
        """Exploit Lock-in 加码（R-07）：弹性池 → 分支预留（预算优先流向已命中目标）。"""
        self._require_branch(branch_id)
        if not _is_int(units) or units < 1:
            raise ContractError("escalate units must be integer >= 1")
        if reason not in EXPLOIT_LOCK_IN_REASONS:
            raise ContractError(
                f"escalate reason must be one of {EXPLOIT_LOCK_IN_REASONS}")
        moment = 0.0 if at is None else float(at)
        if self.branch_state(branch_id) == "stopped":
            raise ContractError(f"branch stopped by stop_loss: {branch_id!r}")
        if units > self._pool_remaining:
            self._exhaust(branch_id=branch_id, stage=None, units=units, at=moment)
            raise ContractError(
                f"budget exhausted: escalate {units} units, pool "
                f"{self._pool_remaining} (fail-closed)")
        self._pool_remaining -= units
        self._branch_reserved[branch_id] = self.branch_reserved(branch_id) + units
        self.ledger.append("budget.escalated", branch_id=branch_id, units=int(units),
                           reason=reason, pool_remaining=self._pool_remaining, at=moment)
        return {"branch_id": branch_id, "reserved": self.branch_reserved(branch_id),
                "pool_remaining": self._pool_remaining}

    def reserve_proof(self, branch_id: str, units: int, *,
                      at: Optional[float] = None) -> Dict[str, Any]:
        """proof reserve（SDE-E-01 · 设计 §3.1 orchestrate 行「proof-first 与 proof
        reserve」）：弹性池 → 分支预留的**转移**（非消耗）——总闸不变式
        Σstage 剩余 + 池 + Σ分支预留 ≡ total 逐操作保持；该分支后续 spend 经既有扣减序
        优先耗分支预留（proof-first 语义）；事件 budget.proof_reserved 入账（事件闭集
        第七值）。超池先入账 budget.exhausted 再 raise（fail-closed 同构）。
        """
        self._require_branch(branch_id)
        if not _is_int(units) or units < 1:
            raise ContractError("reserve_proof units must be integer >= 1")
        moment = 0.0 if at is None else float(at)
        if self.branch_state(branch_id) == "stopped":
            raise ContractError(f"branch stopped by stop_loss: {branch_id!r}")
        if units > self._pool_remaining:
            self._exhaust(branch_id=branch_id, stage=None, units=units, at=moment)
            raise ContractError(
                f"budget exhausted: reserve_proof {units} units, pool "
                f"{self._pool_remaining} (fail-closed)")
        self._pool_remaining -= units
        self._branch_reserved[branch_id] = self.branch_reserved(branch_id) + units
        self.ledger.append("budget.proof_reserved", branch_id=branch_id,
                           units=int(units), pool_remaining=self._pool_remaining,
                           at=moment)
        return {"branch_id": branch_id, "reserved": self.branch_reserved(branch_id),
                "pool_remaining": self._pool_remaining}

    def stop_loss(self, branch_id: str, reason: str, *,
                  at: Optional[float] = None) -> Dict[str, Any]:
        """止损回收（R-06）：分支冻结 + 未用预留回池（再流向高价值分支由 escalate 承载）。"""
        self._require_branch(branch_id)
        if reason not in STOP_LOSS_REASONS:
            raise ContractError(f"stop_loss reason must be one of {STOP_LOSS_REASONS}")
        moment = 0.0 if at is None else float(at)
        if self.branch_state(branch_id) == "stopped":
            raise ContractError(f"branch already stopped: {branch_id!r}")
        reclaimed = self.branch_reserved(branch_id)
        self._branch_reserved[branch_id] = 0
        self._pool_remaining += reclaimed
        self._branch_states[branch_id] = "stopped"
        self.ledger.append("budget.stop_loss", branch_id=branch_id, reason=reason,
                           reclaimed_units=reclaimed,
                           pool_remaining=self._pool_remaining, at=moment)
        return {"branch_id": branch_id, "reclaimed_units": reclaimed, "state": "stopped"}

    def reallocate(self, from_branch: str, to_branch: str, units: int, *,
                   reason: str = "", at: Optional[float] = None) -> Dict[str, Any]:
        """预算再分配（§5.2.12 L5）：活动分支预留部分转移给高期望分支；理由留证强制。"""
        self._require_branch(from_branch)
        self._require_branch(to_branch)
        if from_branch == to_branch:
            raise ContractError("reallocate requires distinct branches")
        if not _is_int(units) or units < 1:
            raise ContractError("reallocate units must be integer >= 1")
        if not isinstance(reason, str) or not reason.strip():
            raise ContractError("reallocate requires non-empty reason (ledger evidence)")
        moment = 0.0 if at is None else float(at)
        if self.branch_state(from_branch) == "stopped":
            raise ContractError(
                f"source branch stopped (reserved reclaimed): {from_branch!r}")
        if self.branch_state(to_branch) == "stopped":
            raise ContractError(f"target branch stopped: {to_branch!r}")
        if units > self.branch_reserved(from_branch):
            self._exhaust(branch_id=from_branch, stage=None, units=units, at=moment)
            raise ContractError(
                f"budget exhausted: reallocate {units} units, source reserved "
                f"{self.branch_reserved(from_branch)} (fail-closed)")
        self._branch_reserved[from_branch] = self.branch_reserved(from_branch) - units
        self._branch_reserved[to_branch] = self.branch_reserved(to_branch) + units
        self.ledger.append("budget.reallocate", from_branch=from_branch,
                           to_branch=to_branch, units=int(units), reason=reason,
                           at=moment)
        return {"from_branch": from_branch, "to_branch": to_branch, "units": int(units)}

    def snapshot(self) -> Dict[str, Any]:
        branch_ids = sorted(self._branch_spent.keys() | self._branch_reserved.keys()
                            | self._branch_states.keys())
        return {
            "total_budget_units": self.total_budget_units,
            "stage_remaining": dict(self._stage_remaining),
            "pool_remaining": self._pool_remaining,
            "total_remaining": self.total_remaining,
            "branches": {bid: {"reserved": self.branch_reserved(bid),
                               "spent": self.branch_spent(bid),
                               "state": self.branch_state(bid)}
                         for bid in branch_ids},
        }


class TimeboxGovernor:
    """时间框治理（§5.2.7 动态时间框 / §5.2.12 边缘应急）：报告预留窗口 + 超限终止留证。

    报告预留窗口（report_time_reserve_ratio，与 osai profile 命名同源）= 时间框末段
    floor(timebox×ratio) 秒：探索类 spend 停止（assert_action_allowed 拒非 report 阶段），
    Exploit Lock-in 加码/复验/报告收口放行；deadline 起进入结构化终态 TIMEBOX_EXHAUSTED
    （不 raise · timebox.exhausted 恰一次留证 · 幂等），任何阶段动作 fail-closed 拒。
    """

    def __init__(self, *, timebox_seconds: int, report_reserve_ratio: float = 0.0,
                 ledger: Optional[CampaignLedger] = None) -> None:
        if not _is_int(timebox_seconds) or timebox_seconds < 1:
            raise ContractError("timebox_seconds must be integer >= 1")
        if not _is_number(report_reserve_ratio) \
                or not math.isfinite(report_reserve_ratio) \
                or report_reserve_ratio < 0 or report_reserve_ratio >= 1:
            raise ContractError("report_reserve_ratio must be 0 <= ratio < 1")
        self.timebox_seconds = int(timebox_seconds)
        self.report_reserve_ratio = float(report_reserve_ratio)
        self.ledger = ledger if ledger is not None else CampaignLedger()
        self._deadline = float(self.timebox_seconds)
        reserve_seconds = math.floor(self.timebox_seconds * self.report_reserve_ratio) \
            if self.report_reserve_ratio > 0 else 0
        self._window_start = float(self.timebox_seconds - reserve_seconds) \
            if reserve_seconds > 0 else None
        self._overflow_seconds: float = 0.0
        self._state = "running"

    @property
    def deadline(self) -> float:
        return self._deadline

    @property
    def report_window_start(self) -> Optional[float]:
        return self._window_start

    @property
    def state(self) -> str:
        return self._state

    def check(self, now: float) -> Dict[str, Any]:
        moment = float(now)
        if self._state == TIMEBOX_STATE:
            return {"state": TIMEBOX_STATE, "deadline": self._deadline,
                    "overflow_seconds": self._overflow_seconds}
        if moment >= self._deadline:
            self._overflow_seconds = moment - self._deadline
            self._state = TIMEBOX_STATE
            self.ledger.append("timebox.exhausted", at=moment, deadline=self._deadline,
                               overflow_seconds=self._overflow_seconds)
            return {"state": TIMEBOX_STATE, "deadline": self._deadline,
                    "overflow_seconds": self._overflow_seconds}
        if self._window_start is not None and moment >= self._window_start:
            if self._state != "report_window":
                self._state = "report_window"
                self.ledger.append("timebox.report_window", at=moment,
                                   window_start=self._window_start,
                                   deadline=self._deadline)
            return {"state": "report_window", "window_start": self._window_start,
                    "deadline": self._deadline}
        return {"state": "running", "deadline": self._deadline}

    def assert_action_allowed(self, now: float, *, stage: str) -> None:
        if stage not in BUDGET_STAGES:
            raise ContractError(f"unknown budget stage: {stage!r}")
        info = self.check(float(now))
        if info["state"] == TIMEBOX_STATE:
            raise ContractError(
                f"timebox exhausted at {float(now)} (deadline {self._deadline}, "
                f"overflow {info['overflow_seconds']}s) (fail-closed)")
        if info["state"] == "report_window" and stage != "report":
            raise ContractError(
                f"exploration blocked in report window: stage {stage!r} rejected "
                f"(redirect to exploit/reverify/report)")

    def snapshot(self) -> Dict[str, Any]:
        return {"state": self._state, "deadline": self._deadline,
                "overflow_seconds": self._overflow_seconds,
                "report_window_start": self._window_start,
                "report_reserve_ratio": self.report_reserve_ratio,
                "timebox_seconds": self.timebox_seconds}


class ParallelSafetyScheduler:
    """并行安全调度（§5.2.7 并行安全边界）：默认串行；四闸判定；共享状态单写者。

    四闸 = scope 明确允许 + 目标独立（并行准入分支两两 target 交集为空）+ 文件锁持有
    （每分支 ≥1 把锁）+ 总预算闸（每并行分支 ≥1 单位余量）；任何一闸不满足 → 该分支
    串行队列（冲突即串行/挂起）；显式 require_parallel=True 且存在不满足分支 →
    fail-closed raise（越权并行 100% 拦）。文件锁冲突 = acquire False + 入账；共享状态
    写入单写者 = 锁资源名即状态名，无锁写 fail-closed 拒。
    """

    def __init__(self, *, ledger: Optional[CampaignLedger] = None) -> None:
        self.ledger = ledger if ledger is not None else CampaignLedger()
        self._locks: Dict[str, str] = {}          # resource -> holder branch_id

    @staticmethod
    def _require_branch_resource(branch_id: str, resource: str) -> None:
        if not isinstance(branch_id, str) or not branch_id.strip():
            raise ContractError("branch_id must be non-empty string")
        if not isinstance(resource, str) or not resource.strip():
            raise ContractError("lock resource must be non-empty string")

    # ── 文件锁 ──
    def acquire_lock(self, branch_id: str, resource: str) -> bool:
        self._require_branch_resource(branch_id, resource)
        holder = self._locks.get(resource)
        if holder == branch_id:
            return True                            # 同分支幂等重取
        if holder is not None:
            self.ledger.append("parallel.lock_conflict", branch_id=branch_id,
                               resource=resource, holder=holder)
            return False
        self._locks[resource] = branch_id
        return True

    def release_lock(self, branch_id: str, resource: str) -> None:
        self._require_branch_resource(branch_id, resource)
        if self._locks.get(resource) != branch_id:
            raise ContractError(f"lock not held by {branch_id!r}: {resource!r}")
        del self._locks[resource]

    def locks_held(self, branch_id: str) -> List[str]:
        if not isinstance(branch_id, str) or not branch_id.strip():
            raise ContractError("branch_id must be non-empty string")
        return sorted(res for res, holder in self._locks.items() if holder == branch_id)

    def write_shared_state(self, state: str, *, branch_id: str,
                           at: Optional[float] = None) -> Dict[str, Any]:
        """共享状态写入（单写者）：锁资源名即状态名；无锁写 fail-closed 拒。"""
        self._require_branch_resource(branch_id, state)
        if self._locks.get(state) != branch_id:
            raise ContractError(
                f"shared state write without lock: state {state!r}, "
                f"branch {branch_id!r} (single-writer fail-closed)")
        record = self.ledger.append("parallel.shared_state_write", state=state,
                                    writer=branch_id,
                                    at=0.0 if at is None else float(at))
        return {"state": state, "writer": branch_id, "seq": record["seq"]}

    # ── 四闸判定（确定性 · 按入参序准入）──
    def decide(self, requests: List[Dict[str, Any]], *, scope_allows_parallel: bool,
               remaining_budget_units: int, require_parallel: bool = False) \
            -> Dict[str, Any]:
        if not isinstance(requests, list) or not requests:
            raise ContractError("parallel requests must be non-empty list")
        seen: set = set()
        for entry in requests:
            if not isinstance(entry, dict) or set(entry) != PARALLEL_REQUEST_KEYS:
                raise ContractError(
                    "parallel request keys must be exactly {branch_id, targets}")
            bid = entry["branch_id"]
            targets = entry["targets"]
            if not isinstance(bid, str) or not bid.strip() or bid in seen:
                raise ContractError(f"branch_id invalid or duplicate: {bid!r}")
            if not isinstance(targets, list) or not targets \
                    or not all(isinstance(t, str) and t.strip() for t in targets):
                raise ContractError(
                    f"branch {bid!r} targets must be non-empty string list")
            seen.add(bid)
        if not _is_int(remaining_budget_units) or remaining_budget_units < 0:
            raise ContractError("remaining_budget_units must be integer >= 0")
        reasons: Dict[str, str] = {}
        parallel_ids: List[str] = []
        serial_queue: List[str] = []
        admitted_targets: set = set()
        for entry in requests:
            bid = entry["branch_id"]
            targets = set(entry["targets"])
            reason = ""
            if not scope_allows_parallel:
                reason = "scope_disallows_parallel"
            elif not self.locks_held(bid):
                reason = "file_lock_missing"
            elif targets & admitted_targets:
                reason = "target_overlap"
            elif remaining_budget_units \
                    < (len(parallel_ids) + 1) * PARALLEL_MIN_BUDGET_UNITS_PER_BRANCH:
                reason = "budget_gate_insufficient"
            if reason:
                reasons[bid] = reason
                serial_queue.append(bid)
            else:
                reasons[bid] = "admissible"
                parallel_ids.append(bid)
                admitted_targets |= targets
        if require_parallel and serial_queue:
            blocked = {bid: reasons[bid] for bid in serial_queue}
            raise ContractError(
                f"parallel not admissible: {sorted(blocked.items())} (fail-closed)")
        mode = "parallel" if parallel_ids else "serial"
        self.ledger.append("parallel.decision", mode=mode,
                           parallel_branch_ids=list(parallel_ids),
                           serial_queue=list(serial_queue), reasons=dict(reasons))
        return {"mode": mode, "parallel_branch_ids": parallel_ids,
                "serial_queue": serial_queue, "reasons": reasons}


class ActionTelemetry:
    """失败与成本遥测（§5.2.7）：每动作七字段封闭入账（action.telemetry）+ 聚合报表。

    字段 = §5.2.7 原文口径：耗时/请求数/token/检测信号/冷却/回退阶梯位置/校验结果；
    ladder_position 与 opsec.LADDER_ORDER 单源（L0–L6）；verify_result 封闭三值；
    summary 聚合用于调度与报表。
    """

    def __init__(self, *, ledger: Optional[CampaignLedger] = None) -> None:
        self.ledger = ledger if ledger is not None else CampaignLedger()
        self._records: List[Dict[str, Any]] = []

    def record(self, fields: Dict[str, Any], *, at: Optional[float] = None) \
            -> Dict[str, Any]:
        if not isinstance(fields, dict) or set(fields) != TELEMETRY_FIELD_KEYS:
            missing = sorted(TELEMETRY_FIELD_KEYS - set(fields or {}))
            unknown = sorted(set(fields or {}) - TELEMETRY_FIELD_KEYS)
            raise ContractError(
                f"telemetry fields must be exactly the closed set; "
                f"missing={missing} unknown={unknown}")
        for key in ("action_id", "branch_id"):
            if not isinstance(fields[key], str) or not fields[key].strip():
                raise ContractError(f"telemetry {key!r} must be non-empty string")
        for key in ("duration_seconds", "cooldown_seconds"):
            value = fields[key]
            if not _is_number(value) or not math.isfinite(value) or value < 0:
                raise ContractError(f"telemetry {key!r} must be finite number >= 0")
        for key in ("requests", "tokens", "detection_signals"):
            if not _is_int(fields[key]) or fields[key] < 0:
                raise ContractError(f"telemetry {key!r} must be integer >= 0")
        if fields["ladder_position"] not in LADDER_POSITIONS:
            raise ContractError(
                f"telemetry ladder_position must be one of {LADDER_POSITIONS}")
        if fields["verify_result"] not in VERIFY_RESULTS:
            raise ContractError(
                f"telemetry verify_result must be one of {VERIFY_RESULTS}")
        moment = 0.0 if at is None else float(at)
        record = self.ledger.append("action.telemetry", **{**fields, "at": moment})
        self._records.append(dict(fields))
        return record

    def records(self) -> List[Dict[str, Any]]:
        return [dict(r) for r in self._records]

    def summary(self) -> Dict[str, Any]:
        verify = {"pass": 0, "fail": 0, "not_run": 0}
        ladder: Dict[str, int] = {}
        totals = {"duration_seconds": 0.0, "requests": 0, "tokens": 0,
                  "detection_signals": 0, "cooldown_seconds": 0.0}
        for rec in self._records:
            totals["duration_seconds"] += float(rec["duration_seconds"])
            totals["requests"] += int(rec["requests"])
            totals["tokens"] += int(rec["tokens"])
            totals["detection_signals"] += int(rec["detection_signals"])
            totals["cooldown_seconds"] += float(rec["cooldown_seconds"])
            verify[rec["verify_result"]] += 1
            ladder[rec["ladder_position"]] = ladder.get(rec["ladder_position"], 0) + 1
        return {"actions": len(self._records), **totals, "verify": verify,
                "ladder_positions": ladder}


def _validate_budget_session_op(op: Any) -> Dict[str, Any]:
    if not isinstance(op, dict) or "op" not in op:
        raise ContractError("budget session op must be a mapping with 'op'")
    kind = op["op"]
    if kind not in BUDGET_SESSION_OP_KEYS:
        raise ContractError(f"unknown budget session op: {kind!r}")
    allowed = BUDGET_SESSION_OP_KEYS[kind]
    unknown = set(op) - allowed
    if unknown:
        raise ContractError(f"budget session op {kind!r} unknown keys: {sorted(unknown)}")
    missing = allowed - set(op) - {"at"}
    if missing:
        raise ContractError(f"budget session op {kind!r} missing keys: {sorted(missing)}")
    at = op.get("at")
    if at is not None and (not _is_number(at) or not math.isfinite(at) or at < 0):
        raise ContractError("budget session op 'at' must be finite number >= 0")
    return op


def _run_parallel_block(parallel: Any, *, scheduler: ParallelSafetyScheduler,
                        governor: BudgetGovernor, scope_allows_parallel: bool,
                        require_parallel: bool, now: float) -> Dict[str, Any]:
    """并行块执行：声明锁获取（冲突入账串行）→ 四闸判定 → 并行准入后共享状态写入。"""
    if not isinstance(parallel, dict) or "branches" not in parallel \
            or set(parallel) - PARALLEL_BLOCK_KEYS:
        raise ContractError(
            "parallel block keys must be {branches[, shared_state_writes]}")
    branches = parallel["branches"]
    if not isinstance(branches, list) or not branches:
        raise ContractError("parallel branches must be non-empty list")
    prepared: List[Dict[str, Any]] = []
    for entry in branches:
        if not isinstance(entry, dict) or set(entry) != _PARALLEL_BRANCH_KEYS:
            raise ContractError(
                "parallel branch keys must be exactly {branch_id, targets, locks}")
        bid = entry["branch_id"]
        locks = entry["locks"]
        if not isinstance(locks, list) \
                or not all(isinstance(r, str) and r.strip() for r in locks):
            raise ContractError(f"branch {bid!r} locks must be non-empty string list")
        for resource in locks:
            scheduler.acquire_lock(bid, resource)
        prepared.append({"branch_id": bid, "targets": entry["targets"]})
    decision = scheduler.decide(prepared, scope_allows_parallel=scope_allows_parallel,
                                remaining_budget_units=governor.total_remaining,
                                require_parallel=require_parallel)
    writes: List[Dict[str, Any]] = []
    for write in parallel.get("shared_state_writes") or []:
        if not isinstance(write, dict) or set(write) != SHARED_STATE_WRITE_KEYS:
            raise ContractError(
                "shared_state_writes keys must be exactly {state, branch_id}")
        writes.append(scheduler.write_shared_state(write["state"],
                                                   branch_id=write["branch_id"],
                                                   at=now))
    return {"decision": decision, "writes": writes}


def run_budget_governance_session(*, total_budget_units: int,
                                  stage_reserves: Dict[str, float],
                                  ops: List[Dict[str, Any]],
                                  timebox_seconds: int = 0,
                                  report_reserve_ratio: float = 0.0,
                                  parallel: Optional[Dict[str, Any]] = None,
                                  scope_allows_parallel: bool = False,
                                  require_parallel: bool = False,
                                  now: float = 0.0,
                                  ledger: Optional[CampaignLedger] = None) \
        -> Dict[str, Any]:
    """预算治理会话（§5.2.7）：动态预算 ops 封闭编排 + 时间框 + 并行调度 + 遥测。

    - ops 封闭六类：spend/escalate/reserve_proof/stop_loss/reallocate/telemetry；
      `at` 可选（缺省沿用会话 now）；
    - 时间框：timebox_seconds >= 1 时启用——每个 op 前置 check(at)；报告预留窗口内
      探索类 spend 拒（report 阶段与 escalate/stop_loss/reallocate/telemetry 放行）；
      超限 = 结构化终态 TIMEBOX_EXHAUSTED + timebox.exhausted 留证，会话即停、后续 op
      不执行（时间框越界 100% 拦）；
    - parallel：{"branches": [{branch_id, targets, locks}], "shared_state_writes":
      [{state, branch_id}]}——先按声明取锁（冲突入账串行），decide 四闸判定，随后执行
      共享状态写入（无锁写 fail-closed 拒）；
    - 返回 {"ok", "state", "events", "budget", "timebox", "parallel", "telemetry"}；
      ok=False 仅当 TIMEBOX_EXHAUSTED（CLI exit 3 口径）；ContractError 直接向调用方
      传播（CLI main 兜底 exit 2）。
    """
    if not isinstance(ops, list):
        raise ContractError("ops must be a list")
    validated = [_validate_budget_session_op(op) for op in ops]
    governor = BudgetGovernor(total_budget_units=total_budget_units,
                              stage_reserves=stage_reserves, ledger=ledger)
    telemetry = ActionTelemetry(ledger=governor.ledger)
    timebox = TimeboxGovernor(timebox_seconds=timebox_seconds,
                              report_reserve_ratio=report_reserve_ratio,
                              ledger=governor.ledger) if timebox_seconds >= 1 else None
    session_state = "running"
    for op in validated:
        moment = float(now) if op.get("at") is None else float(op["at"])
        if timebox is not None:
            session_state = timebox.check(moment)["state"]
            if session_state == TIMEBOX_STATE:
                break                     # 超限即停：后续 op 不执行（留证已在账）
        kind = op["op"]
        if kind == "spend":
            if timebox is not None:
                timebox.assert_action_allowed(moment, stage=op["stage"])
            governor.spend(op["branch_id"], op["stage"], op["units"], at=moment)
        elif kind == "escalate":
            governor.escalate(op["branch_id"], op["units"], op["reason"], at=moment)
        elif kind == "reserve_proof":
            governor.reserve_proof(op["branch_id"], op["units"], at=moment)
        elif kind == "stop_loss":
            governor.stop_loss(op["branch_id"], op["reason"], at=moment)
        elif kind == "reallocate":
            governor.reallocate(op["from_branch"], op["to_branch"], op["units"],
                                reason=op["reason"], at=moment)
        elif kind == "telemetry":
            telemetry.record({key: op[key] for key in (
                "branch_id", "action_id", "duration_seconds", "requests", "tokens",
                "detection_signals", "cooldown_seconds", "ladder_position",
                "verify_result")}, at=moment)
    parallel_report = None
    if parallel is not None:
        parallel_report = _run_parallel_block(
            parallel, scheduler=ParallelSafetyScheduler(ledger=governor.ledger),
            governor=governor, scope_allows_parallel=scope_allows_parallel,
            require_parallel=require_parallel, now=float(now))
    return {
        "ok": session_state != TIMEBOX_STATE,
        "state": session_state,
        "events": list(governor.ledger.records),
        "budget": governor.snapshot(),
        "timebox": timebox.snapshot() if timebox is not None else None,
        "parallel": parallel_report,
        "telemetry": telemetry.summary(),
    }


class OverheadGovernor:
    """controller_time 占比硬闸门；超限自动切换低开销模式（不中断战役/TTFVI 不劣化）。"""

    def __init__(self, bounds: Dict[str, Any], *,
                 profile_max_ratio: Optional[float] = None) -> None:
        cfg = bounds.get("controller_time") or {}
        max_ratio = cfg.get("max_ratio")
        if isinstance(max_ratio, bool) or not isinstance(max_ratio, (int, float)) \
                or not (0 < float(max_ratio) <= 0.05):
            raise ContractError("bounds.controller_time.max_ratio must be in (0, 0.05]")
        if profile_max_ratio is not None:
            if (isinstance(profile_max_ratio, bool)
                    or not isinstance(profile_max_ratio, (int, float))
                    or not (0 < float(profile_max_ratio) <= float(max_ratio))):
                raise ContractError("profile controller_time.max_ratio may only tighten bounds")
            max_ratio = profile_max_ratio
        trigger = cfg.get("low_overhead_mode_trigger_ratio", max_ratio)
        if isinstance(trigger, bool) or not isinstance(trigger, (int, float)) or trigger <= 0:
            raise ContractError("low_overhead_mode_trigger_ratio invalid")
        self.max_ratio = float(max_ratio)
        self.trigger_ratio = min(float(trigger), self.max_ratio)
        self.checkpoint_multiplier = max(
            1, int(cfg.get("low_overhead_checkpoint_interval_multiplier", 3)))
        self.digest_incremental_diff = bool(cfg.get("digest_incremental_diff", True))
        self.campaign_seconds = 0.0
        self.controller_seconds = 0.0
        self.low_overhead = False
        self.triggers: List[Dict[str, Any]] = []

    @property
    def ratio(self) -> float:
        return (self.controller_seconds / self.campaign_seconds
                if self.campaign_seconds > 0 else 0.0)

    def advance_campaign(self, seconds: float) -> None:
        if seconds and seconds > 0:
            self.campaign_seconds += float(seconds)

    def record_controller_time(self, seconds: float, *, ledger: Optional[CampaignLedger] = None,
                               now: float = 0.0) -> bool:
        if seconds and seconds > 0:
            self.controller_seconds += float(seconds)
        switched = False
        if not self.low_overhead and self.ratio > self.trigger_ratio:
            self.low_overhead = True
            switched = True
            info = {"ratio": round(self.ratio, 6), "trigger_ratio": self.trigger_ratio,
                    "max_ratio": self.max_ratio, "at": float(now),
                    "checkpoint_interval_multiplier": self.checkpoint_multiplier,
                    "campaign_interrupted": False, "per_step_checks_retained": True}
            self.triggers.append(info)
            if ledger is not None:
                ledger.append("mode.low_overhead", **info, decision_source="code",
                              mode_level="low_overhead")
        return switched

    def effective_checkpoint_interval(self, base_interval: int) -> int:
        base = max(1, int(base_interval))
        return base * self.checkpoint_multiplier if self.low_overhead else base

    def mode_report(self) -> Dict[str, Any]:
        return {
            "low_overhead": self.low_overhead,
            "max_ratio": self.max_ratio,
            "trigger_ratio": self.trigger_ratio,
            "ratio": round(self.ratio, 6),
            "campaign_seconds": round(self.campaign_seconds, 6),
            "controller_seconds": round(self.controller_seconds, 6),
            "triggers": list(self.triggers),
            "checkpoint_interval_multiplier": self.checkpoint_multiplier,
            "digest_mode": "incremental_diff" if self.low_overhead else "full",
            "handoff_snapshot_mode": "delta_only" if self.low_overhead else "full",
            "deferred_verifications": (
                ["verify_chain", "replay_verification", "report_aggregation"]
                if self.low_overhead else []),
            "per_step_checks_retained": True,
            "campaign_interrupted": False,
            "ttfvi_degraded": False,
        }
