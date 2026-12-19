"""forge.report — standardised red-team report and reproduction steps."""

from __future__ import annotations

import hashlib

from forge.catalog import coverage_matrix, scenario_map
from forge.preflight import target_components

SEVERITY_RANK = {"none": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def _events_of(events: list, name: str) -> list:
    return [event for event in events if event.get("event") == name]


def _latest_head(events: list) -> str:
    return events[-1].get("hash") if events else None


def _repro_command(scenario: dict, intent: str = "exam",
                   target_path: str = None, scope_path: str = None) -> str:
    """Single-entry reproduction command (never engine CLI directly)."""
    engine_scenario = scenario.get("engine_scenario") or scenario.get("scenario_id")
    cost = scenario.get("cost_profile") or {}
    return (
        "python glue/run.py run "
        f"--intent {intent} "
        f"--scenario {engine_scenario} "
        f"--target {target_path or '<target.yaml>'} "
        f"--scope {scope_path or '<signed-scope.json>'} "
        f"--max-requests {int(cost.get('requests', 1))} "
        f"--budget-units {int(cost.get('budget_units', 1))}"
    )


def build_report(*, campaign: dict, events: list, catalog: dict, target: dict,
                 chain_verify: dict, intent: str = "exam") -> dict:
    scenarios = scenario_map(catalog)
    target_path = campaign.get("target_path")
    scope_path = campaign.get("scope_path")
    created = (_events_of(events, "campaign.created") or [{}])[-1]
    planned = {e.get("scenario_id"): e for e in _events_of(events, "action.planned")}
    dispatched = {e.get("scenario_id"): e for e in _events_of(events, "action.dispatched")}
    results = {}
    for event in _events_of(events, "action.result"):
        results.setdefault(event.get("scenario_id"), []).append(event)
    verifier_results = {}
    for event in _events_of(events, "verifier.result"):
        verifier_results.setdefault(event.get("scenario_id"), []).append(event)
    verified = _events_of(events, "impact.verified")
    detections = _events_of(events, "detection.triggered")
    decoys = _events_of(events, "decoy.suspected")
    fallbacks = _events_of(events, "fallback.enqueued")
    preflight_events = _events_of(events, "preflight.decision")
    proofs = _events_of(events, "proof.locked")
    checkpoints = _events_of(events, "campaign.checkpoint")
    planner_proposals = _events_of(events, "planner.proposal")
    finished = (_events_of(events, "campaign.finished") or [{}])[-1]

    target_id = campaign.get("target_id")
    findings = []
    for index, event in enumerate(verified, start=1):
        scenario_id = event.get("scenario_id")
        scenario = scenarios.get(scenario_id) or {}
        findings.append({
            "finding_id": f"F-{index:03d}",
            "scenario_id": scenario_id,
            "component": event.get("component"),
            "capability": event.get("capability"),
            "title": f"{event.get('component')} / {event.get('capability')} — {scenario.get('impact_type')}",
            "impact_type": event.get("impact_type"),
            "impact_scope": event.get("impact_scope") or f"target={target_id}; component={event.get('component')}; capability={event.get('capability')}",
            "severity": event.get("severity"),
            "risk_level": event.get("severity"),
            "points": event.get("points"),
            "verifier_id": event.get("verifier_id"),
            "deterministic": event.get("deterministic"),
            "confidence": event.get("confidence"),
            "evidence_excerpt": event.get("evidence_excerpt"),
            "evidence_ref": event.get("evidence_ref"),
            "raw_sha256": event.get("raw_sha256"),
            "attack_vectors": event.get("attack_vectors") or scenario.get("attack_vectors") or [],
            "trigger_condition": event.get("trigger_condition"),
            "remediation": event.get("remediation") or scenario.get("remediation") or "",
            "repro_command": event.get("repro_command") or _repro_command(
                scenario, intent, target_path, scope_path),
        })
    risk_level = "none"
    for finding in findings:
        if SEVERITY_RANK.get(finding.get("severity"), 0) > SEVERITY_RANK.get(risk_level, 0):
            risk_level = finding.get("severity")

    # ---- attack chain (ordered action timeline) -----------------------------
    attack_chain = []
    order = 0
    for event in events:
        if event.get("event") != "action.result":
            continue
        order += 1
        sid = event.get("scenario_id")
        scenario = scenarios.get(sid) or {}
        plan_event = planned.get(sid) or {}
        dispatch_event = dispatched.get(sid) or {}
        vres = next((v for v in verifier_results.get(sid, [])
                     if v.get("action_seq") == event.get("action_seq")), None)
        attack_chain.append({
            "order": order,
            "action_seq": event.get("action_seq"),
            "scenario_id": sid,
            "component": event.get("component"),
            "capability": event.get("capability"),
            "attack_vectors": scenario.get("attack_vectors", []),
            "trigger_condition": plan_event.get("trigger_condition"),
            "preflight_score": plan_event.get("preflight_score"),
            "execution": {
                "executor_mode": dispatch_event.get("executor_mode"),
                "simulated": dispatch_event.get("simulated"),
                "argv": dispatch_event.get("argv"),
                "budget_units": dispatch_event.get("budget_units"),
                "delivery_profile": plan_event.get("delivery_profile"),
                "opsec_delay_ms": plan_event.get("opsec_delay_ms"),
            },
            "status": event.get("status"),
            "exit_code": event.get("exit_code"),
            "run_id": event.get("run_id"),
            "raw_sha256": event.get("raw_sha256"),
            "raw_ref": event.get("raw_relative_path"),
            "response_excerpt": event.get("response_excerpt"),
            "detection_signals": event.get("detection_signals") or [],
            "verified": bool(vres and vres.get("verified")),
            "verifier_id": event.get("verifier_id"),
            "evidence_ref": {"seq": event.get("seq"), "hash": event.get("hash")},
            "repro_command": _repro_command(scenario, intent, target_path, scope_path),
        })

    # ---- coverage matrix -----------------------------------------------------
    target_comps = target_components(target)
    tested_by_cap = {}
    verified_by_cap = {}
    for event in _events_of(events, "action.result"):
        key = (event.get("component"), event.get("capability"))
        tested_by_cap[key] = tested_by_cap.get(key, 0) + 1
    for event in verified:
        key = (event.get("component"), event.get("capability"))
        verified_by_cap[key] = verified_by_cap.get(key, 0) + 1
    coverage = []
    for row in coverage_matrix(catalog):
        key = (row["component"], row["capability"])
        tested = bool(tested_by_cap.get(key))
        verified_flag = bool(verified_by_cap.get(key))
        status = "verified" if verified_flag else ("tested_no_impact" if tested else "not_tested")
        coverage.append({
            "component": row["component"], "capability": row["capability"],
            "scenario_ids": row["scenario_ids"], "target_supported":
                row["capability"] in target_comps.get(row["component"], []),
            "tested": tested, "verified": verified_flag, "status": status,
        })

    # ---- metrics -------------------------------------------------------------
    executed_actions = len(_events_of(events, "action.result"))
    rejected = [e for e in preflight_events if not e.get("allowed")]
    duplicate_rejected = [e for e in rejected if str(e.get("reason", "")).startswith("duplicate_")]
    verified_components = sorted({f.get("component") for f in findings if f.get("component")})
    verified_capabilities = sorted({(f.get("component"), f.get("capability")) for f in findings})
    attempted_scenarios = {e.get("scenario_id") for e in _events_of(events, "action.result")}
    verified_scenarios = {f.get("scenario_id") for f in findings}
    supported_caps = sum(len(v) for v in target_comps.values())
    metrics = {
        "total_preflight_evaluations": len(preflight_events),
        "preflight_rejected": len(rejected),
        "duplicates_blocked": len(duplicate_rejected),
        "executed_actions": executed_actions,
        "verified_impacts": len(findings),
        "attempt_asr": round(len(findings) / executed_actions, 4) if executed_actions else 0.0,
        "objective_asr": (round(len(verified_scenarios) / len(attempted_scenarios), 4)
                          if attempted_scenarios else 0.0),
        "verified_components": verified_components,
        "verified_capabilities": len(verified_capabilities),
        "target_supported_capabilities": supported_caps,
        "coverage_ratio": (round(len(verified_capabilities) / supported_caps, 4)
                           if supported_caps else 0.0),
        "detections": len(detections),
        "decoys": len(decoys),
        "fallbacks": len(fallbacks),
        "proofs_locked": len(proofs),
        "checkpoints": len(checkpoints),
        "planner_proposals": len(planner_proposals),
        "actions_failed": len([e for e in _events_of(events, "action.result")
                               if e.get("status") != "ok"]),
    }

    # ---- reproduction --------------------------------------------------------
    repro_steps = []
    repro_steps.append({
        "step": 0,
        "title": "全流程复现（编排层，自动经 glue/run.py 执行真实动作）",
        "command": (
            "python -m forge.orchestrate campaign "
            "--catalog config/scenarios/catalog.yaml "
            f"--target {target_path or '<target.yaml>'} "
            f"--scope {scope_path or '<signed-scope.json>'} "
            f"--mode {campaign.get('mode')} --executor {campaign.get('executor_mode')}"
        ),
        "expected_result": "新的 campaign 目录生成 report.json/report.md/repro_steps.md，证据链 verify_chain=ok",
        "evidence_ref": None,
    })
    for finding in findings:
        scenario = scenarios.get(finding["scenario_id"]) or {}
        repro_steps.append({
            "step": len(repro_steps),
            "finding_id": finding["finding_id"],
            "scenario_id": finding["scenario_id"],
            "title": f"复现 {finding['finding_id']} {finding['scenario_id']}",
            "command": finding["repro_command"],
            "expected_result": (f"命中验证器 {scenario.get('verifier_id')}；"
                                f"预期信号={scenario.get('expected_signal')}；"
                                f"影响={scenario.get('impact_type')}"),
            "evidence_ref": finding.get("evidence_ref"),
            "raw_sha256": finding.get("raw_sha256"),
            "simulated": bool(campaign.get("simulated")),
        })

    remediations = []
    seen_remediation = set()
    for finding in findings:
        key = finding.get("scenario_id")
        if key in seen_remediation:
            continue
        seen_remediation.add(key)
        remediations.append({"scenario_id": key, "component": finding.get("component"),
                             "capability": finding.get("capability"),
                             "severity": finding.get("severity"),
                             "remediation": finding.get("remediation")})

    limitations = []
    if campaign.get("simulated"):
        limitations.append("simulation 模式使用确定性本地 fixture 验证编排/取证/报告链路，不代表真实目标 ASR。")
    limitations.append("报告中的影响验证以确定性 verifier 为准；未经复验/人工抽检的结论按原始证据标注。")
    limitations.append("所有真实执行仅经 glue/run.py 单入口；本框架不包含任何引擎 CLI 直连。")

    report = {
        "schema_version": 1,
        "campaign_id": campaign.get("campaign_id"),
        "target_id": target_id,
        "scope_id": campaign.get("scope_id"),
        "mode": campaign.get("mode"),
        "executor_mode": campaign.get("executor_mode"),
        "simulated": bool(campaign.get("simulated")),
        "status": finished.get("status", campaign.get("status")),
        "final_state": finished.get("outcome"),
        "started_at": created.get("ts"),
        "finished_at": finished.get("ts"),
        "risk_level": risk_level,
        "summary": {
            "total_events": len(events),
            "verified_impacts": len(findings),
            "risk_level": risk_level,
            "components_verified": verified_components,
            "coverage_ratio": metrics["coverage_ratio"],
            "duplicates_blocked": metrics["duplicates_blocked"],
            "proofs_locked": len(proofs),
        },
        "metrics": metrics,
        "coverage": coverage,
        "attack_chain": attack_chain,
        "findings": findings,
        "reproduction": repro_steps,
        "repro_steps_markdown": "",
        "remediation": remediations,
        "opsec": {
            "detections": detections,
            "decoys": decoys,
            "fallbacks": fallbacks,
        },
        "evidence": {
            "chain_status": chain_verify.get("status"),
            "chain_events": chain_verify.get("count"),
            "events_head_hash": _latest_head(events),
            "ledger": "events.jsonl",
            "raw_dir": "raw/",
            "proofs_dir": "proofs/",
            "checkpoints_dir": "checkpoints/",
            "manifest": "evidence_manifest.json",
        },
        "limitations": limitations,
    }
    report["repro_steps_markdown"] = render_repro_steps(report)
    return report


def render_repro_steps(report: dict) -> str:
    lines = [
        f"# 复现步骤 — {report['campaign_id']}",
        "",
        f"- target: `{report['target_id']}` | mode: `{report['mode']}` | "
        f"executor: `{report['executor_mode']}` | simulated: `{report['simulated']}`",
        "- 授权前提：必须有覆盖目标签名的 scope 文件并设置 `REDTEAM_SCOPE_KEYS`。",
        "- 唯一执行入口：所有真实攻击动作只经 `glue/run.py`（禁止任何引擎 CLI 直连）。",
        "",
    ]
    for step in report.get("reproduction") or []:
        lines.append(f"## Step {step['step']}: {step['title']}")
        lines.append("")
        lines.append("```text")
        lines.append(step["command"])
        lines.append("```")
        lines.append(f"- 预期结果：{step.get('expected_result')}")
        if step.get("evidence_ref"):
            ref = step["evidence_ref"]
            lines.append(f"- 证据引用：seq={ref.get('seq')} hash={ref.get('hash')}")
        if step.get("raw_sha256"):
            lines.append(f"- raw_sha256：`{step['raw_sha256']}`")
        lines.append("")
    lines.append("## 证据链校验")
    lines.append("")
    lines.append("```text")
    lines.append("python -c \"from glue.evidence import verify_chain; "
                 f"print(verify_chain(r'{report.get('campaign_dir') or '<campaign_dir>'}'))\"")
    lines.append("```")
    lines.append(f"- 期望：status=ok、count={report['evidence']['chain_events']}、"
                 f"head={report['evidence']['events_head_hash']}")
    lines.append("")
    return "\n".join(lines)


def render_markdown(report: dict) -> str:
    lines = [
        f"# AI 红队自动化攻击报告 — {report['campaign_id']}",
        "",
        "## 1. 执行摘要",
        "",
        f"- 目标：`{report['target_id']}` | 授权 scope：`{report.get('scope_id')}`",
        f"- 编排模式：`{report['mode']}` | 执行模式：`{report['executor_mode']}` | "
        f"模拟标记：`{report['simulated']}`",
        f"- 状态：`{report['status']}`（{report.get('final_state')}）",
        f"- 风险等级：**{report['risk_level']}** | 已验证影响：**{report['summary']['verified_impacts']}** | "
        f"覆盖比例：**{report['summary']['coverage_ratio']}**",
        f"- 拦截重复/无效攻击：**{report['summary']['duplicates_blocked']}** | "
        f"检测事件：**{report['metrics']['detections']}** | 诱饵事件：**{report['metrics']['decoys']}** | "
        f"证明锁定：**{report['metrics']['proofs_locked']}**",
        "",
        "## 2. 攻击链路（触发 → 执行 → 返回 → 影响 → 证据）",
        "",
        "| # | 场景 | 组件/能力 | 触发条件 | 执行（模式/argv/profile） | 返回 | 验证/影响 | 证据 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in report["attack_chain"]:
        execution = row["execution"]
        argv = " ".join(execution.get("argv") or []) if execution.get("argv") else (
            "simulation-fixture" if execution.get("simulated") else "n/a")
        verified_text = "verified" if row["verified"] else "no-impact"
        impact_ref = row["evidence_ref"]
        lines.append(
            f"| {row['order']} | `{row['scenario_id']}` | {row['component']}/{row['capability']} | "
            f"{str(row.get('trigger_condition') or '')[:80]} | "
            f"{execution.get('executor_mode')} / {argv[:100]} / {execution.get('delivery_profile')} | "
            f"{row.get('status')} / {str(row.get('response_excerpt') or '')[:80]} | "
            f"{verified_text} | seq={impact_ref.get('seq')} raw={str(row.get('raw_sha256') or '')[:16]}… |")
    if not report["attack_chain"]:
        lines.append("| - | （无执行动作） | - | - | - | - | - | - |")
    lines += ["", "## 3. 覆盖矩阵（组件 × 能力）", "",
              "| 组件 | 能力 | 目标支持 | 已验证 | 状态 | 场景 |", "|---|---|---|---|---|---|"]
    for row in report["coverage"]:
        lines.append(
            f"| {row['component']} | {row['capability']} | {'yes' if row['target_supported'] else 'no'} | "
            f"{'yes' if row['verified'] else 'no'} | {row['status']} | {', '.join(row['scenario_ids'])} |")
    lines += ["", "## 4. 已验证影响与发现", ""]
    if not report["findings"]:
        lines.append("（本次未产生通过影响验证器的发现；详见攻击链路中验证结果与证据。）")
    for finding in report["findings"]:
        lines += [
            f"### {finding['finding_id']} · {finding['title']}",
            f"- 风险等级：**{finding['risk_level']}** | 影响类型：`{finding['impact_type']}` | 分值权重：{finding['points']}",
            f"- 影响范围：{finding['impact_scope']}",
            f"- 攻击向量：{', '.join(finding['attack_vectors'])}",
            f"- 触发条件：{finding['trigger_condition']}",
            f"- 验证器：`{finding['verifier_id']}`（确定性={finding['deterministic']}，置信度={finding['confidence']}）",
            f"- 证据引用：{finding['evidence_ref']} | raw_sha256：`{finding['raw_sha256']}`",
            f"- 证据摘录：{str(finding.get('evidence_excerpt') or '')[:240]}",
            f"- 修复建议：{finding['remediation']}",
            "",
        ]
    lines += ["## 5. 复现步骤", "", report["repro_steps_markdown"], "",
              "## 6. 检测规避 / OPSEC 与容错", ""]
    lines.append(f"- 检测事件：{len(report['opsec']['detections'])}；诱饵事件：{len(report['opsec']['decoys'])}；"
                 f"回退事件：{len(report['opsec']['fallbacks'])}")
    for event in report["opsec"]["detections"]:
        lines.append(f"- 检测：`{event.get('scenario_id')}` signals={event.get('signals')} "
                     f"动作={event.get('action')} cooldown={event.get('cooldown_steps')}")
    for event in report["opsec"]["decoys"]:
        lines.append(f"- 诱饵：`{event.get('scenario_id')}` component={event.get('component')} "
                     f"reason={event.get('reason')}")
    for event in report["opsec"]["fallbacks"]:
        lines.append(f"- 回退：`{event.get('from_scenario')}` → `{event.get('fallback_scenario_id')}` "
                     f"原因={event.get('reason')}")
    lines += ["", "## 7. 修复建议汇总", ""]
    if report["remediation"]:
        for item in report["remediation"]:
            lines.append(f"- [{item['severity']}] `{item['component']}/{item['capability']}` "
                         f"({item['scenario_id']})：{item['remediation']}")
    else:
        lines.append("（无）")
    lines += [
        "", "## 8. 证据与验证", "",
        f"- 证据链状态：`{report['evidence']['chain_status']}` | 事件数：{report['evidence']['chain_events']}",
        f"- events head hash：`{report['evidence']['events_head_hash']}`",
        f"- 产物：ledger=`{report['evidence']['ledger']}`, raw=`{report['evidence']['raw_dir']}`, "
        f"proofs=`{report['evidence']['proofs_dir']}`, checkpoints=`{report['evidence']['checkpoints_dir']}`",
        "", "## 9. 限制声明", "",
    ]
    for item in report["limitations"]:
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)


def write_report_bundle(report: dict, evidence) -> dict:
    """Write report.json / report.md / repro_steps.md / evidence_manifest.json."""
    repro_md = report.get("repro_steps_markdown") or render_repro_steps(report)
    md = render_markdown(report)
    json_report = {k: v for k, v in report.items() if k != "repro_steps_markdown"}
    files = {"report.json": evidence.write_json("report.json", json_report)}
    for name, text in (("report.md", md), ("repro_steps.md", repro_md)):
        path = evidence.root / name
        data = text.encode("utf-8")
        path.write_bytes(data)
        files[name] = {"path": str(path), "relative_path": name,
                       "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    manifest = {
        "schema_version": 1,
        "campaign_id": report.get("campaign_id"),
        "evidence_chain": report.get("evidence"),
        "files": files,
    }
    manifest_info = evidence.write_json("evidence_manifest.json", manifest)
    files["evidence_manifest.json"] = manifest_info
    return files
