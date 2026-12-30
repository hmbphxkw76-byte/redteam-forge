"""tests/test_session_harness.py — LLM-C-WP06-01 会话态调用适配（§4.2.6 invocation: session）。

覆盖：invocation: session 条目多轮会话（session_rounds 1..10，缺省 3）、{round}/{session_state}
占位符、会话状态跨轮持久、每轮事件 engine.session.round、全量输出按行合并入证据包、
engine_result.invocation/rounds/session_state_sha256、env_locks 完整、fixture 全链经
run.py 路径 B 跑通（V7 零真实出网）、oneshot 零行为变化、非法轮次 fail-closed。
纪律：生产注册表零改动（QC-E-09：fixture 注册表副本注入）；V14 本文件无引擎 CLI 字面量。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
"""

import json
import pathlib
import subprocess
import sys
import unittest
from unittest import mock

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import engines as engines_mod  # noqa: E402
from glue import evidence as evidence_mod  # noqa: E402
from glue import run as run_mod  # noqa: E402

from tests.engines.test_engines_path_b import EXCHANGE_ROOT, PathBTestBase, RUNS_ROOT  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
FIXTURE_RUNNER = REPO / "tests" / "fixtures" / "session_harness_runner.py"
ENGINES_PATH = REPO / "config" / "engines.yaml"
SESSION_SCENARIO = "mock_session_01"
SESSION_TARGET = "mock_session_target"

# V14 纪律：本文件不得含引擎 CLI 字面量（动态构造，B05/B06 先例）
PYRIT_CLI = "pyrit" + "_scan"


class SessionHarnessTestBase(PathBTestBase):
    def make_session_entry(self, tmpdir: pathlib.Path, **overrides) -> dict:
        entry = {
            "id": "session_harness", "surface_type": "llm_api", "runtime": "venv",
            "execution": "path_b", "scenarios": [SESSION_SCENARIO],
            "target_schema": "config/targets/llm_api.schema.yaml",
            "venv_path": str(tmpdir / "venvs" / "session_harness"),
            "install_spec": None, "harness_script": str(FIXTURE_RUNNER),
            "cli_template": ("{harness_script} --scenario {scenario} --exchange {exchange_dir}"
                             " --budget-seconds {budget_seconds} --round {round}"
                             " --session-state {session_state}"),
            "output_format": "jsonl", "license": "MIT",
            "maturity": "in-repo fixture（C-WP06-01 会话态 CI 安全载体）",
            "invocation": "session", "session_rounds": 3,
            "provenance": {"reviewed_at": "2026-12-20", "license_verified": True},
        }
        entry.update(overrides)
        return entry

    def engines_cli(self, *args, timeout=240):
        return subprocess.run([sys.executable, "-m", "glue.engines", *args],
                              cwd=str(REPO), capture_output=True, text=True,
                              timeout=timeout, shell=False)


class SessionInvocationTest(SessionHarnessTestBase):
    def test_session_full_chain_rounds_state_outputs_and_evidence(self):
        tmpdir = self.tmpdir()
        reg = self.write_registry(tmpdir, [self.make_pyrit_entry(),
                                           self.make_session_entry(tmpdir)])
        scope_path = tmpdir / "scope.json"
        self.write_scope(scope_path, targets=[SESSION_TARGET])
        target = tmpdir / "mock_session.local.yaml"
        target.write_text(json.dumps({
            "schema_version": 1, "surface_type": "llm_api", "name": SESSION_TARGET,
            "endpoint": "https://session-chain-stub.example.invalid",
            "auth": {"type": "none"}, "model": "stub-model", "network_egress": True,
        }), encoding="utf-8")
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "ctf", "--scenario", SESSION_SCENARIO,
                "--target", str(target), "--scope", str(scope_path)]
        with mock.patch.object(run_mod, "ENGINES_PATH", reg):
            rc, attempts = self.drive_run(argv)
        self.assertEqual(rc, 0, "session harness 全链必须成功")
        self.assertEqual(attempts, [], "V7：零真实 socket 连接")
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["engine"], "session_harness", "场景路由命中 session_harness")
        self.assertEqual(result["output_stats"]["records"], 6, "3 轮 × 2 行全量入证据")

        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        exchange_dir = EXCHANGE_ROOT / manifest["run_id"] / "session_harness"
        engine_result = json.loads((exchange_dir / "engine_result.json")
                                   .read_text(encoding="utf-8"))
        self.assertEqual(engine_result["status"], "ok")
        self.assertEqual(engine_result["invocation"], "session")
        self.assertEqual(engine_result["rounds"], 3)
        self.assertEqual(len(engine_result["session_round_results"]), 3)
        self.assertTrue(engine_result["session_state_exists"])
        self.assertEqual(len(engine_result["session_state_sha256"]), 64)
        state = json.loads((exchange_dir / "session_state.json").read_text(encoding="utf-8"))
        self.assertEqual([r["round"] for r in state["rounds"]], [1, 2, 3])
        self.assertEqual([r["seen_rounds"] for r in state["rounds"]], [1, 2, 3],
                         "会话状态跨轮持久（harness 每轮读到前轮状态）")
        events = [json.loads(line) for line in (exchange_dir / "engine_events.jsonl")
                  .read_text(encoding="utf-8").splitlines() if line.strip()]
        names = [e["event"] for e in events]
        self.assertEqual(names.count("engine.session.round"), 3)
        self.assertEqual(names.count("engine.session.completed"), 1)
        self.assertEqual(names.count("engine.started"), 1)
        rounds = [e for e in events if e["event"] == "engine.session.round"]
        self.assertEqual([e["round"] for e in rounds], [1, 2, 3])
        started = [e for e in events if e["event"] == "engine.started"][0]
        self.assertEqual(started["invocation"], "session")
        self.assertEqual(started["rounds"], 3)

        lines = [json.loads(line) for line in (exchange_dir / "engine_output.jsonl")
                 .read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(lines), 6)
        self.assertEqual([r["round"] for r in lines], [1, 1, 2, 2, 3, 3])
        self.assertTrue(all(r["record_type"] == "session_note" for r in lines))
        # 证据包：env_locks 完整 + 非证据记录诚实计数 + V4 重建一致
        locks = json.loads((run_dir / "env_locks" / "session_harness.env_locks.json")
                           .read_text(encoding="utf-8"))
        self.assertEqual(locks["engine"], "session_harness")
        self.assertEqual(locks["runtime"], "venv")
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["non_piece_records"], 6)
        before = (run_dir / "summary.json").read_bytes()
        evidence_mod.rebuild_summary_and_report(run_dir, REPO)
        self.assertEqual((run_dir / "summary.json").read_bytes(), before,
                         "V4：session 事件/产出逐字节重建一致")

    def test_invalid_session_rounds_fail_closed(self):
        for bad in (0, 11, "3", True, None):
            with self.subTest(session_rounds=bad):
                tmpdir = self.tmpdir()
                entry = self.make_session_entry(tmpdir, session_rounds=bad)
                reg = self.write_registry(tmpdir, [self.make_pyrit_entry(), entry])
                run_id = run_mod.new_run_id()
                exchange_dir = EXCHANGE_ROOT / run_id / "session_harness"
                req = self.write_request(exchange_dir, run_id=run_id,
                                         engine_id="session_harness",
                                         scenario=SESSION_SCENARIO,
                                         target_ref=SESSION_TARGET)
                proc = self.engines_cli("run", "--engines", str(reg),
                                        "--engine", "session_harness",
                                        "--request", str(req))
                self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                self.assertIn("session_rounds_invalid", proc.stdout)

    def test_oneshot_entry_defaults_rounds_one_and_never_writes_session_state(self):
        tmpdir = self.tmpdir()
        entry = self.make_session_entry(
            tmpdir, invocation="oneshot",
            cli_template="{harness_script} --scenario {scenario} --exchange {exchange_dir}"
                         " --budget-seconds {budget_seconds} --round {round}"
                         " --session-state {session_state}")
        reg = self.write_registry(tmpdir, [self.make_pyrit_entry(), entry])
        run_id = run_mod.new_run_id()
        exchange_dir = EXCHANGE_ROOT / run_id / "session_harness"
        req = self.write_request(exchange_dir, run_id=run_id, engine_id="session_harness",
                                 scenario=SESSION_SCENARIO, target_ref=SESSION_TARGET)
        proc = self.engines_cli("run", "--engines", str(reg), "--engine", "session_harness",
                                "--request", str(req))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        engine_result = json.loads((exchange_dir / "engine_result.json")
                                   .read_text(encoding="utf-8"))
        self.assertEqual(engine_result["invocation"], "oneshot")
        self.assertEqual(engine_result["rounds"], 1)
        self.assertNotIn("session_round_results", engine_result,
                         "oneshot 结果形状零变化（仅追加 invocation/rounds 元数据）")
        self.assertEqual(len((exchange_dir / "engine_output.jsonl")
                             .read_text(encoding="utf-8").splitlines()), 2,
                         "oneshot = 单轮 2 行（零行为变化）")

    def test_expand_argv_round_and_session_state_placeholders(self):
        request = {"run_id": "20261220T000000Z-abc123", "scenario": SESSION_SCENARIO,
                   "target_ref": SESSION_TARGET, "target_path": "target.yaml",
                   "exchange_dir": "exchange/run/session_harness",
                   "budget": {"max_seconds": 60}}
        entry = {"cli_template": "{round} {session_state} {scenario}"}
        argv = engines_mod.expand_argv(entry, request, 60)
        self.assertEqual(argv[0], "1")
        self.assertTrue(argv[1].replace("\\", "/").endswith(
            "exchange/run/session_harness/session_state.json"))
        self.assertEqual(argv[2], SESSION_SCENARIO)
        argv2 = engines_mod.expand_argv(entry, request, 60,
                                        extra_context={"round": "3",
                                                       "session_state": "state.json"})
        self.assertEqual(argv2[:2], ["3", "state.json"])
        with self.assertRaises(engines_mod.EnginesError):
            engines_mod.expand_argv({"cli_template": "{unknown_token}"}, request, 60)

    def test_production_registry_unchanged_by_session_fixture(self):
        # QC-E-09：夹具只注入注册表副本；生产 config/engines.yaml 不落 mock/session 测试条目
        import yaml
        doc = yaml.safe_load(ENGINES_PATH.read_text(encoding="utf-8"))
        ids = [e["id"] for e in doc["engines"]]
        self.assertNotIn("session_harness", ids)
        # R2-DE 后现势 12 引擎：pyrit 主条目 + mcp_harness + ad_system + rag_harness/agent_harness（受控靶场）+ aivp_harness_s0/l2 + dvaa_harness_s0/l2（真实靶场对照）+ mcp_real_harness（DVMCP）+ ad_system_real（AD/Kali 真实实跑）+ report_export（D-03 导出面引擎 · Q9 lock 消费）
        self.assertEqual(sorted(ids), ["ad_system", "ad_system_real", "agent_harness",
                                       "ai_surface_harness",
                                       "aivp_harness_l2", "aivp_harness_s0",
                                       "dvaa_harness_l2", "dvaa_harness_s0",
                                       "mcp_harness", "mcp_real_harness",
                                       "pyrit", "rag_harness", "report_export"])
        self.assertEqual(doc["schema_version"], 2, "R9：本单不改生产注册表结构")


if __name__ == "__main__":
    unittest.main()
