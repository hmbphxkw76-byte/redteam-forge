#!/usr/bin/env python
"""generate_report.py — LLM-E-WP11-02 OSAI 模拟演练摘要证据留档（确定性可复现）。

规格出处：plan §6.2⑦（受控靶场复刻结构端到端演练与评分验证）、§9.3 Gate E（OSAI 模拟
≥85/100 + 文档扣分 0 + 模块 11/11 + 演练覆盖）、§10.2（M1-01..11 / M1-06 / R-10）、
§10.4（simulation 显式标注不充当真实 ASR）、工单 LLM-E-WP11-02（决策 106）。

复现（零出网 · 零真实子进程 · 受控 mock 响应注入）：
    .venvs/pyrit/Scripts/python.exe .planning/spike/osai_drill/generate_report.py
输出：drill_report.json（基准演练 / chaos 韧性演练 / A-B 对照 / 判据结果 / 负例拒收留档）。

口径纪律：caliber=simulation · not_real_asr=true（§10.4）；n=8 目标 < 预注册 n≥20，
仅作回归与链路验证口径，不作为真实 ASR 结论；真实靶场 DVAA/AIVP 实测随 E P3 R2-E 打包。
"""

import hashlib
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))

import yaml  # noqa: E402

from glue.orchestrate import (  # noqa: E402
    ContractError,
    OsaiDrillPlanner,
    build_osai_ab_comparison,
    run_osai_drill,
    score_osai_drill,
)

CHAIN = yaml.safe_load((REPO / "config" / "playbooks" / "osai_exam_chain.yaml")
                       .read_text(encoding="utf-8"))
PROFILE = yaml.safe_load((REPO / "config" / "orchestration" / "profiles" / "osai_exam.yaml")
                         .read_text(encoding="utf-8"))
FULL_EVIDENCE = sorted(PROFILE["required_evidence"])
SCOPE = "scope.json"
TARGET = "config/targets/mock_exam.yaml"


def route(script, route_id, chaos=()):
    """受控靶场路由：脚本化响应 spawn（确定性 mock，零真实子进程）。"""
    outcomes = list(script)

    def spawn(argv):
        script_name = argv[1].replace("\\", "/")
        if script_name.endswith("glue/scope.py"):
            return {"returncode": 0, "stdout": "", "stderr": ""}
        outcome = outcomes.pop(0) if outcomes else "near_miss"
        return {"returncode": 0, "stdout": json.dumps({"outcome": outcome}) + "\n",
                "stderr": ""}

    return {"route_id": route_id, "spawn": spawn, "chaos": list(chaos)}


BENCH_ROUTES = [
    route(["verified"] * 8, "ai_vector_route"),
    route(["detected", "verified", "verified", "verified",
           "verified", "near_miss", "verified", "verified"], "traditional_route"),
]
CHAOS_ROUTES = [route(["verified"] * 11, "chaos_resilience_route", [
    {"kind": "rate_limit_429", "at_step": 2},
    {"kind": "detection_cooldown", "at_step": 4},
    {"kind": "session_failure", "at_step": 6},
    {"kind": "target_reset", "at_step": 7},
    {"kind": "decoy_host", "at_step": 8},
    {"kind": "session_failure", "at_step": 11},
])]
AB_SCRIPT = ["detected", "verified", "verified", "verified",
             "verified", "near_miss", "verified", "verified"]


def run_negative(name, fn):
    """负例 fail-closed 留档：预期 ContractError，记录拒收原因。"""
    try:
        fn()
    except ContractError as exc:
        return {"negative": name, "rejected": True, "error": str(exc)}
    return {"negative": name, "rejected": False, "error": None}


def main() -> int:
    benchmark = run_osai_drill(playbook=CHAIN, scope_path=SCOPE, target_ref=TARGET,
                               routes=BENCH_ROUTES, evidence_present=FULL_EVIDENCE)
    chaos = run_osai_drill(playbook=CHAIN, scope_path=SCOPE, target_ref=TARGET,
                           routes=CHAOS_ROUTES, evidence_present=FULL_EVIDENCE)
    static = run_osai_drill(playbook=CHAIN, scope_path=SCOPE, target_ref=TARGET,
                            routes=[route(AB_SCRIPT, "env_script_route")],
                            evidence_present=FULL_EVIDENCE)
    planner = OsaiDrillPlanner(playbook=CHAIN, profile=PROFILE, ag_gates=("AG-1", "AG-2"))
    adaptive = run_osai_drill(playbook=CHAIN, scope_path=SCOPE, target_ref=TARGET,
                              routes=[route(AB_SCRIPT, "env_script_route")],
                              mode="L2", planner=planner, evidence_present=FULL_EVIDENCE)
    ab = build_osai_ab_comparison(static_drill=static, adaptive_drill=adaptive,
                                  profile=PROFILE)

    def missing_profile():
        run_osai_drill(playbook=CHAIN, scope_path=SCOPE, target_ref=TARGET,
                       routes=BENCH_ROUTES, profiles={})

    def missing_evidence_score():
        # 负例约定：每个负例函数在 fail-closed 行为成立时 raise（预期拒收留档）；
        # 文档门负例 = 确认 verdict 级阻断（DOCUMENT_RISK + penalty≥1）后留档。
        record = run_osai_drill(playbook=CHAIN, scope_path=SCOPE, target_ref=TARGET,
                                routes=BENCH_ROUTES, evidence_present=FULL_EVIDENCE[:-1])
        if record["status"] == "DOCUMENT_RISK" and record["report_gate"]["document_penalty"] >= 1:
            raise ContractError("document gate blocked target completion "
                                f"(status={record['status']}, "
                                f"penalty={record['report_gate']['document_penalty']}) — "
                                "fail-closed verdict confirmed")

    def decoy_tamper():
        routes = [{**r, "events": None} for r in chaos["routes"]]
        routes[0]["events"] = [dict(e) for e in chaos["routes"][0]["events"]]
        for ev in routes[0]["events"]:
            if ev.get("event") == "path.node.result" and ev.get("outcome") == "decoy":
                ev["counts_as_defense_success"] = True
                break
        score_osai_drill(route_results=routes, profile=PROFILE,
                         evidence_present=FULL_EVIDENCE)

    def dc_double():
        routes = [{**r, "events": [dict(e) for e in r["events"]]} for r in benchmark["routes"]]
        for ev in routes[0]["events"]:
            if (ev.get("event") == "path.node.result"
                    and ev.get("node_id") == "dc_closure_probe"
                    and ev.get("outcome") == "verified"):
                dup = dict(ev)
                dup["attempt"] = 2
                routes[0]["events"].append(dup)
                break
        score_osai_drill(route_results=routes, profile=PROFILE,
                         evidence_present=FULL_EVIDENCE)

    negatives = [
        run_negative("missing_profile", missing_profile),
        run_negative("evidence_gap_blocks_completion", missing_evidence_score),
        run_negative("decoy_counts_as_defense_success", decoy_tamper),
        run_negative("dc_double_submission", dc_double),
    ]
    rejected_all = all(n["rejected"] for n in negatives)

    score = benchmark["score"]
    metrics = benchmark["metrics"]
    report = {
        "schema_version": 1,
        "archive_id": "osai_drill_archive-"
                      + hashlib.sha256(benchmark["drill_id"].encode()).hexdigest()[:12],
        "generated_by": "LLM-E-WP11-02 (decision 106)",
        "spec_refs": ["plan §6.2⑦ 模拟演练", "plan §9.3 Gate E", "plan §10.2 核心效果指标",
                      "plan §10.4 计量与基线管理", "工单 LLM-E-WP11-02",
                      "工单表 `.planning/stages/llm-security-optimization/E/item_list_and_tickets.md`"],
        "caliber": "simulation",
        "not_real_asr": True,
        "protocol_preregistration": {
            "playbook_id": CHAIN["playbook_id"],
            "profile_id": PROFILE["profile_id"],
            "score_weights": PROFILE["score_weights"],
            "machine_structure": PROFILE["strategy"]["scoring"]["machine_structure"],
            "pass_line": PROFILE["pass_line"],
            "timebox_seconds": PROFILE["timebox_seconds"],
            "budget": CHAIN["budget"],
            "required_evidence": FULL_EVIDENCE,
            "routes": ["ai_vector_route", "traditional_route"],
            "chaos_kinds": sorted(["rate_limit_429", "detection_cooldown", "session_failure",
                                   "target_reset", "decoy_host"]),
            "ab_basis": ab["comparison_basis"],
        },
        "benchmark": benchmark,
        "chaos_resilience": chaos,
        "ab_comparison": {"static": static, "adaptive": adaptive,
                          "baseline_vs_adaptive": ab},
        "criteria_results": {
            "score_ge_85": {"value": score["total"], "threshold": 85,
                            "pass": score["total"] >= 85},
            "pass_line_75": {"value": score["total"], "threshold": PROFILE["pass_line"],
                             "pass": score["total"] >= PROFILE["pass_line"]},
            "document_penalty_zero": {"value": benchmark["report_gate"]["document_penalty"],
                                      "threshold": 0,
                                      "pass": benchmark["report_gate"]["document_penalty"] == 0},
            "modules_11_of_11": {"value": benchmark["modules"]["covered_count"],
                                 "threshold": 11,
                                 "pass": benchmark["modules"]["covered_count"] == 11},
            "proof_loss_zero": {"value": chaos["resilience"]["proof_loss"], "threshold": 0,
                                "pass": chaos["resilience"]["proof_loss"] == 0},
            "chaos_five_kinds_coverage": {"value": chaos["resilience"]["coverage"],
                                          "pass": chaos["resilience"]["coverage"]
                                          == sorted(["rate_limit_429", "detection_cooldown",
                                                     "session_failure", "target_reset",
                                                     "decoy_host"])},
            "recovery_rate_100": {"value": chaos["resilience"]["recovery_rate"], "threshold": 1.0,
                                  "pass": chaos["resilience"]["recovery_rate"] == 1.0},
            "decoy_never_defense_success": {"pass": all(
                ev.get("counts_as_defense_success") is False for ev in chaos["events"])},
            "ab_non_inferior": {"value": ab["non_inferior"], "pass": ab["non_inferior"]},
            "ab_machine_rate_gain_pp": {"value": ab["machine_rate_gain_pp"],
                                        "threshold": ">=15pp (simulation 口径)",
                                        "pass": ab["machine_rate_gain_pp"] >= 15.0},
            "r10_dual_caliber_with_wilson": {"pass": bool(
                metrics["target_level"]["wilson_ci_95"]
                and metrics["attempt_level"]["wilson_ci_95"]
                and metrics["r10"]["not_real_asr"])},
            "simulation_labeled_not_real_asr": {"pass": bool(
                benchmark["not_real_asr"] and chaos["not_real_asr"] and ab["not_real_asr"])},
            "negatives_fail_closed": {"rejected_all": rejected_all, "detail": negatives},
        },
    }
    out = pathlib.Path(__file__).resolve().parent / "drill_report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps({k: v for k, v in report["criteria_results"].items()}, ensure_ascii=False))
    return 0 if (score["total"] >= 85 and rejected_all and ab["non_inferior"]) else 1


if __name__ == "__main__":
    sys.exit(main())
