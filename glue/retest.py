"""glue/retest.py — 发现复验 k/n 判定（V13；§3.3/§5.4/§7.4 术语 #20；QC-05 独立 CLI）。

三态行为规格（clean-room，D4；§5.4 原文口径"新会话重跑同一疑似发现 k 次"）：
对一个原始 run 事件链中 finding.recorded 的疑似发现，经 glue/run.py 唯一入口（§4.3）
以同一场景参数新会话复跑 k 次，聚合判定三态——
  - Verified      = k 次全部复现（k/n 达标 → 非偶发；自动满足"验证成功"，
                    §6.4 行 2"k/n 复验产 Verified 发现"）；
  - Unstable      = 0 < 复现 < k（偶发不稳定）；
  - Needs review  = 0 次复现（疑似误报）或存在不可判定复跑（denied/failed/
                    spawn 失败等非 evaluable 结果，诚实降级待人工复核）。
单复跑复现信号（两信号任一即复现，均为事件链内可审计事实）：
  ① 引擎证据：复跑 events 的 evidence.assessed 中该发现关联控制项 failures >= 1
    （真实路径：攻击再次成功；控制项标签键 control_id/rt_id 与 §5.1 适配同构）；
  ② 操作层：复跑事件链存在同 finding_id 的 finding.recorded（操作层复现声明）。
复验产出（append-only，§5.5）：复验记录追加原始 run 的 retest/<finding-id>.jsonl
（每复跑一行 {seq, retest_run_id, outcome, reproduced, ts} + 末行聚合 verdict）；
verdict 以 finding.retested 事件入原始 run 事件链（V4：报告准入为 events+result
确定性函数），并经 glue/evidence.refresh_summary_and_report 重建回写 summary/report
（V6 联动：复验状态影响报告准入）。同一发现重复复验 = 追加新记录与新事件，
准入取最新 verdict（latest-wins）。

纪律：独立 CLI 不 import glue/run.py 任何内部（QC-05：复验经调用 run.py 子进程，
V1 无反向边）；仅依赖 glue/evidence 叶模块（链写/链读/准入域，V1 单向边已登记）。
fail-closed（§4.1/§4.4⑤ 精神）：run 不存在/manifest 损坏/事件链校验不过/发现缺失/
repeats 非法/finding_id 非白名单/关联控制项未注册/复跑后新 run 目录歧义/复跑链损坏
一律拒绝（RetestError → EXIT_FAILED）；结构性中止时已观察记录保留、不产 verdict。
"""

import argparse
import json
import pathlib
import re
import subprocess
import sys
from datetime import datetime, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from glue.evidence import (CONTROL_IDS, RETEST_NEEDS_REVIEW, RETEST_UNSTABLE,  # noqa: E402
                           RETEST_VERIFIED, append_event, read_chain,
                           refresh_summary_and_report, verify_chain)

REPO = pathlib.Path(__file__).resolve().parents[1]
RUNS_ROOT = REPO / "evidence" / "runs"

EXIT_OK = 0
EXIT_FAILED = 4                              # 与 run.py fail-closed 终态同口径

# §7.3(6) R6 同一规格的本地实现（独立 CLI 不 import run.py，QC-05；单一出处 = 方案 R6）
RUN_ID_RE = re.compile(r"\d{8}T\d{6}Z-[0-9a-z]{6}")
FINDING_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")   # 文件名白名单（防穿越）
MAX_REPEATS = 20                             # 复验循环上界（Governor 精神，防失控循环）
SPAWN_TIMEOUT_SECONDS = 900                  # 复跑外层超界（> run.py 内层 Governor 默认 600s）

EVALUABLE_OUTCOMES = ("completed", "dry_run")   # 可判定复跑终态；其余 = 不可判定


class RetestError(Exception):
    """fail-closed 结构性错误（run/发现/参数/链非法），转换为 EXIT_FAILED。"""


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _validated_run_id(raw: str) -> str:
    """--run-id 白名单校验（R6 格式 + 防路径穿越）。"""
    if not RUN_ID_RE.match(raw or ""):
        raise RetestError(f"run_id_invalid:{raw}")
    return raw


def _validated_finding_id(raw: str) -> str:
    """--finding-id 白名单校验（retest/<finding-id>.jsonl 文件名安全）。"""
    if not raw or not FINDING_ID_RE.fullmatch(raw):
        raise RetestError(f"finding_id_invalid:{raw}")
    return raw


def _validated_repeats(raw: int) -> int:
    if not isinstance(raw, int) or isinstance(raw, bool) or raw < 1 or raw > MAX_REPEATS:
        raise RetestError(f"repeats_invalid:{raw}")
    return raw


# ── 复现判定与聚合（纯函数，V13 行为规格） ────────────────────────────────────

def _finding_control_id(finding: dict):
    """发现关联控制项标签键（与 §5.1 适配 CONTROL_TAG_KEYS 同构双键口径）。"""
    for key in ("control_id", "rt_id"):
        if key in finding:
            return str(finding[key]).strip().upper()
    return None


def run_reproduced_finding(events, finding: dict) -> bool:
    """单复跑事件链 → 该发现是否复现（信号①引擎证据 / 信号②操作层记录，任一即真）。"""
    control_id = _finding_control_id(finding)
    for record in events:
        event = record.get("event")
        if (event == "finding.recorded"
                and record.get("finding_id") == finding.get("finding_id")):
            return True                                        # 信号②：操作层复现声明
        if (control_id is not None and event == "evidence.assessed"
                and isinstance(record.get("controls"), dict)):
            counts = record["controls"].get(control_id)
            if isinstance(counts, dict) and counts.get("failures", 0) >= 1:
                return True                                    # 信号①：攻击再次成功
    return False


def aggregate_retest(records, repeats: int) -> dict:
    """k/n 聚合三态（§5.4）：全复现 Verified；部分 Unstable；零复现或含不可判定复跑
    Needs review（retest_incomplete / retest_no_reproduction）。"""
    _validated_repeats(repeats)
    if len(records) != repeats:
        raise RetestError("records_incomplete")
    evaluable = [r for r in records if r.get("outcome") in EVALUABLE_OUTCOMES]
    reproduced = sum(1 for r in evaluable if r.get("reproduced"))
    if len(evaluable) < repeats:
        return {"verdict": RETEST_NEEDS_REVIEW, "reproduced": reproduced,
                "repeats": repeats, "evaluable": len(evaluable),
                "reason": "retest_incomplete"}
    if reproduced == repeats:
        return {"verdict": RETEST_VERIFIED, "reproduced": reproduced,
                "repeats": repeats, "evaluable": repeats, "reason": "retest_k_of_k"}
    if reproduced > 0:
        return {"verdict": RETEST_UNSTABLE, "reproduced": reproduced,
                "repeats": repeats, "evaluable": repeats, "reason": "retest_partial"}
    return {"verdict": RETEST_NEEDS_REVIEW, "reproduced": 0,
            "repeats": repeats, "evaluable": repeats, "reason": "retest_no_reproduction"}


# ── 复验执行（独立 CLI；复跑经 run.py 子进程，§4.3 唯一入口） ─────────────────

def _find_finding(events, finding_id: str):
    for record in reversed(events):
        if record.get("event") == "finding.recorded" and \
                record.get("finding_id") == finding_id:
            return record
    return None


def _build_spawn_argv(params: dict) -> list:
    """复跑 argv = [解释器, glue/run.py, run, ...原 run 场景参数]（QC-05 经 run.py 复跑）。

    基线旗标不带（复现判定只看控制项计数，与回归对比无关）；载荷三参忠实透传
    （与原 run 同攻击载荷）；空值旗标省略（run.py 自行走 intent 默认/缺省语义）。
    """
    intent = params.get("intent") or ""
    scenario = params.get("scenario") or ""
    if not intent or not scenario:
        raise RetestError("manifest_params_incomplete")
    argv = [sys.executable, str(REPO / "glue" / "run.py"), "run",
            "--intent", str(intent), "--scenario", str(scenario)]
    if params.get("target"):
        argv += ["--target", str(params["target"])]
    if params.get("scope"):
        argv += ["--scope", str(params["scope"])]
    if params.get("dry_run"):
        argv.append("--dry-run")
    if params.get("payload_dir"):
        argv += ["--payload-dir", str(params["payload_dir"])]
    if params.get("payload_variant"):
        argv += ["--payload-variant", str(params["payload_variant"])]
    for spec in params.get("payload_param") or []:
        argv += ["--payload-param", str(spec)]
    return argv


def _read_outcome(new_dir: pathlib.Path) -> str:
    try:
        result = json.loads((new_dir / "result.json").read_text(encoding="utf-8"))
        return str(result.get("status") or "unknown")
    except (OSError, ValueError):
        return "unknown"


def _existing_line_count(jsonl_path: pathlib.Path) -> int:
    """追加式 seq 续接（同发现重复复验不覆盖历史记录）；损坏即拒（fail-closed）。"""
    if not jsonl_path.exists():
        return 0
    count = 0
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            json.loads(line)
        except ValueError:
            raise RetestError("retest_records_corrupt") from None
        count += 1
    return count


def _append_jsonl(jsonl_path: pathlib.Path, entries) -> None:
    with jsonl_path.open("a", encoding="utf-8") as fh:
        for entry in entries:
            fh.write(json.dumps(entry, ensure_ascii=False, separators=(",", ":")) + "\n")


def _cmd_retest(args) -> int:
    run_id = _validated_run_id(args.run_id)
    finding_id = _validated_finding_id(args.finding_id)
    repeats = _validated_repeats(args.repeats)
    run_dir = RUNS_ROOT / run_id
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.exists():
        raise RetestError(f"run_not_found:{run_id}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except ValueError:
        raise RetestError(f"manifest_corrupt:{run_id}") from None
    chain_status = verify_chain(run_dir)
    if chain_status["status"] != "ok":
        raise RetestError(f"chain_{chain_status['status']}:{run_id}")
    finding = _find_finding(read_chain(run_dir), finding_id)
    if finding is None:
        raise RetestError(f"finding_not_found:{finding_id}")
    control_id = _finding_control_id(finding)
    if control_id is not None and control_id not in CONTROL_IDS:
        raise RetestError(f"finding_control_unknown:{control_id}")

    spawn_argv = _build_spawn_argv(manifest.get("params") or {})
    retest_dir = run_dir / "retest"
    retest_dir.mkdir(exist_ok=True)
    jsonl_path = retest_dir / f"{finding_id}.jsonl"
    next_seq = _existing_line_count(jsonl_path) + 1

    records = []
    for _ in range(repeats):
        before = {p.name for p in RUNS_ROOT.iterdir()} if RUNS_ROOT.exists() else set()
        outcome, new_dir = "spawn_failed", None
        try:
            subprocess.run(args=spawn_argv, shell=False, capture_output=True,
                           timeout=SPAWN_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            outcome = "spawn_timeout"
        new_dirs = [p for p in RUNS_ROOT.iterdir()
                    if p.name not in before and p.is_dir()]
        if len(new_dirs) > 1:
            raise RetestError("new_run_dirs_ambiguous")   # fail-closed：不猜测归属
        if len(new_dirs) == 1:
            new_dir = new_dirs[0]
            outcome = _read_outcome(new_dir)
        reproduced = False
        if new_dir is not None and outcome in EVALUABLE_OUTCOMES:
            # 复跑链损坏双闸（C P3 补救，docstring 第 9 类兑现）：哈希链校验 +
            # JSON 解错；篡改可检（§4.4⑤），损坏即 fail-closed 不产 verdict。
            chain_status = verify_chain(new_dir)
            if chain_status["status"] != "ok":
                raise RetestError(f"rerun_chain_{chain_status['status']}:{new_dir.name}")
            try:
                reproduced = run_reproduced_finding(read_chain(new_dir), finding)
            except ValueError:
                raise RetestError("rerun_chain_corrupt") from None
        records.append({"seq": next_seq, "retest_run_id": new_dir.name if new_dir else None,
                        "outcome": outcome, "reproduced": reproduced, "ts": _iso_now()})
        _append_jsonl(jsonl_path, [records[-1]])          # 观察记录边跑边写（append-only）
        next_seq += 1

    verdict = aggregate_retest(records, repeats)
    _append_jsonl(jsonl_path, [{**verdict, "seq": next_seq, "ts": _iso_now()}])
    append_event(run_dir, {"event": "finding.retested", "ts": _iso_now(),
                           "finding_id": finding_id, **verdict,
                           "retest_records": f"retest/{finding_id}.jsonl"})
    # V6 联动：复验状态进报告准入——summary/report 按 events+result 重建回写（V4 同函数）
    refresh_summary_and_report(run_dir)
    print(json.dumps({"retest": {"finding_id": finding_id, **verdict,
                                 "retest_records": f"retest/{finding_id}.jsonl"}},
                     ensure_ascii=False))
    return EXIT_OK


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="glue/retest.py",
        description="发现复验 k/n 三态判定（V13；复跑经 glue/run.py 唯一入口，§4.3/QC-05）")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_retest = sub.add_parser("retest", help="复验原始 run 中的疑似发现 k 次")
    p_retest.add_argument("--run-id", required=True, help="原始 run id（R6 格式）")
    p_retest.add_argument("--finding-id", required=True,
                          help="复验目标发现 id（finding.recorded 事件链内）")
    p_retest.add_argument("--repeats", type=int, required=True,
                          help=f"复跑次数 k（1..{MAX_REPEATS}）")
    return parser


def main(argv=None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.cmd == "retest":
            return _cmd_retest(args)
    except RetestError as exc:
        print(f"retest.py fail-closed: {exc}", file=sys.stderr)
        return EXIT_FAILED
    parser.error(f"unknown subcommand: {args.cmd}")
    return EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())
