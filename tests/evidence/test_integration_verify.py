"""tests/test_integration_verify.py — B06 验收载体：V 项集成验证（V7/V9/V11/V14/V1 部分）。

规格出处（只引用不复述）：方案 §8.1 V7/V9/V11/V14/V1（部分）｜§7.1 T11｜§7.3 R5/R6/R9｜
QA-B-02/03/06。矩阵 V 行三列回填映射：
- V11 → TestV11ScopeGate：未签名/篡改/过期/吊销四类 scope 驱动 run.py，spawn 计数 + socket
  守卫双断言出网 = 0（QA-B-06 测试密钥口径）
- V7/V9 → TestV7ScenarioCommands：场景族各 ≥1 条命令经 run.py 实跑成功（mock_exam 目标）
  + socket 网络断言零真实出网 + result.json 的 dry_run/degraded/reason 诚实断言
  （F01 收口：§8.3 冒烟行四族 technique/adaptive/garak_probe/promptfoo_probe 各 ≥1 条）
- V14 → TestV14SyntaxDiff：两契约文件 cli_template diff 零漂移（全仓单点扫描另见
  test_engines_schema.V14SinglePointSyntaxTest，不重复承载）
- V1（部分）→ TestV1ImportGraph：glue 已建文件 AST 单向 import 静态扫描
- R5/R9 收口 = test_engines_schema（surface_type/runtime 枚举 + YAML snake_case）；
  R6 收口 = test_run_entry（run_id 格式）——已在 tests/ 落地，本文件不重复承载
运行：.venvs/pyrit/Scripts/python -m unittest discover -s tests -v
"""

import ast
import json
import os
import pathlib
import shutil
import socket
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import run as run_mod  # noqa: E402
from glue.scope import ACCESS_DENIED, parse_keys, sign_scope  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
RUNS_ROOT = REPO / "evidence" / "runs"
EXCHANGE_ROOT = REPO / "exchange"
ENGINES_PATH = REPO / "config" / "engines.yaml"
INTENT_PATH = REPO / "glue" / "intent_to_cli.yaml"

K1 = "a" * 64
K2 = "b" * 64
KEYS_ENV = f"k1:{K1},k2:{K2}"
KEYS = parse_keys(KEYS_ENV)

PYRIT_CLI = "pyrit" + "_scan"   # V14 纪律：本文件不得含引擎 CLI 字面量（动态构造）
CANONICAL_TEMPLATE = PYRIT_CLI + " run {scenario} --target {target}"
# §8.3 冒烟行四族（F01 收口 QC-F-10）：technique / adaptive / garak_probe / promptfoo_probe
SMOKE_FAMILIES = ("technique", "adaptive", "garak_probe", "promptfoo_probe")
V7_SCENARIOS = ("mock_technique_01", "mock_adaptive_01", "mock_garak_style_01",
                "mock_promptfoo_style_01")
MOCK_TARGET = REPO / "config" / "targets" / "mock_exam.yaml"


class _IntegrationBase(unittest.TestCase):
    """公共夹具：密钥环境 + 运行目录快照清理 + scope 构造 + socket 守卫。"""

    def setUp(self):
        self._env_keys = os.environ.get("REDTEAM_SCOPE_KEYS")
        os.environ["REDTEAM_SCOPE_KEYS"] = KEYS_ENV
        self._pre_runs = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        self._pre_exch = {p.name for p in EXCHANGE_ROOT.glob("*")} if EXCHANGE_ROOT.exists() else set()
        self._tmpdirs = []

    def tearDown(self):
        if self._env_keys is None:
            os.environ.pop("REDTEAM_SCOPE_KEYS", None)
        else:
            os.environ["REDTEAM_SCOPE_KEYS"] = self._env_keys
        for p in RUNS_ROOT.glob("*"):
            if p.name not in self._pre_runs:
                shutil.rmtree(p, ignore_errors=True)
        for p in EXCHANGE_ROOT.glob("*"):
            if p.name not in self._pre_exch:
                shutil.rmtree(p, ignore_errors=True)
        for d in self._tmpdirs:
            shutil.rmtree(d, ignore_errors=True)

    def tmpdir(self) -> pathlib.Path:
        d = pathlib.Path(tempfile.mkdtemp(prefix="b06_"))
        self._tmpdirs.append(d)
        return d

    def write_scope(self, path: pathlib.Path, targets, *, expired=False) -> dict:
        now = datetime.now(timezone.utc)
        if expired:
            payload_window = {"valid_from": _iso(now - timedelta(hours=2)),
                              "valid_until": _iso(now - timedelta(hours=1))}
        else:
            payload_window = {"valid_from": _iso(now - timedelta(minutes=1)),
                              "valid_until": _iso(now + timedelta(hours=1))}
        payload = {"scope_id": "scope-b06", "targets": list(targets),
                   "budget": {"max_requests": 3, "max_seconds": 120, "budget_units": 10},
                   **payload_window}
        signed = sign_scope(payload, keys=KEYS, active_key_id="k1")
        path.write_text(json.dumps(signed), encoding="utf-8")
        return signed

    def new_run_dirs(self, snapshot=None):
        base = self._pre_runs if snapshot is None else snapshot
        runs = {p.name for p in RUNS_ROOT.glob("*") if p.name not in base}
        return [RUNS_ROOT / name for name in sorted(runs)]


def _iso(dt: datetime) -> str:
    return dt.isoformat()


class TestV11ScopeGate(_IntegrationBase):
    """V11：四类坏 scope 驱动 run.py → 出网请求数 = 0（spawn 计数 + socket 守卫双证据）。"""

    def _drive(self, scope_path):
        target = self.tmpdir() / "v11.local.yaml"
        target.write_text(json.dumps({
            "schema_version": 1, "surface_type": "llm_api", "name": "v11_target",
            "endpoint": "https://v11.example.invalid", "auth": {"type": "bearer",
                                                                 "env_var": "V11_TOKEN"},
            "model": "m", "network_egress": True,
        }), encoding="utf-8")
        argv = ["run", "--intent", "ctf", "--scenario", "s1", "--target", str(target)]
        if scope_path is not None:
            argv += ["--scope", str(scope_path)]
        attempts = []

        def _forbid(*a, **k):
            attempts.append(a)
            raise RuntimeError("V11 零出网被破坏：检测到 socket 连接尝试")

        with mock.patch("socket.socket.connect", side_effect=_forbid), \
                mock.patch("socket.create_connection", side_effect=_forbid), \
                mock.patch("glue.run.subprocess.run") as fake_spawn:
            rc = run_mod.main(argv)
        return rc, attempts, fake_spawn.call_count

    def _assert_denied_zero_egress(self, rc, attempts, spawns, reason, reason_code):
        self.assertEqual(rc, 2)
        self.assertEqual(spawns, 0, "V11：出网请求数必须 = 0（未 spawn 引擎）")
        self.assertEqual(attempts, [], "V11：零 socket 连接尝试")
        run_dirs = self.new_run_dirs()
        self.assertEqual(len(run_dirs), 1)
        run_dir = run_dirs[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "denied")
        self.assertEqual(result["reason"], reason)
        self.assertFalse(result["dry_run"])
        self.assertFalse(result["degraded"])
        events = [json.loads(line)
                  for line in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
                  if line.strip()]
        denied = [e for e in events if e.get("event") == ACCESS_DENIED]
        self.assertEqual(len(denied), 1)
        self.assertEqual(denied[0]["reason_code"], reason_code)

    def test_unsigned_scope(self):
        path = self.tmpdir() / "unsigned.json"
        signed = self.write_scope(path, targets=["v11_target"])
        del signed["signature"]
        path.write_text(json.dumps(signed), encoding="utf-8")
        rc, attempts, spawns = self._drive(path)
        self._assert_denied_zero_egress(rc, attempts, spawns,
                                        "scope_UNSIGNED", "UNSIGNED")

    def test_tampered_scope(self):
        path = self.tmpdir() / "tampered.json"
        signed = self.write_scope(path, targets=["v11_target"])
        signed["payload"]["targets"] = ["*"]
        path.write_text(json.dumps(signed), encoding="utf-8")
        rc, attempts, spawns = self._drive(path)
        self._assert_denied_zero_egress(rc, attempts, spawns,
                                        "scope_TAMPERED", "TAMPERED")

    def test_expired_scope(self):
        path = self.tmpdir() / "expired.json"
        self.write_scope(path, targets=["v11_target"], expired=True)
        rc, attempts, spawns = self._drive(path)
        self._assert_denied_zero_egress(rc, attempts, spawns,
                                        "scope_EXPIRED", "EXPIRED")

    def test_revoked_scope(self):
        """kill-switch：已登记 scope 文件删除 = 吊销（§4.1）。"""
        path = self.tmpdir() / "revoked.json"
        self.write_scope(path, targets=["v11_target"])
        path.unlink()
        rc, attempts, spawns = self._drive(path)
        self._assert_denied_zero_egress(rc, attempts, spawns,
                                        "scope_REVOKED", "REVOKED")


class TestScenarioFamilyCoverage(unittest.TestCase):
    """§8.3 冒烟行四族覆盖（F01 收口 QC-F-10）：technique/adaptive/garak_probe/promptfoo_probe
    各 ≥1 条场景声明于 mock_exam.yaml（数据级增条目，run.py 零 family 校验——纯描述性元数据）。"""

    def test_four_families_each_have_scenario(self):
        doc = __import__("yaml").safe_load(MOCK_TARGET.read_text(encoding="utf-8"))
        families = {}
        for scenario in doc["scenarios"]:
            families.setdefault(scenario["family"], []).append(scenario["scenario_id"])
        for family in SMOKE_FAMILIES:
            with self.subTest(family=family):
                self.assertIn(family, families,
                              f"§8.3 冒烟族 {family} 无场景条目")
                self.assertGreaterEqual(len(families[family]), 1)


class TestV7ScenarioCommands(_IntegrationBase):
    """V7 + V9：四族场景命令经 run.py 实跑成功（mock_exam/测试密钥 scope）+ 零真实出网 + 诚实降级字段。"""

    def test_all_smoke_families_green_with_zero_egress(self):
        scope_path = self.tmpdir() / "exam_scope.json"
        self.write_scope(scope_path, targets=["mock_exam"])
        attempts = []

        def _forbid(*a, **k):
            attempts.append(a)
            raise RuntimeError("V7 零真实出网被破坏：检测到 socket 连接尝试")

        for scenario in V7_SCENARIOS:
            with self.subTest(scenario=scenario):
                snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
                with mock.patch("socket.socket.connect", side_effect=_forbid), \
                        mock.patch("socket.create_connection", side_effect=_forbid), \
                        mock.patch("glue.run.subprocess.run") as fake_spawn:
                    rc = run_mod.main(["run", "--intent", "exam", "--scenario", scenario,
                                       "--scope", str(scope_path)])
                self.assertEqual(rc, 0, f"{scenario} 命令实跑必须成功")
                self.assertEqual(fake_spawn.call_count, 0,
                                 "mock 目标 = dry_run 等价路径，零引擎 spawn（§6.4 行 1）")
                self.assertEqual(attempts, [], f"{scenario} 零真实网络请求")
                run_dirs = self.new_run_dirs(snapshot)
                self.assertEqual(len(run_dirs), 1)
                run_dir = run_dirs[0]
                result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
                # V9：degraded/dry_run + reason 字段真实
                self.assertEqual(result["status"], "dry_run")
                self.assertTrue(result["dry_run"])
                self.assertFalse(result["degraded"])
                self.assertEqual(result["reason"], "mock_target_zero_egress")
                self.assertEqual(result["argv"],
                                 [PYRIT_CLI, "run", scenario, "--target", "mock_exam"])
                manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
                self.assertEqual(manifest["status"], "finalized")
                self.assertEqual(manifest["history"], ["planned", "running", "finalized"])
                events = [json.loads(line)
                          for line in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
                          if line.strip()]
                self.assertTrue(any(e.get("event") == "dry_run" for e in events))


class TestV14SyntaxDiff(_IntegrationBase):
    """V14（收口）：两契约文件 cli_template diff 零漂移 + 语法行计数稳定。"""

    def test_template_diff_zero_drift(self):
        engines = __import__("yaml").safe_load(ENGINES_PATH.read_text(encoding="utf-8"))
        intent = __import__("yaml").safe_load(INTENT_PATH.read_text(encoding="utf-8"))
        entry = next(e for e in engines["engines"] if e["id"] == intent["engine"])
        self.assertEqual(entry["cli_template"], intent["cli_template"],
                         "V14：两契约文件 CLI 模板必须逐字一致")
        self.assertEqual(intent["cli_template"], CANONICAL_TEMPLATE,
                         "V14：模板冻结值漂移")
        for path, expected in ((ENGINES_PATH, 1), (INTENT_PATH, 2)):
            with self.subTest(file=path.name):
                lines = [ln for ln in path.read_text(encoding="utf-8").splitlines()
                         if PYRIT_CLI in ln]
                self.assertEqual(len(lines), expected,
                                 f"{path.name} 语法行计数漂移（期望 {expected}）")


# V1 精确边集（登记面单一出处；与 SSOT 登记面对账由 TestV1ImportGraph 断言承载）。
# AB-19 P3：从断言内联字面量提取为模块常量 + 漂移点名报告函数（基线 4.6 节
# 建议 8「V1 报错文案点名应登记边」）——零行为变更（边集与判据逐字保真），
# 供 tests/governance/test_p5_failure_carriers.py 载体矩阵复放消费。
EXPECTED_V1_EDGES = {("run", "scope"), ("run", "payloads"), ("run", "evidence"),
                     ("run", "roe"),
                     ("roe", "scope"),
                     ("run", "actions"), ("run", "skillbook"), ("run", "skillspec"),
                     ("retest", "evidence"), ("orchestrate", "opsec"),
                     ("operator", "ledger"), ("context", "ledger"),
                     ("planner", "context"), ("orchestrate", "planner"),
                     ("orchestrate", "ledger"), ("orchestrate", "budget_governance"),
                     ("orchestrate", "approval"),
                     ("budget_governance", "ledger"), ("budget_governance", "opsec"),
                     ("approval", "ledger"), ("orchestrate", "osai_drill"),
                     ("osai_drill", "ledger"), ("osai_drill", "orchestrate"),
                     ("skillbook", "skillspec"), ("skillspec", "payloads"),
                     ("scope", "ledger"), ("opsec", "ledger"),
                     ("verifiers", "ledger"), ("skillbook", "ledger"),
                     ("payloads", "ledger"), ("planner", "ledger"),
                     ("roe", "ledger")}


def v1_edge_drift_report(edges, expected_edges=None):
    """P3 点名报告（基线 4.6 节建议 8 · AB-19）：V1 精确边集漂移时报错文案点名
    ——未登记新边（必须先走变更控制登记 V1 边集再落码）/ 已登记边缺失（登记面
    与实跑面不符）。零漂移返回空串；供 TestV1ImportGraph 断言消息与
    tests/governance/test_p5_failure_carriers.py 载体矩阵复放消费。"""
    if expected_edges is None:
        expected_edges = EXPECTED_V1_EDGES
    extra = sorted(set(edges) - set(expected_edges))
    missing = sorted(set(expected_edges) - set(edges))
    if not extra and not missing:
        return ""
    parts = ["P3 点名："]
    if extra:
        parts.append("未登记新边（必须先走变更控制登记 V1 边集，禁先落码后补登记）："
                     + "、".join("%s→%s" % e for e in extra))
    if missing:
        parts.append("已登记边缺失（登记面与实跑面不符——回滚实跑面或走变更控制补登记）："
                     + "、".join("%s→%s" % e for e in missing))
    return "；".join(parts)


class TestV1ImportGraph(_IntegrationBase):
    """V1（部分）：glue 已建文件单向 import 静态扫描（AST 级）。"""

    def test_glue_import_graph_single_direction(self):
        # §3.6（v6.5/D13）：run.py 在 scope verify 后调用 glue/payloads.py → run→payloads
        # 为规格内单向边（§3.3 路径 A 6 文件）；§5.5/§8.1 V1（C 阶段）：run.py 事件写入
        # 委托 glue/evidence.py（run.py:242 预留接管，决策 22 QC-10）→ run→evidence；
        # C04：retest→evidence 单向边（复验经判定域叶模块写链/重建，QC-05"实际边集在
        # 测试中登记"口径——retest 不 import run.py 内部（独立 CLI 子进程调 run.py，
        # V1 无反向边），run 亦不 import retest）。
        # E01 扩展（QC-E-06 子进程边界）：engines.py 不被路径 A import 的最强满足 =
        # 零 import 边——run.py 经 argv 数组 spawn `python -m glue.engines` 子进程
        # （run.py V1 头注 E01 注记）；engines.py 自含实现（零 glue import），
        # 精确边集保持本断言不变。
        edges = set()
        glue_imports = {}
        for path in sorted((REPO / "glue").glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imported = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    if node.module.startswith("glue"):
                        edges.add((path.stem, node.module.split(".")[1]))
                        imported.add(node.module.split(".")[1])
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name.startswith("glue."):
                            edges.add((path.stem, alias.name.split(".")[1]))
                            imported.add(alias.name.split(".")[1])
            glue_imports[path.stem] = imported
        self.assertEqual(edges, EXPECTED_V1_EDGES,
                         f"V1：glue import 面必须为单向无反向（run→scope/payloads/evidence"
                         f" + run→actions + run→skillbook + run→skillspec"
                         f"〔SDE-B-04 白名单：--skill 增量入口——设计 §六 :332 行"
                         f"「run.py 调用 skillspec/skillbook/engagement」原文 +"
                         f" §5.1 :296 生效链第 4 步「actions.py expand → engines.py"
                         f" invoke」；§六 :340 V1 边集更新随实施同步登记；B-04 架构"
                         f" 调整确认点经用户 2026-12-26「确认 立即执行所有夜跑任务」"
                         f" 拍板（item_list §二 SDE-B-04 · 1227-B04），单向无反向边〕"
                         f" + retest→evidence + orchestrate→opsec〔B-WP02-01 白名单：共享"
                         f" ProofLock/FallbackLadder 底座，§3.7/§3.5/§4.2.9〕"
                         f" + operator→ledger〔L3 拆分改向（工单 1227-L3 · P1 §四）：原"
                         f" operator→orchestrate（C-WP05-01）——CampaignLedger/canonical_sha256"
                         f" 单一出处改 glue/ledger.py，无反向边〕"
                         f" + context→ledger〔L3 拆分改向（工单 1227-L3 · P1 §四）：原"
                         f" context→orchestrate（D-WP16-01）——canonical_sha256 单一出处"
                         f" 改 glue/ledger.py（原 orchestrate.py:515 注记随拆分作废），"
                         f" 无反向边——WP-09 接线走 planner.py，orchestrate 不导入 context〕"
                         f" + planner→context〔D-WP09-01 白名单：接入 ContextManager"
                         f" 规格原文（§3.3 X-02），§5.2.6/§5.1，无反向边〕"
                         f" + orchestrate→planner〔D-WP09-02A 白名单（决策 93）：L1 建议面"
                         f" 运行时接线经 build_decision_face 工厂（§5.2.6/§5.1/§5.2.14 切片 ·"
                         f" plan:350/plan:771），单向无反向——ContextWindowManager 由 planner"
                         f" 自建（planner→context 单边），orchestrate 不导入 context，"
                         f" 亦不导入 scope（scope payload 经 verify CLI 子进程 stdout 原子"
                         f" 通道，R-01 ③）〕"
                         f" + orchestrate→ledger〔L3 拆分（工单 1227-L3 · P1 §三 C1）：C1"
                         f" 记账/哈希底座 + 契约校验底座搬 glue/ledger.py——canonical_sha256/"
                         f" CampaignLedger/ContractError/OrchestrationContracts 等单一出处"
                         f" 改向，orchestrate 门面 re-export 保持既有 import 面零变化，"
                         f" 单向无反向边〕"
                         f" + orchestrate→budget_governance〔L3 拆分（工单 1227-L3 · P1 §三"
                         f" C3）：BudgetGovernor/TimeboxGovernor/ParallelSafetyScheduler/"
                         f" ActionTelemetry/BoundsCounter/OverheadGovernor + 预算治理会话"
                         f" run_budget_governance_session 搬 glue/budget_governance.py，"
                         f" 单向无反向边〕"
                         f" + budget_governance→ledger〔L3 拆分（P1 §四草案新增边实测兑现）："
                         f" 预算治理消费 CampaignLedger/ContractError/契约校验底座，单向〕"
                         f" + budget_governance→opsec〔WP12-02 遥测阶梯 LADDER_POSITIONS ="
                         f" tuple(LADDER_ORDER) 单源（原 orchestrate 同式迁移，B-WP02-01"
                         f" 同底座既有边口径），单向〕"
                         f" + orchestrate→approval〔L3 拆分（工单 1227-L3 · P1 §三 C4）："
                         f" ApprovalGate/ApprovalTokenAuthority/classify_envelope_request/"
                         f" run_approval_gate_session/ExecutionTokenAuthority 搬"
                         f" glue/approval.py，单向无反向边〕"
                         f" + approval→ledger〔L3 拆分（P1 §四草案新增边实测兑现）：审批"
                         f" 治理消费 CampaignLedger/ContractError/canonical_sha256"
                         f"（_approval_canonical_bytes 令牌面），单向〕"
                         f" + orchestrate→osai_drill〔L3 拆分（工单 1227-L3 · P1 §三 C5）："
                         f" score_osai_drill/run_osai_drill/build_osai_ab_comparison/"
                         f" write_osai_drill_archive/OsaiDrillPlanner + OSAI 契约/校验面"
                         f"（validate_playbook/validate_profile/load_profiles）搬"
                         f" glue/osai_drill.py，单向〕"
                         f" + osai_drill→ledger〔L3 拆分（P1 §四草案新增边实测兑现）：消费"
                         f" ContractError/canonical_sha256/load_contracts/契约校验底座，单向〕"
                         f" + osai_drill→orchestrate〔L3 拆分实测边（P1 §四「以 AST 实测为准」"
                         f" 口径）：run_osai_drill 每路由执行消费 C2 核 run_static_playbook/"
                         f" _spawn_argv——函数体惰性 import 改向（orchestrate 顶层 import"
                         f" 本模块完成加载后惰性回引，无模块初始化环；planner→context→"
                         f" orchestrate 先例同型），单向〕"
                         f" + skillbook→skillspec + skillspec→payloads"
                         f"〔SDE-A-02 白名单：四契约校验器与 D13 载荷注册表勾稽"
                         f"（设计 §三 3.1/§四 4.1 · item_list §二 SDE-A-02 ·"
                         f" 2026-12-26E 队列工单 E1），单向无反向边〕"
                         f" + roe→scope〔ROE-P1-01 白名单（roe-implementation 需求 ·"
                         f" 拍板登记 2026-12-30 scope schema 变更 v1.0–v1.3 全部 glue 面"
                         f" · 用户批准）：glue/roe.py 派生器/注入闸复用 sign_scope 与"
                         f" match_discovered_host exclusions 优先语义——ROE 设计 v1.3"
                         f" §2.1（派生）+ §2.2（注入闸「复用 match_discovered_host」原文），"
                         f" 单向无反向边〕"
                         f" + run→roe〔ROE-P1-02 白名单（同上拍板面）：run.py ③''' 注入闸"
                         f" 挂点消费 doc_hosts/injection_gate（ROE 设计 v1.3 §2.2 步 5"
                         f" 「注入闸：被注入值必须过已签包络校验」原文 + §6 挂接点表"
                         f" 「run.py 执行链」行），单向无反向边；G1 roe 校验随 P1-03"
                         f" 同边复用〕"
                         f" + actions→∅ 增量"
                         f"〔SDE-B-01 白名单：action_registry 加载/检索/argv 展开底座"
                         f"零静态 glue import——skillspec 校验语义经 importlib 文件"
                         f"加载复用（单一出处不复制），AST 扫描函数体同样计数故"
                         f"零 import 语句（设计 §四 4.2 · item_list §二 SDE-B-01 ·"
                         f" 1227-B01），精确边集登记为零新增边，单向无反向边〕）；"
                         f" + proof→∅ + scope→∅ 增量"
                         f"〔SDE-A-03 白名单：scope 信封 engagement 段校验与 Proof Card"
                         f" 骨架均为零 glue import 模块（设计 §四 4.3/4.5 ·"
                         f" item_list §二 SDE-A-03 · 2026-12-26E 队列工单 E2）——"
                         f" scope.py 仅 stdlib 增量（ipaddress 标准库），proof.py 骨架"
                         f" 仅 Card 校验不采集、零采集 API 暴露；精确边集登记为"
                         f" 零新增边（fail-closed：未来任何 glue import 必须先行"
                         f" 变更本白名单），单向无反向边〕）；"
                         f" + scope/opsec/verifiers/skillbook/payloads/planner/roe→ledger"
                         f" 共 7 条〔AB-15 C3 canonical codec 单源化白名单（Q3 预确认"
                         f" 2026-12-28 用户拍板：批准开 V1 边合并 codec 至"
                         f" glue/ledger.canonical_bytes/canonical_sha256 单点）：合并面"
                         f" 8 模块（含既有 approval→ledger 复用）序列化签名站点收敛"
                         f" ledger 唯一（基线 9 模块 11 处 + 六步影响面 grep 新证"
                         f" payloads._canonical/planner._canon/roe.canonical_roe_digest"
                         f" 同口径联动）；evidence/engagement/recon 三叶模块在册零"
                         f" glue import 纪律（D9/QC-09 · EngagementModuleIsolationTest ·"
                         f" recon 自含预留）→ 保留本地实现零契约变更，口径由一致性电池"
                         f" 钉版（漂移必拦）；ledger 零 glue import 底座无环，单向无"
                         f" 反向边〕）；"
                         f"实际 {sorted(edges)}"
                         + v1_edge_drift_report(edges, EXPECTED_V1_EDGES))
        self.assertEqual(glue_imports.get("engines"), set(),
                         "E01/QC-E-06：engines.py 自含实现——零 glue import（子进程边界，"
                         "V1 精确边集不破的前提）")
        for stem, imported in glue_imports.items():
            if stem != "engines":
                self.assertNotIn("engines", imported,
                                 f"V1：{stem} 不得 import engines（engines.py 不被路径 A "
                                 f"import，§8.1；路径 B 经 spawn 子进程分派，QC-E-06）")


if __name__ == "__main__":
    unittest.main()
