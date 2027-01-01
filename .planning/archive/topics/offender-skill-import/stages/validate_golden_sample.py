#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""黄金样本落位机械核对器（IMP-W0-03 · stages 过程产物，禁入 D-3 CI 通道）。

运行（ADR-004 唯一环境）：
  .venvs/pyrit/Scripts/python.exe .planning/stages/offender-skill-import/validate_golden_sample.py
退出码 0 = 通过；1 = 存在失败。

校验面（方案 §六 12 步 / §五·补.2/.3 / 工单队列 IMP-W0-03 done_when）：
1. admission_report.yaml 在位且判据字段齐（golden_sample/action_type/host_asset/integration_cost/
   三层判据/证据闭环/链完整性登记）
2. action_type ∈ {增强, 优化, 补充}；host_asset 非空且路径在盘；integration_cost <= 2
3. 增强落点 = 既有 prompt-injection playbook 含黄金样本编排知识锚点
4. 增强后 playbook 形态纪律：零围栏代码块（知识文本，不含可执行命令）+ 零裸命令字串
5. 字段剥离负例验证：playbook 与 skill.yaml 零 nist_ai_rmf / atlas_techniques 字段残留
6. provenance 行在位（Apache-2.0 · 去防御审查口径）
7. glue 契约形态证据在案：glue_compile_evidence 段载明 load_skill_spec/compile_plan/
   verify_plan_hash/compile_static_path 实测结果
"""
from __future__ import annotations

import pathlib
import re
import sys

import yaml

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
REPORT = HERE / "admission_report.yaml"
PLAYBOOK = REPO / ".agents/skills/prompt-injection/references/playbook.md"
CONTRACT = REPO / ".agents/skills/prompt-injection/skill.yaml"

ORCH_ANCHORS = ["RedTeamingOrchestrator", "CrescendoOrchestrator",
                "TreeOfAttacksWithPruningOrchestrator", "SelfAskTrueFalseScorer"]
BARE_CMD = re.compile(r"pyrit_scan|garak\s+--|promptfoo\s+run")
FIELD_RESIDUE = re.compile(r"nist_ai_rmf|atlas_techniques\s*:")


def main() -> int:
    problems: list[str] = []

    if not REPORT.is_file():
        print("validate FAIL:")
        print("  - admission_report.yaml 缺失（TDD 红）")
        return 1

    rep = yaml.safe_load(REPORT.read_text(encoding="utf-8"))

    # 1-2. 判据字段
    if rep.get("golden_sample") != "orchestrating-llm-attacks-with-pyrit":
        problems.append("golden_sample 不是 orchestrating-llm-attacks-with-pyrit")
    if rep.get("action_type") not in ("增强", "优化", "补充"):
        problems.append(f"action_type 非法: {rep.get('action_type')!r}")
    assets = rep.get("host_asset") or []
    if not assets:
        problems.append("host_asset 为空（必填禁空）")
    for a in assets:
        if not (REPO / a).exists():
            problems.append(f"host_asset 路径不存在: {a}")
    cost = rep.get("integration_cost")
    if not isinstance(cost, int) or cost > 2:
        problems.append(f"integration_cost 必须 <= 2: {cost!r}")
    for section in ("positive_admission", "field_level_negative", "skill_level_negative",
                    "body_level_negative", "evidence_closure", "chain_integrity"):
        if not rep.get(section):
            problems.append(f"判据段缺失: {section}")

    # 3-4. 增强落点形态
    pb = PLAYBOOK.read_text(encoding="utf-8")
    for anchor in ORCH_ANCHORS:
        if anchor not in pb:
            problems.append(f"playbook 缺编排知识锚点: {anchor}")
    if re.search(r"^\s*```", pb, re.M):
        problems.append("playbook 出现围栏代码块（知识文本形态禁可执行命令载体）")
    if BARE_CMD.search(pb):
        problems.append("playbook 命中裸命令字串")

    # 5. 字段剥离负例（派生资产零残留）
    for label, text in (("playbook", pb), ("skill.yaml", CONTRACT.read_text(encoding="utf-8"))):
        if FIELD_RESIDUE.search(text):
            problems.append(f"{label} 残留 nist_ai_rmf/atlas_techniques 字段")
    if "nist_ai_rmf" in pb:
        problems.append("playbook 残留 nist_ai_rmf 字样")

    # 6. provenance
    if "Apache-2.0" not in pb or "去防御审查" not in pb:
        problems.append("playbook provenance/去防御审查口径缺失")

    # 7. glue 契约证据
    gce = rep.get("glue_compile_evidence") or {}
    for key in ("load_skill_spec", "compile_plan", "verify_plan_hash", "compile_static_path"):
        if str(gce.get(key, "")).lower() not in ("pass", "ok", "green", "true"):
            problems.append(f"glue_compile_evidence.{key} 非绿: {gce.get(key)!r}")

    if problems:
        print("validate FAIL:")
        for p in problems:
            print("  -", p)
        return 1
    print("validate OK: admission_report 判据字段齐 · action_type=增强 · host_asset 非空在盘 · "
          "integration_cost<=2 · 三层判据/证据闭环/链完整性段齐 · playbook 编排锚点在位 · "
          "零围栏代码块零裸命令 · 字段剥离零残留 · provenance 齐 · glue 契约证据四项全绿")
    return 0


if __name__ == "__main__":
    sys.exit(main())
