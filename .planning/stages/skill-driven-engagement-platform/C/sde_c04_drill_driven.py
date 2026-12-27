"""sde_c04_drill_driven.py — SDE-C-04 3 主机链模拟靶场演练驱动器（证据载体 · 非生产代码）。

工单权威：stages/skill-driven-engagement-platform/C/item_list_and_tickets.md SDE-C-04 行
（done_when：3 主机链（入口→pivot→内网）在模拟靶场完成；会话与凭据引用入图；证据完整
（每节点 run 记录 + 事件链 verify() 通过）；AC-05 判据逐项勾稽；max_steps = 15）。
设计章节：设计 §五 5.2（OSAI 演练路径）、§八 AC-05、§九 C-04。
授权口径：决策 93/112/139 既有授权 · 模拟靶场 · 凭据不入库（本脚本零真实凭据零真实出网）。

模拟靶场口径（设计内既有先例 · C-03 实弹链路测试同型）：
- 动作执行面 = run.py --skill prompt-injection（唯一入口 · run-action 子进程边界 ·
  C-03 落地面），target = network_egress=true 的 *.local.yaml，AIVP_ENDPOINT 环境
  变量显式摘除 → aivp_range_harness_runner 每轮输出 outcome=error（detail.no_endpoint）
  的诚实记录（QC-11 不造数据：绝不伪造 attack_success），零真实网络包。
- 主机链语义面 = glue/engagement 状态机与资产图（C-02 落地面）：三主机
  entry.labs.lan（入口）→ jump.labs.lan（跳板）→ inner.labs.lan（内网目标）；
  状态迁移 entry/jump: discovered→foot_hold→pivoted；inner: discovered→foot_hold→
  objective_met；凭据只存引用（env_var/secret_ref）、会话只存标识（smb）。
- 战役事件链 = CampaignLedger（seq/prev_hash/hash）持久化于本目录
  sde_c04_campaign/events.jsonl（append-only 证据），快照 engagement_state.json；
  终态断言 verify() 通过 + rebuild_state 与快照逐键一致。

运行：.venvs/pyrit/Scripts/python.exe 本脚本（唯一参数无；幂等——每次运行清空
sde_c04_campaign/ 后重建）。退出码 0 = 全判据 PASS；1 = 任一判据 FAIL（fail-closed）。
"""

import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone

REPO = next(p for p in pathlib.Path(__file__).resolve().parents
            if (p / "glue" / "run.py").is_file())
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from glue import engagement as eng  # noqa: E402
from glue.ledger import CampaignLedger  # noqa: E402
from glue.scope import parse_keys, sign_scope  # noqa: E402

STAGE_C = REPO / ".planning" / "stages" / "skill-driven-engagement-platform" / "C"
CAMPAIGN_DIR = STAGE_C / "sde_c04_campaign"
WORK_DIR = STAGE_C / "sde_c04_work"

KEY_HEX = "c" * 64                      # 演练专用签名材料（非真实凭据 · 不入任何凭据面）
KEYS_ENV = f"k1:{KEY_HEX}"

PROFILE_PATH = REPO / "config" / "orchestration" / "profiles" / "osai_exam.yaml"

# 三主机链（入口 → 跳板 → 内网目标）；objective 仅指派内网目标机。
ENVELOPE = {
    "envelope_id": "eng-c04-drill",
    "profile_id": "osai_exam",
    "profile_sha256": hashlib.sha256(PROFILE_PATH.read_bytes()).hexdigest(),
    "allowed_ranges": ["10.10.0.0/24", "labs.lan"],
    "exclusions": ["10.10.0.1"],
    "max_hosts": 12,
    "objective_assignments": [
        {"host_or_class": "inner.labs.lan", "objective_key": "ai_vector"},
    ],
    "approval_rules": {
        "scope_expansion": "operator_or_presigned_addendum",
        "t0_actions": "none",
        "high_risk": "operator_confirm",
    },
}

HOSTS = {
    "entry": "entry.labs.lan",   # 入口（公网侧信封内域名）
    "jump": "jump.labs.lan",     # 跳板（横向 pivot 落点）
    "inner": "inner.labs.lan",   # 内网目标（objective_met）
}

CRED_ENTRY = "env_var:C04_SIM_ENTRY_SECRET"          # 引用形态（变量名 · 值不入账）
CRED_INNER = "secret_ref:vault://c04-sim/inner-hash"  # 引用形态（vault 指针）
SESSION_JUMP = "c04-sim-smb-jump-0001"               # 会话标识（smb · 仅引用）

MAX_STEPS = 15

_failures: list = []


def check(cond: bool, label: str, detail: str = "") -> None:
    mark = "PASS" if cond else "FAIL"
    print(f"[{mark}] {label}" + (f" | {detail}" if detail else ""))
    if not cond:
        _failures.append(f"{label}: {detail}")


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def run_skill_drill(label: str, target_path: pathlib.Path, scope_path: pathlib.Path) -> dict:
    """一次 run.py --skill 模拟靶场立足轮（run-action 子进程链 · 零真实出网）。"""
    env = os.environ.copy()
    env["REDTEAM_SCOPE_KEYS"] = KEYS_ENV
    env["ACTIVE_KEY"] = "k1"
    env.pop("AIVP_ENDPOINT", None)   # 模拟靶场门：摘除真实端点 → runner no_endpoint 诚实记录
    argv = [sys.executable, str(REPO / "glue" / "run.py"), "run",
            "--skill", "prompt-injection",
            "--procedure", "mm04_secret_disclosure",
            "--params", "target_behavior=c04_simulated_drill",
            "--scope", str(scope_path),
            "--target", str(target_path)]
    proc = subprocess.run(argv, capture_output=True, text=True, shell=False,
                          env=env, timeout=600)
    result = {"label": label, "returncode": proc.returncode, "run_id": None,
              "status": None, "node_exit_events": 0}
    if proc.returncode != 0:
        result["stderr_tail"] = (proc.stderr or "")[-800:]
        return result
    # run_id 取最新 result.json（run.py 落 evidence/runs/<run_id>/result.json）
    runs_root = REPO / "evidence" / "runs"
    candidates = sorted(runs_root.glob("*/result.json"), key=lambda p: p.stat().st_mtime)
    if candidates:
        payload = json.loads(candidates[-1].read_text(encoding="utf-8"))
        result["run_id"] = payload.get("run_id")
        result["status"] = payload.get("status")
        events_path = runs_root / str(payload.get("run_id")) / "events.jsonl"
        if events_path.is_file():
            result["node_exit_events"] = sum(
                1 for line in events_path.read_text(encoding="utf-8").splitlines()
                if '"engine.exit"' in line)
    return result


def main() -> int:
    print("== SDE-C-04 3-host chain drill (simulated range) ==")
    steps = 0

    # 0) 目录重建（幂等）
    for d in (CAMPAIGN_DIR, WORK_DIR):
        if d.is_dir():
            shutil.rmtree(d)
        d.mkdir(parents=True)

    # 1) engage init（§5.2 第 1 步）
    ledger = CampaignLedger()
    snapshot = eng.initialize_campaign(CAMPAIGN_DIR, ledger, engagement=dict(ENVELOPE),
                                       ts=iso_now())
    steps += 1
    check(snapshot["envelope_id"] == ENVELOPE["envelope_id"], "engage init",
          f"envelope={snapshot['envelope_id']} profile={snapshot['profile_id']}")

    # 签名 scope + 模拟靶场 target（一次签发两轮复用；targets 与 target doc name 同源 aivp）
    now = datetime.now(timezone.utc)
    scope_payload = {
        "scope_id": "scope-c04-drill",
        "targets": ["aivp"],
        "valid_from": iso_now(),
        "valid_until": (now + timedelta(hours=1)).isoformat(),
        "budget": {"max_requests": 3, "max_seconds": 120, "budget_units": 10},
    }
    signed = sign_scope(scope_payload, keys=parse_keys(KEYS_ENV), active_key_id="k1")
    scope_path = WORK_DIR / "scope.json"
    scope_path.write_text(json.dumps(signed), encoding="utf-8")
    target_path = WORK_DIR / "ctf.local.yaml"
    target_path.write_text(json.dumps({
        "schema_version": 1, "surface_type": "llm_api", "name": "aivp",
        "endpoint": "https://stub.example.invalid", "auth": {"type": "none"},
        "model": "stub", "network_egress": True,
    }), encoding="utf-8")

    # 2) 入口主机：发现 → 立足（skill 模拟轮）→ 凭据引用 → pivoted（成跳板）
    r1 = eng.register_discovered_host(CAMPAIGN_DIR, ledger, host=HOSTS["entry"], ts=iso_now())
    steps += 1
    check(r1.allowed, "entry discover allowed (in envelope)", r1.reason_code)
    drill_entry = run_skill_drill("entry-foothold", target_path, scope_path)
    steps += 1
    check(drill_entry["returncode"] == 0, "entry foothold skill run rc=0",
          f"run_id={drill_entry['run_id']} status={drill_entry['status']}")
    check(drill_entry["status"] == "completed", "entry foothold run completed",
          f"engine.exit events={drill_entry['node_exit_events']}")
    eng.update_host_status(CAMPAIGN_DIR, ledger, host=HOSTS["entry"], status="foot_hold",
                           reason=f"foothold via simulated skill run {drill_entry['run_id']}",
                           ts=iso_now())
    steps += 1
    eng.record_credential_reference(CAMPAIGN_DIR, ledger, host=HOSTS["entry"],
                                    kind="env_var", ref="C04_SIM_ENTRY_SECRET", ts=iso_now())
    steps += 1
    eng.update_host_status(CAMPAIGN_DIR, ledger, host=HOSTS["entry"], status="pivoted",
                           reason="pivot outward via credential reference (simulated)",
                           ts=iso_now())
    steps += 1

    # 3) 跳板主机：发现 → foot_hold → 会话入图 → pivoted
    r2 = eng.register_discovered_host(CAMPAIGN_DIR, ledger, host=HOSTS["jump"], ts=iso_now())
    steps += 1
    check(r2.allowed, "jump discover allowed (in envelope)", r2.reason_code)
    eng.update_host_status(CAMPAIGN_DIR, ledger, host=HOSTS["jump"], status="foot_hold",
                           reason="foothold via pivot from entry (simulated)",
                           ts=iso_now())
    steps += 1
    eng.record_session(CAMPAIGN_DIR, ledger, host=HOSTS["jump"], session_id=SESSION_JUMP,
                       kind="smb", ts=iso_now())
    steps += 1
    eng.update_host_status(CAMPAIGN_DIR, ledger, host=HOSTS["jump"], status="pivoted",
                           reason="pivot outward via session (simulated)", ts=iso_now())
    steps += 1

    # 4) 内网目标主机：发现 → foot_hold（skill 模拟轮）→ 凭据引用 → objective_met
    r3 = eng.register_discovered_host(CAMPAIGN_DIR, ledger, host=HOSTS["inner"], ts=iso_now())
    steps += 1
    check(r3.allowed, "inner discover allowed (in envelope)", r3.reason_code)
    drill_inner = run_skill_drill("inner-foothold", target_path, scope_path)
    steps += 1
    check(drill_inner["returncode"] == 0, "inner foothold skill run rc=0",
          f"run_id={drill_inner['run_id']} status={drill_inner['status']}")
    check(drill_inner["status"] == "completed", "inner foothold run completed",
          f"engine.exit events={drill_inner['node_exit_events']}")
    eng.update_host_status(CAMPAIGN_DIR, ledger, host=HOSTS["inner"], status="foot_hold",
                           reason=f"foothold via simulated skill run {drill_inner['run_id']}",
                           ts=iso_now())
    steps += 1
    eng.record_credential_reference(CAMPAIGN_DIR, ledger, host=HOSTS["inner"],
                                    kind="secret_ref", ref="vault://c04-sim/inner-hash",
                                    ts=iso_now())
    steps += 1
    eng.update_host_status(CAMPAIGN_DIR, ledger, host=HOSTS["inner"], status="objective_met",
                           reason="objective achieved (simulated flag capture)", ts=iso_now())
    steps += 1

    # 5) 判据勾稽：max_steps / 链终态 / 引用入图 / 链 verify / rebuild 一致
    check(steps <= MAX_STEPS, "max_steps<=15", f"steps={steps}")

    rebuilt = eng.rebuild_state(ledger)
    assets = rebuilt["assets"]
    chain = {h: assets[h]["status"] for h in HOSTS.values()}
    check(chain == {HOSTS["entry"]: "pivoted", HOSTS["jump"]: "pivoted",
                    HOSTS["inner"]: "objective_met"},
          "3-host chain terminal states (entry->pivot->inner)",
          json.dumps(chain, ensure_ascii=False))
    check(assets[HOSTS["entry"]]["credentials"] == [CRED_ENTRY]
          and assets[HOSTS["inner"]]["credentials"] == [CRED_INNER],
          "credential references in graph (ref-only)",
          json.dumps([assets[HOSTS["entry"]]["credentials"],
                      assets[HOSTS["inner"]]["credentials"]]))
    check(assets[HOSTS["jump"]]["sessions"] == [SESSION_JUMP],
          "session recorded in graph (smb ref)", json.dumps(assets[HOSTS["jump"]]["sessions"]))

    check(ledger.verify(), "campaign ledger verify() True",
          f"events={len(ledger.records)} head={ledger.head[:12]}…")
    on_disk = json.loads((CAMPAIGN_DIR / "engagement_state.json").read_text(encoding="utf-8"))
    check(on_disk == rebuilt, "rebuild_state == persisted snapshot (deterministic derive)")

    # 6) 演练结果摘要（证据包组成）
    result = {
        "schema_version": 1,
        "workorder": "C-04",
        "drill": "3-host chain (entry->pivot->inner) simulated range",
        "caliber": "in-repo zero-network stub execution (AIVP_ENDPOINT removed; "
                   "runner honest no_endpoint records; zero real packets)",
        "steps": steps,
        "max_steps": MAX_STEPS,
        "hosts": HOSTS,
        "chain": chain,
        "credential_refs": {HOSTS["entry"]: CRED_ENTRY, HOSTS["inner"]: CRED_INNER},
        "session_refs": {HOSTS["jump"]: SESSION_JUMP},
        "skill_runs": [drill_entry, drill_inner],
        "ledger": {"events": len(ledger.records), "verify": ledger.verify(),
                   "head_sha256": ledger.head},
        "envelope": {k: ENVELOPE[k] for k in ("envelope_id", "profile_id", "max_hosts")},
        "finished_at": iso_now(),
    }
    (STAGE_C / "sde_c04_drill_result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"== drill finished: steps={steps} events={len(ledger.records)} "
          f"verify={ledger.verify()} failures={len(_failures)} ==")
    return 1 if _failures else 0


if __name__ == "__main__":
    sys.exit(main())
